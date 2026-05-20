from pydantic import BaseModel, Field
from typing import List, Literal

class EntityLinkRequest(BaseModel):
    text: str = Field(..., description="Input text for entity linking")
    method: Literal["heuristic_global", "biencoder_global"] = Field(
        default="biencoder_global",
        description="Ranking method to use"
    )

class EntityResult(BaseModel):
    mention: str
    type: str
    predicted_entity: str
    final_score: float
    coherence: float
    top_3_candidates: str

class EntityLinkResponse(BaseModel):
    text: str
    method: str
    results: List[EntityResult]

class HealthResponse(BaseModel):
    message: str
