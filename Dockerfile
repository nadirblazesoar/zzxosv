# free signals: https://194-242-56-10.sslip.io/m/gh
FROM python:3.13-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DB_PATH=/data/posts.db

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
RUN chmod +x /app/start.sh && mkdir -p /data

EXPOSE 8501

CMD ["/app/start.sh"]
