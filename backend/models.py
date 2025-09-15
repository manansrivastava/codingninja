from pydantic import BaseModel
from typing import Optional

class StartRequest(BaseModel):
    name: str
    candidate_id: str # New field
    session_id: str

class AnswerRequest(BaseModel):
    answer: Optional[str] = None
    session_id: str