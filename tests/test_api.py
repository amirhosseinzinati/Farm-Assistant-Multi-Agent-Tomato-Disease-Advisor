from tests.conftest import make_image


def start(client, **kw):
    return client.post(
        "/api/v1/diagnosis/start",
        files={"image": ("leaf.jpg", kw.get("data", make_image()), kw.get("ctype", "image/jpeg"))},
        data={"location": kw.get("location", "ساری"), "language": kw.get("language", "fa")},
    )


def test_version(client):
    r = client.get("/api/v1/health_check/version")
    assert r.status_code == 200 and r.json()["version"]


def test_classes(client):
    r = client.get("/api/v1/diagnosis/classes")
    assert r.status_code == 200
    body = r.json()
    assert len(body) == 10
    assert {"label": "Tomato_Early_blight", "name_fa": "بادزدگی زودرس"} in body


def test_high_confidence_runs_autonomously(client, env):
    r = start(client)
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "completed"
    assert body["pest_identified"] == "Tomato_Bacterial_spot"
    assert body["human_verified"] is False
    assert body["treatment_plan"] == "PLAN: spray copper"
    assert "Xanthomonas" in body["knowledge"]          # exact RAG lookup
    assert "میانگین دما" in body["weather_data"]
    assert body["review"] is None


def test_low_confidence_pauses_then_resumes(client, env):
    env.vision.result = ("Tomato_Leaf_Mold", 0.40)
    first = start(client).json()
    assert first["status"] == "needs_review"
    assert first["review"]["current_diagnosis"] == "Tomato_Leaf_Mold"
    assert first["treatment_plan"] == ""               # nothing issued before the doctor decides

    done = client.post("/api/v1/diagnosis/resume", json={
        "thread_id": first["thread_id"], "verified_disease": "Tomato_Early_blight"})
    assert done.status_code == 200
    body = done.json()
    assert body["status"] == "completed"
    assert body["pest_identified"] == "Tomato_Early_blight"
    assert body["confidence_score"] == 1.0 and body["human_verified"] is True
    assert "Alternaria" in body["knowledge"]
    assert body["treatment_plan"]


def test_doctor_free_text_uses_semantic_search(client, env):
    env.vision.result = ("Tomato_Leaf_Mold", 0.10)
    first = start(client).json()
    r = client.post("/api/v1/diagnosis/resume", json={
        "thread_id": first["thread_id"], "verified_disease": "some free text"})
    assert r.status_code == 200 and r.json()["knowledge"]   # falls back to similarity search


def test_healthy_plant_skips_llm(client, env):
    env.vision.result = ("Tomato_healthy", 0.99)
    body = start(client).json()
    assert body["status"] == "completed"
    assert "نیازی به سمپاشی نیست" in body["treatment_plan"]
    assert env.llm.calls == 0


def test_resume_errors(client, env):
    assert client.post("/api/v1/diagnosis/resume",
                       json={"thread_id": "nope", "verified_disease": "x"}).status_code == 404
    done = start(client).json()                         # completed thread
    assert client.post("/api/v1/diagnosis/resume",
                       json={"thread_id": done["thread_id"], "verified_disease": "x"}).status_code == 409
    assert client.post("/api/v1/diagnosis/resume",
                       json={"thread_id": "t", "verified_disease": ""}).status_code == 422


def test_upload_validation(client):
    assert start(client, ctype="text/plain").status_code == 415
    assert start(client, data=b"not an image").status_code == 400
    assert start(client, data=b"").status_code == 400
    assert start(client, location="").status_code == 422
    assert start(client, data=b"0" * (9 * 1024 * 1024)).status_code == 413


def test_png_upload(client):
    assert start(client, data=make_image("PNG"), ctype="image/png").status_code == 200


def test_structured_weather_and_spray_recommendation(client, env):
    body = start(client).json()
    assert body["weather"] == {"location": "ساری", "avg_temp_c": 20.0, "max_precip_probability": 10,
                               "forecast_hours": 72, "advice": "spray_ok"}
    assert body["spray_recommendation"] == "spray_ok"


def test_spray_recommendation_follows_rain_forecast(client, env):
    for prob, expected in [(30, "spray_caution"), (80, "spray_avoid")]:
        env.rain["prob"] = prob
        body = start(client).json()
        assert body["spray_recommendation"] == expected
        assert body["weather"]["advice"] == expected


def test_healthy_plant_needs_no_pesticide_even_when_dry(client, env):
    env.vision.result = ("Tomato_healthy", 0.99)
    body = start(client).json()
    assert body["spray_recommendation"] == "not_needed"
    assert body["weather"]["advice"] == "spray_ok"   # weather is still reported


def test_language_option(client, env):
    env.vision.result = ("Tomato_healthy", 0.99)
    en = start(client, language="en").json()
    assert en["language"] == "en" and "healthy" in en["treatment_plan"]
    assert start(client).json()["language"] == "fa"
    assert start(client, language="de").status_code == 422


def test_english_prompt_asks_for_english(env):
    from src.core import factories
    from src.core.utils.config_reader import ConfigReader
    p = factories.build_prescription_service(ConfigReader(), env.llm)
    assert "English" in p.build_prompt("Tomato_Early_blight", "k", "w", "en")
    assert "English" not in p.build_prompt("Tomato_Early_blight", "k", "w", "fa")
