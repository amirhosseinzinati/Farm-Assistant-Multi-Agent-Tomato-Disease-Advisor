import logging
from typing import Dict

from src.core.errors import ServiceUnavailableError

logger = logging.getLogger(__name__)

HEALTHY_PLAN = {
    "fa": ("✅ گیاه سالم است و نیازی به سمپاشی نیست.\n"
           "مراقبت‌های معمول (آبیاری متعادل، تهویه مناسب و پایش منظم برگ‌ها) کافی است."),
    "en": ("✅ The plant is healthy and no spraying is needed.\n"
           "Routine care (balanced watering, good ventilation and regular leaf checks) is enough."),
}
_ENGLISH_NOTE = ("\n\nIMPORTANT: write the entire answer in English (translate the knowledge-base "
                 "facts as needed) and keep the 6 numbered sections.")


class PrescriptionService:
    """Agricultural economist + treatment planner (LLM reasoning over RAG, weather and prices)."""

    def __init__(self, llm, pesticides: Dict[str, dict], units_per_hectare: float,
                 healthy_label: str):
        self._llm = llm
        self._pesticides = pesticides
        self._units = units_per_hectare
        self._healthy = healthy_label

    def price_for(self, knowledge: str):
        """Find the first known pesticide named in the knowledge text."""
        text = knowledge.lower()
        for name, info in self._pesticides.items():
            if name in text:
                return (f"{info['price']:,} {info['unit']}",
                        f"{int(info['price'] * self._units):,} تومان در هکتار")
        return "یافت نشد", "نامشخص"

    def build_prompt(self, pest: str, knowledge: str, weather: str, language: str = "fa") -> str:
        price_info, estimated_cost = self.price_for(knowledge)
        prompt = f"""تو یک مشاور ارشد کشاورزی هستی. بر اساس اطلاعات زیر برنامه اقدام صادر کن:
=== اطلاعات بیماری ===
بیماری: {pest}
جزئیات پایگاه دانش: {knowledge}
=== وضعیت آب‌وهوا ===
{weather}
=== اقتصاد ===
قیمت سم: {price_info}
هزینه برآوردی: {estimated_cost}

برنامه اقدام (۶ بخش: ۱. معرفی سم ۲. زمان سمپاشی ۳. میزان مصرف ۴. هزینه ۵. ایمنی ۶. اقدامات مکمل):"""
        return prompt + (_ENGLISH_NOTE if language == "en" else "")

    def spray_decision(self, pest: str, weather: dict) -> str:
        """Pesticide yes/no combining the diagnosis and the weather advice."""
        if pest == self._healthy:
            return "not_needed"
        advice = (weather or {}).get("advice", "unavailable")
        return advice if advice in ("spray_ok", "spray_caution", "spray_avoid") else "unknown"

    def create_plan(self, pest: str, knowledge: str, weather: str, language: str = "fa") -> str:
        if pest == self._healthy:  # no LLM call needed for a healthy plant
            return HEALTHY_PLAN.get(language, HEALTHY_PLAN["fa"])
        try:
            return self._llm.invoke(self.build_prompt(pest, knowledge, weather, language)).content
        except Exception as exc:
            raise ServiceUnavailableError(f"LLM request failed: {exc}") from exc
