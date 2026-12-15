from pydantic import BaseModel, ConfigDict, Field


class DocumentIds(BaseModel):
    model_config = ConfigDict(extra="forbid")
    ids: list[str] = Field(min_length=1, max_length=200)
