from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class ReviewInfo:
    """What the plant doctor needs to see when the graph is paused."""
    reason: str
    current_diagnosis: str
    confidence_score: float
    message: str


@dataclass
class DiagnosisResult:
    thread_id: str
    status: str                      # "completed" | "needs_review"
    pest_identified: str = ""
    pest_name_fa: str = ""
    confidence_score: float = 0.0
    human_verified: bool = False
    knowledge: str = ""
    weather_data: str = ""
    weather: Optional[dict] = None
    spray_recommendation: str = ""
    language: str = "fa"
    treatment_plan: str = ""
    messages: List[str] = field(default_factory=list)
    review: Optional[ReviewInfo] = None
