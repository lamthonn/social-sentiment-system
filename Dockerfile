# Image API (FastAPI + scheduler + pipeline). Dùng torch bản CPU vì server không có GPU.
FROM python:3.12-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONIOENCODING=utf-8
COPY requirements.txt .
RUN pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu \
    && pip install --no-cache-dir -r requirements.txt
COPY . .
# migrate trước (idempotent), rồi chạy API. Chỉ tin X-Forwarded-For vì cổng 8000 không mở ra ngoài (chỉ nginx gọi tới)
CMD ["sh", "-c", "python -m storage.migrate && exec uvicorn api.main:app --host 0.0.0.0 --port 8000 --proxy-headers --forwarded-allow-ips='*'"]
