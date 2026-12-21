FROM python:3.11-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    API_HOST=0.0.0.0 \
    API_PORT=8000

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY config/ ./config/
COPY prompts/ ./prompts/
COPY src/ ./src/
COPY data/chroma/ ./data/chroma/

EXPOSE 8000

CMD ["sh", "-c", "uvicorn src.api:app --host ${API_HOST} --port ${API_PORT}"]
