from pydantic import BaseModel, Field
from typing import Optional

class FlashcardCreate(BaseModel):
    subject: Optional[str]
    title: str = Field(min_length = 1, max_length = 255)
    content: str = Field(min_length = 1)

class FlashcardResponse(BaseModel):
    id: int
    subject: Optional[str]
    title: str
    content: str

    class Config:
        from_attributes = True

class FlashcardUpdate(BaseModel):
    subject: Optional[str]
    title: Optional[str]
    content: Optional[str]