import logging
from typing import Dict

from src.core.errors import ServiceUnavailableError

logger = logging.getLogger(__name__)

HEALTHY_PLAN = (
    "✅ گیاه سالم است و نیازی به سمپاشی نیست.\n"
    "مراقبت‌های معمول (آبیاری متعادل، تهویه مناسب و پایش منظم برگ‌ها) کافی است."
)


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

    def build_prompt(self, pest: str, knowledge: str, weather: str) -> str:
        price_info, estimated_cost = self.price_for(knowledge)
        return f"""تو یک مشاور ارشد کشاورزی هستی. بر اساس اطلاعات زیر برنامه اقدام صادر کن:
=== اطلاعات بیماری ===
بیماری: {pest}
جزئیات پایگاه دانش: {knowledge}
=== وضعیت آب‌وهوا ===
{weather}
=== اقتصاد ===
قیمت سم: {price_info}
هزینه برآوردی: {estimated_cost}

برنامه اقدام (۶ بخش: ۱. معرفی سم ۲. زمان سمپاشی ۳. میزان مصرف ۴. هزینه ۵. ایمنی ۶. اقدامات مکمل):"""

    def create_plan(self, pest: str, knowledge: str, weather: str) -> str:
        if pest == self._healthy:  # no LLM call needed for a healthy plant
            return HEALTHY_PLAN
        try:
            return self._llm.invoke(self.build_prompt(pest, knowledge, weather)).content
        except Exception as exc:
            raise ServiceUnavailableError(f"LLM request failed: {exc}") from exc
