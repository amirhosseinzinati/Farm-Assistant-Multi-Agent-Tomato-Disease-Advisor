# 🍅 Farm Assistant — Multi-Agent Tomato Disease Advisor

A FastAPI service + Persian Streamlit UI that acts like a small agricultural consulting team.
Upload a tomato-leaf photo and get a **diagnosis, a weather-aware spraying decision and a costed
treatment plan** — with a **human-in-the-loop** step when the model is not confident.

> **Why it exists:** a plain image classifier says *"Early blight, 83%"*. A farmer needs to know
> *what to spray, when, how much, and what it costs*. This project chains vision, retrieval,
> live weather and LLM reasoning to answer that, and hands control to a human when it should.

<!-- Add a demo GIF here: docs/demo.gif -->

## How it works

```mermaid
flowchart LR
    A[Leaf photo + location] --> B[🧬 Diagnostic Agent<br/>TensorFlow CNN + Qdrant RAG]
    B -- confidence ≥ 0.7 --> C[🌤️ Environmental Agent<br/>Open-Meteo tool call]
    B -- confidence < 0.7 --> H[👨‍⚕️ Plant Doctor<br/>LangGraph interrupt]
    H -- verified disease --> C
    C --> D[💊 Prescription Strategist<br/>LLM + price table]
    D --> E[Treatment plan]
```

| Agent | Role | Tech |
|---|---|---|
| Diagnostic | Classify disease (10 classes), retrieve disease knowledge | TensorFlow CNN, Qdrant, OpenAI embeddings |
| Environmental | 72 h forecast → "spray / spray with caution / don't spray" | LangChain tool, Open-Meteo |
| Prescription Strategist | Pesticide, timing, dose, **cost**, safety, extra actions | LLM (`gpt-4o-mini`), local price table |
| Plant Doctor | Pause the graph and ask a human to confirm the disease | LangGraph `interrupt()` + `Command(resume=…)` |

The pause/resume maps naturally onto HTTP: `POST /diagnosis/start` returns `needs_review` with a
`thread_id`; `POST /diagnosis/resume` continues the same graph run.

## Quick start (Docker Compose)

```bash
cp .env.example .env                 # add your OPENAI_API_KEY
# put your trained model at models/tomato_disease.h5
python scripts/prepare_samples.py --src /path/to/PlantVillage   # optional: demo images for the UI
docker compose up --build
```

| Service | URL |
|---|---|
| Streamlit UI (Persian) | http://localhost:8501 |
| FastAPI Swagger | http://localhost:5000/docs |
| Qdrant dashboard | http://localhost:6333/dashboard |

The LLM endpoint defaults to the GapGPT OpenAI-compatible URL in `config.yaml`; set
`OPENAI_BASE_URL` in `.env` to use another provider.

### Without Docker
```bash
python3.11 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt            # use `tensorflow` instead of `tensorflow-cpu` on Mac/Windows
docker run -p 6333:6333 qdrant/qdrant      # Qdrant only
python src/host/app.py                     # API on :5000
pip install -r ui/requirements.txt && streamlit run ui/streamlit_app.py
```

## API

| Method | Path | Description |
|---|---|---|
| POST | `/api/v1/diagnosis/start` | multipart: `image` (JPEG/PNG ≤ 8 MB), `location`, optional `language` (`fa`\|`en`, default `fa`) → `completed` or `needs_review` |
| POST | `/api/v1/diagnosis/resume` | JSON `{thread_id, verified_disease}` → continues a paused run |
| GET | `/api/v1/diagnosis/classes` | disease labels + Persian names |
| GET | `/api/v1/health_check/version` | service version |

```bash
curl -F "image=@leaf.jpg" -F "location=ساری" http://localhost:5000/api/v1/diagnosis/start
curl -X POST http://localhost:5000/api/v1/diagnosis/resume \
     -H "Content-Type: application/json" \
     -d '{"thread_id": "<from the previous response>", "verified_disease": "Tomato_Early_blight"}'
```

### Response fields the UI relies on
`weather` (structured: `location`, `avg_temp_c`, `max_precip_probability`, `advice`) and
`spray_recommendation` (`not_needed` \| `spray_ok` \| `spray_caution` \| `spray_avoid` \| `unknown`).
Both are language-neutral, so any client can localize them. `weather_data` (Persian text) is kept for the LLM.

## UI (Streamlit)

* **Persian / English** switch in the header. Persian is right-to-left with Persian digits; English is left-to-right.
  The LLM writes the treatment plan in the selected language. The retrieved knowledge text stays in its original Persian.
* **Light / dark** toggle (independent of the Streamlit settings menu).
* A clear **spray / don't spray** banner and a **72-hour weather** card above the treatment plan.
* Sample gallery (`data/sample_images/`) plus upload; low-confidence runs pause for doctor confirmation.
* Needs a modern browser (the stylesheet uses `:has()`), and internet access for the Google Fonts (system-font fallback otherwise).

## Project structure

Built on the plugin-service template: IoC containers (`dependency-injector`), YAML config, and
automatic controller discovery (`src/application/<feature>/<feature>_controller.py` → `/api/v1/<feature>`).

```
config.yaml                      all settings (thresholds, prices, endpoints) — no secrets
data/knowledge_base.json         disease knowledge (Persian) indexed into Qdrant
src/host/                        entry point + host IoC container
src/application/
  web.py                         FastAPI app, CORS, controller auto-discovery
  application_collection.py      IoC container (lazy singletons)
  health_check/                  version endpoint
  diagnosis/                     controller + DTOs (maps core results → API models)
src/core/
  graph/farm_graph.py            the 4 agents + LangGraph wiring
  services/                      diagnosis (orchestrator), vision, knowledge (RAG), prescription, catalog
  tools/weather_tool.py          LangChain tool (Open-Meteo)
  utils/config_reader.py         config + env overrides
ui/streamlit_app.py              Persian RTL UI (calls the API only)
tests/                           25 tests, no network / GPU / API key needed
```

## Design decisions

* **Secrets only in `.env`.** Nothing sensitive in code or YAML.
* **Lazy construction.** The API starts without a model, key or Qdrant and reports a clear `503`
  on first use instead of crashing at boot.
* **Idempotent indexing.** Knowledge documents get deterministic IDs, so restarts never duplicate them.
* **Retrieval:** exact metadata-filtered lookup when the label is a known class, semantic search
  for free-text input from the doctor.
* **Blocking work off the event loop.** Endpoints are plain `def` so FastAPI uses its thread pool for CNN/LLM/HTTP calls.
* **Healthy leaf ⇒ no LLM call** and no spray plan.
* **Uploads are validated** (type, size, real image) and the temp file is deleted right after diagnosis.

## Tests

```bash
pytest
```
Covers the autonomous path, pause → resume, free-text retrieval, healthy shortcut, upload validation,
error codes, weather advice thresholds, idempotent indexing and config handling. The CNN, LLM and
embeddings are stubbed; Qdrant runs in-memory.

## Known limitations

* Paused runs live in an in-memory checkpointer → run **one API worker**. For multiple workers
  or restarts, swap `MemorySaver` for a persistent LangGraph checkpointer (e.g. Postgres/SQLite).
* The pesticide prices and the `units_per_hectare` cost multiplier are illustrative placeholders in `config.yaml`.
* Advice is informational only; confirm with an agronomist before spraying.
* Trained on PlantVillage (lab-style images); accuracy on field photos will be lower.
