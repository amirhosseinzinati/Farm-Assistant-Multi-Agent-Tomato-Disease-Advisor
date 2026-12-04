import requests
from langchain_core.tools import tool


def build_weather_tool(cfg: dict):
    """Create the LangChain tool `get_weather_data` bound to the weather config.

    The tool returns (content, artifact): `content` is the Persian text report the LLM reads,
    `artifact` is the same information as a dict that the API/UI can localize.
    Invoke it with a ToolCall to receive both (see FarmAgents.environmental).
    """
    geocoding_url = cfg["geocoding_url"]
    forecast_url = cfg["forecast_url"]
    timeout = cfg.get("timeout", 10)
    hours = cfg.get("forecast_hours", 72)
    block = cfg.get("rain_block_threshold", 50)
    caution = cfg.get("rain_caution_threshold", 25)

    def unavailable(location: str) -> dict:
        return {"location": location, "avg_temp_c": None, "max_precip_probability": None,
                "forecast_hours": hours, "advice": "unavailable"}

    @tool(response_format="content_and_artifact")
    def get_weather_data(location: str):
        """دریافت نام شهر و بازگشت وضعیت آب و هوا برای ۷۲ ساعت آینده (Open-Meteo)."""
        try:
            geo = requests.get(
                geocoding_url,
                params={"name": location, "count": 1, "language": "fa", "format": "json"},
                timeout=timeout,
            ).json()
            if not geo.get("results"):
                return f"⚠️ موقعیت «{location}» یافت نشد.", unavailable(location)

            lat, lon = geo["results"][0]["latitude"], geo["results"][0]["longitude"]
            forecast = requests.get(
                forecast_url,
                params={
                    "latitude": lat, "longitude": lon,
                    "hourly": "temperature_2m,relative_humidity_2m,precipitation_probability,precipitation",
                    "forecast_days": 3, "timezone": "auto",
                },
                timeout=timeout,
            ).json()

            hourly = forecast.get("hourly", {})
            temps = (hourly.get("temperature_2m") or [0])[:hours]
            precip = (hourly.get("precipitation_probability") or [0])[:hours]
            max_precip = max(precip) if precip else 0
            avg_temp = sum(temps) / max(len(temps), 1)

            report = (f"📍 موقعیت: {location}\n📊 پیش‌بینی {hours} ساعت آینده:\n"
                      f"🌡️ میانگین دما: {avg_temp:.1f}°C\n🌧️ حداکثر احتمال بارش: {max_precip}%\n")
            if max_precip >= block:
                advice = "spray_avoid"
                report += "\n⚠️ هشدار: احتمال بارندگی بالا (≥۵۰٪) — سمپاشی اکنون بی‌فایده است. ۴۸ ساعت صبر کنید."
            elif max_precip >= caution:
                advice = "spray_caution"
                report += "\n⚡ احتمال بارندگی متوسط (۲۵-۵۰٪) — سمپاشی با احتیاط."
            else:
                advice = "spray_ok"
                report += "\n✅ شرایط مساعد برای سمپاشی — احتمال بارش پایین (<۲۵٪)."
            return report, {"location": location, "avg_temp_c": round(avg_temp, 1),
                            "max_precip_probability": int(max_precip), "forecast_hours": hours,
                            "advice": advice}
        except Exception as e:  # network problems must not crash the workflow
            return f"⚠️ خطا در دریافت اطلاعات آب‌وهوا: {e}", unavailable(location)

    return get_weather_data
