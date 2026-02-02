FROM python:3.10-slim
RUN pip install --no-cache-dir feedparser python-telegram-bot==13.15 requests googletrans==4.0.0-rc1
WORKDIR /app
COPY main.py .
CMD ["python", "main.py"]
