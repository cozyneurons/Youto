"""Fetch transcripts ahead of time for lessons that don't have one yet.

Transcripts are normally fetched on demand (when someone generates a quiz or summary),
because the transcript APIs' free tiers are small: SerpApi gives 250 calls a month and
at most 50 an hour, Supadata 100 a month. This spends that quota on purpose, so keep
``--limit`` small. It runs one video at a time, ``--delay`` seconds apart (the default
stays under SerpApi's hourly limit), and stops as soon as the quota runs out. Safe to
stop and run again: it only picks lessons that still have no transcript.

    docker compose -f docker-compose.prod.yml exec -T backend \\
        python -m app.tasks.backfill_transcripts --limit 20
"""

from __future__ import annotations

import argparse
import time
from typing import Callable, Dict, List

from sqlalchemy import or_, select

from app.models.lesson import Lesson
from app.services import database
from app.services.transcript_service import ensure_transcript, known_to_have_no_transcript
from app.services.youtube_service import TranscriptUnavailable
from app.utils.logger import logger


def lessons_without_transcript(db, limit: int) -> List[int]:
    """IDs of lessons with a video but no transcript, oldest first, skipping lessons a
    transcript API already said have no captions."""
    query = (
        select(Lesson)
        .where(
            or_(Lesson.transcript.is_(None), Lesson.transcript == ""),
            Lesson.video_url.is_not(None),
            Lesson.extraction_status.is_distinct_from("processing"),
        )
        .order_by(Lesson.id)
    )
    ids: List[int] = []
    for lesson in db.scalars(query):
        if not known_to_have_no_transcript(lesson):
            ids.append(lesson.id)
            if len(ids) >= limit:
                break
    return ids


def backfill_transcripts(
    limit: int = 20,
    delay_seconds: float = 75.0,
    sleep: Callable[[float], None] = time.sleep,
) -> Dict[str, int]:
    """Fetch transcripts for up to ``limit`` lessons and return counts by outcome."""
    db = database.SessionLocal()
    try:
        lesson_ids = lessons_without_transcript(db, limit)
    finally:
        db.close()

    counts = {"completed": 0, "no_transcript": 0, "quota": 0, "other": 0}
    logger.info("Transcript backfill: %d lessons to try", len(lesson_ids))
    for n, lesson_id in enumerate(lesson_ids):
        if n:
            sleep(delay_seconds)
        db = database.SessionLocal()
        try:
            ensure_transcript(db, lesson_id)
            counts["completed"] += 1
            outcome = "completed"
        except TranscriptUnavailable as exc:
            outcome = (
                "no_transcript" if exc.permanent else "quota" if exc.reason == "quota" else "other"
            )
            counts[outcome] += 1
        except Exception:
            logger.exception("Transcript backfill failed for lesson %s", lesson_id)
            db.rollback()
            outcome = "other"
            counts["other"] += 1
        finally:
            db.close()
        logger.info("Transcript backfill: lesson %s -> %s", lesson_id, outcome)
        if outcome == "quota":
            logger.warning(
                "Transcript backfill stopped: the transcript APIs are out of quota "
                "(monthly, or SerpApi's 50 an hour). Run it again later."
            )
            break

    logger.info("Transcript backfill finished: %s", counts)
    return counts


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--limit", type=int, default=20, help="most lessons to try (20)")
    parser.add_argument(
        "--delay", type=float, default=75.0, help="seconds to wait between videos (75)"
    )
    args = parser.parse_args()
    backfill_transcripts(limit=args.limit, delay_seconds=args.delay)


if __name__ == "__main__":
    main()
