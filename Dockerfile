FROM python:3.11-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 TF_CPP_MIN_LOG_LEVEL=2

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY config.yaml .
COPY data/knowledge_base.json ./data/knowledge_base.json
COPY src ./src

RUN useradd -m app && chown -R app /app
USER app
EXPOSE 5000
# The model file is mounted at /app/models (see docker-compose.yml)
CMD ["python", "src/host/app.py"]
