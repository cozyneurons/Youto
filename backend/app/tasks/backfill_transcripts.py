"""Re-fetch transcripts for lessons that have no timestamped segments yet.

Runs one video at a time with a pause between them, so the requests look like a
person watching rather than a scraper, and stops early when YouTube keeps blocking
(usually the cookies need replacing). Safe to stop and run again: it only picks
lessons that still have no segments.

    docker compose -f docker-compose.prod.yml exec -T backend \\
        python -m app.tasks.backfill_transcripts --limit 50 --delay 20
"""

from __future__ import annotations

import argparse
import time
from typing import Callable, Dict, List

from sqlalchemy import exists, select

from app.models.lesson import Lesson
from app.models.transcript_segment import TranscriptSegment
from app.services import database
from app.services.youtube_service import extract_video_id_from_url
from app.tasks.extract_video import extract_video_task
from app.utils.logger import logger


def lessons_without_segments(db, limit: int, include_no_transcript: bool = False) -> List[int]:
    """IDs of lessons with a video but no transcript segments, oldest first."""
    has_segments = exists().where(TranscriptSegment.lesson_id == Lesson.id)
    query = select(Lesson.id).where(
        ~has_segments,
        Lesson.video_url.is_not(None),
        Lesson.extraction_status.is_distinct_from("processing"),
    )
    if not include_no_transcript:
        query = query.where(Lesson.extraction_status.is_distinct_from("no_transcript"))
    return list(db.scalars(query.order_by(Lesson.id).limit(limit)))


def backfill_transcripts(
    limit: int = 50,
    delay_seconds: float = 20.0,
    stop_after_blocked: int = 3,
    include_no_transcript: bool = False,
    sleep: Callable[[float], None] = time.sleep,
) -> Dict[str, int]:
    """Fetch transcripts for up to ``limit`` lessons and return counts by outcome."""
    db = database.SessionLocal()
    try:
        lesson_ids = lessons_without_segments(db, limit, include_no_transcript)
    finally:
        db.close()

    counts = {"completed": 0, "no_transcript": 0, "blocked": 0, "other": 0, "skipped": 0}
    blocked_in_a_row = 0
    logger.info("Transcript backfill: %d lessons to try", len(lesson_ids))
    for n, lesson_id in enumerate(lesson_ids):
        if n:
            sleep(delay_seconds)

        db = database.SessionLocal()
        try:
            lesson = db.get(Lesson, lesson_id)
            video_id = extract_video_id_from_url(lesson.video_url) if lesson else ""
            if not video_id:
                counts["skipped"] += 1
                continue
            # A fresh retry budget, so a blocked attempt is retried by the cron.
            lesson.extraction_attempts = 0
            db.commit()
        finally:
            db.close()

        extract_video_task(video_id, lesson_id)

        db = database.SessionLocal()
        try:
            lesson = db.get(Lesson, lesson_id)
            status = lesson.extraction_status if lesson else None
            error = (lesson.extraction_error or "") if lesson else ""
        finally:
            db.close()

        if status in ("completed", "no_transcript"):
            counts[status] += 1
            blocked_in_a_row = 0
        elif error.startswith("blocked"):
            counts["blocked"] += 1
            blocked_in_a_row += 1
        else:
            counts["other"] += 1
            blocked_in_a_row = 0
        logger.info("Transcript backfill: lesson %s -> %s", lesson_id, status)

        if stop_after_blocked and blocked_in_a_row >= stop_after_blocked:
            logger.warning(
                "Transcript backfill stopped: YouTube blocked %d videos in a row. "
                "Check the cookies file, then run it again.",
                blocked_in_a_row,
            )
            break

    logger.info("Transcript backfill finished: %s", counts)
    return counts


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--limit", type=int, default=50, help="most lessons to try (50)")
    parser.add_argument(
        "--delay", type=float, default=20.0, help="seconds to wait between videos (20)"
    )
    parser.add_argument(
        "--stop-after-blocked",
        type=int,
        default=3,
        help="stop after this many blocked videos in a row; 0 never stops (3)",
    )
    parser.add_argument(
        "--include-no-transcript",
        action="store_true",
        help="also retry lessons already marked as having no captions",
    )
    args = parser.parse_args()
    backfill_transcripts(
        limit=args.limit,
        delay_seconds=args.delay,
        stop_after_blocked=args.stop_after_blocked,
        include_no_transcript=args.include_no_transcript,
    )


if __name__ == "__main__":
    main()
