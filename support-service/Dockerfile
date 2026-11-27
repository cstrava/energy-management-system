FROM python:3.12-slim

WORKDIR /app
COPY meter/requirements.txt meter/requirements-web.txt ./
RUN pip install --no-cache-dir -r requirements.txt -r requirements-web.txt
COPY meter/*.py ./
COPY support-service/ ./
ENV PYTHONUNBUFFERED=1
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8080", "--ws-max-size", "16384"]
