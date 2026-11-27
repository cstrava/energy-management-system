FROM python:3.12-slim

WORKDIR /app
COPY meter/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY meter/*.py load-balancer/main.py ./
ENV PYTHONUNBUFFERED=1
CMD ["python", "main.py"]
