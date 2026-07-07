FROM python:3.10-slim-buster

RUN apt-get update && apt-get install -y libpq-dev gcc && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt
RUN pip install "fastapi[all]" celery psycopg2-binary redis mlflow prometheus-fastapi-instrumentator uvicorn

COPY backend/ /app/backend
COPY automl_engine/ /app/automl_engine

ENV PYTHONPATH "${PYTHONPATH}:/app"

EXPOSE 8000

CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
