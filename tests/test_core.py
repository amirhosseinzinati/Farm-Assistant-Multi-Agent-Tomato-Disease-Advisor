import pytest

from src.core.errors import ConfigurationError
from src.core.tools import weather_tool as wt
from src.core.utils.config_reader import ConfigReader

CFG = {"geocoding_url": "https://geo", "forecast_url": "https://fc", "timeout": 1,
       "forecast_hours": 72, "rain_block_threshold": 50, "rain_caution_threshold": 25}


class _R:
    def __init__(self, d): self.d = d
    def json(self): return self.d


def _weather(monkeypatch, prob, geo_ok=True):
    def fake(url, params=None, timeout=None):
        if "geo" in url:
            return _R({"results": [{"latitude": 1, "longitude": 2}]} if geo_ok else {})
        return _R({"hourly": {"temperature_2m": [10.0] * 72, "precipitation_probability": [prob] * 72}})
    monkeypatch.setattr(wt.requests, "get", fake)
    return wt.build_weather_tool(CFG)


@pytest.mark.parametrize("prob,marker", [(80, "هشدار"), (30, "احتیاط"), (5, "مساعد")])
def test_weather_spray_advice(monkeypatch, prob, marker):
    tool = _weather(monkeypatch, prob)
    assert marker in tool.invoke({"location": "ساری"})


def test_weather_unknown_location(monkeypatch):
    assert "یافت نشد" in _weather(monkeypatch, 0, geo_ok=False).invoke({"location": "xx"})


def test_weather_network_error_does_not_raise(monkeypatch):
    def boom(*a, **k): raise ConnectionError("down")
    monkeypatch.setattr(wt.requests, "get", boom)
    assert "خطا" in wt.build_weather_tool(CFG).invoke({"location": "x"})


def test_prescription_price_lookup(env):
    from src.core import factories
    p = factories.build_prescription_service(ConfigReader(), env.llm)
    price, cost = p.price_for("درمان: اسپری با ترکیبات مس (Copper)")
    assert "80,000" in price and "240,000" in cost
    assert p.price_for("no pesticide here") == ("یافت نشد", "نامشخص")


def test_knowledge_indexing_is_idempotent(env):
    env.knowledge.ensure_ready()
    count = env.knowledge._client.count("test_kb").count
    env.knowledge._store = None
    env.knowledge.ensure_ready()  # second start-up must not duplicate documents
    assert env.knowledge._client.count("test_kb").count == count == 10


def test_missing_api_key_is_a_clear_error(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    with pytest.raises(ConfigurationError):
        ConfigReader().get_openai_api_key()


def test_env_overrides(monkeypatch):
    monkeypatch.setenv("QDRANT_HOST", "qdrant")
    monkeypatch.setenv("QDRANT_PORT", "7000")
    cfg = ConfigReader()
    assert (cfg.get_qdrant_host(), cfg.get_qdrant_port()) == ("qdrant", 7000)


def test_weather_tool_returns_structured_artifact(monkeypatch):
    tool = _weather(monkeypatch, 80)
    msg = tool.invoke({"type": "tool_call", "id": "t", "name": tool.name, "args": {"location": "ساری"}})
    assert msg.artifact["advice"] == "spray_avoid" and msg.artifact["max_precip_probability"] == 80
    assert "هشدار" in msg.content


def test_weather_unavailable_artifact(monkeypatch):
    tool = _weather(monkeypatch, 0, geo_ok=False)
    msg = tool.invoke({"type": "tool_call", "id": "t", "name": tool.name, "args": {"location": "xx"}})
    assert msg.artifact["advice"] == "unavailable" and msg.artifact["avg_temp_c"] is None
