FROM python:3.12-slim

WORKDIR /app
COPY meter/requirements.txt meter/requirements-web.txt ./
RUN pip install --no-cache-dir -r requirements.txt -r requirements-web.txt bcrypt==5.0.0
COPY meter/*.py ./
COPY auth-service/*.py auth-service/*.sql ./
ENV PYTHONUNBUFFERED=1
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8082"]
