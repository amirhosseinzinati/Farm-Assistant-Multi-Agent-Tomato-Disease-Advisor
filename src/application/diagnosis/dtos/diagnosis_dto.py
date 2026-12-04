from typing import List, Literal, Optional
from pydantic import BaseModel, Field


class ReviewInfo(BaseModel):
    """Payload of the human-in-the-loop interrupt."""
    reason: str
    current_diagnosis: str
    confidence_score: float
    message: str


class WeatherInfo(BaseModel):
    location: str
    avg_temp_c: Optional[float] = None
    max_precip_probability: Optional[int] = None
    forecast_hours: int = 72
    advice: Literal["spray_ok", "spray_caution", "spray_avoid", "unavailable"]


class DiagnosisResponse(BaseModel):
    thread_id: str = Field(description="Use this id to resume a paused diagnosis")
    status: Literal["completed", "needs_review"]
    pest_identified: str = ""
    pest_name_fa: str = ""
    confidence_score: float = 0.0
    human_verified: bool = False
    knowledge: str = ""
    weather_data: str = ""
    weather: Optional[WeatherInfo] = None
    spray_recommendation: Literal["not_needed", "spray_ok", "spray_caution", "spray_avoid", "unknown", ""] = ""
    language: Literal["fa", "en"] = "fa"
    treatment_plan: str = ""
    messages: List[str] = []
    review: Optional[ReviewInfo] = None


class ResumeRequest(BaseModel):
    thread_id: str = Field(min_length=1, max_length=64)
    verified_disease: str = Field(min_length=1, max_length=200,
                                  description="Disease label (or free text) confirmed by the plant doctor")


class DiseaseClass(BaseModel):
    label: str
    name_fa: str
