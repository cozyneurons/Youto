from pydantic import BaseModel, Field, field_validator

from app.utils.validators import canonical_youtube_url


class PlaylistExtractRequest(BaseModel):
    youtube_url: str = Field(max_length=2048)

    @field_validator("youtube_url")
    @classmethod
    def _canonical_youtube_url(cls, value: str) -> str:
        """Accept only YouTube playlist/video links and rebuild them from the id (SSRF guard)."""
        url = canonical_youtube_url(value)
        if url is None:
            raise ValueError("Enter a YouTube playlist or video link")
        return url
