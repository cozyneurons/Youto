from enum import Enum


class RecommendationLevel(str, Enum):
    """Skill level for recommendations. Matching is case-insensitive."""

    BEGINNER = "Beginner"
    INTERMEDIATE = "Intermediate"
    ADVANCED = "Advanced"

    @classmethod
    def _missing_(cls, value: object) -> "RecommendationLevel | None":
        if isinstance(value, str):
            wanted = value.strip().lower()
            for member in cls:
                if member.value.lower() == wanted:
                    return member
        return None
