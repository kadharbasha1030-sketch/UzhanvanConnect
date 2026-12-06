FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HOST=0.0.0.0 \
    PORT=8080 \
    UZHAVAN_DB_PATH=/tmp/uzhavanconnect.db \
    UZHAVAN_UPLOAD_DIR=/tmp/uploads

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
RUN mkdir -p /tmp/uploads

EXPOSE 8080
CMD ["python", "run.py"]
