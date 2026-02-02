import os
import time
import sqlite3
import hashlib
import logging
import feedparser
import telegram
import requests
import sys
from googletrans import Translator

# Получаем данные из окружения
TOKEN = os.getenv("BOT_TOKEN")
CHANNEL_ID = os.getenv("CHANNEL_ID")

RSS_FEEDS = [
    "https://freelancehunt.com/projects.rss",
    "https://djinni.co/jobs/rss/?primary_keyword=Python",
    "https://weworkremotely.com/categories/remote-programming-jobs.rss",
    "https://weworkremotely.com/remote-jobs.rss"
]

KEYWORDS = ['python', 'бот', 'bot', 'скрипт', 'script', 'парсинг', 'parsing', 'автоматизация', 'automation', 'n8n', 'api', 'ai', 'telegram', 'разработка', 'backend', 'developer']
STOP_WORDS = ['senior', 'lead', 'director', 'architect', 'москва', 'россия', 'рф']

# ОБНОВЛЕННЫЙ ПИТЧ
MY_PITCH = """🤝 Привіт! / Hi there!

Я Python-розробник, спеціалізуюся на автоматизації та AI. 
Готовий швидко та якісно реалізувати ваш проект.

🚀 Мої ключові навички:
- Парсинг та моніторинг даних (Scraping) будь-якої складності.
- Створення розумних Telegram/Discord ботів.
- Автоматизація бізнес-процесів через n8n та AI.

🛠 Технічний стек: Python, Docker (24/7 uptime), SQL, API Integration.
⚡️ Працюю швидко, завжди на зв'язку. Готовий обговорити деталі!"""

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s', handlers=[logging.StreamHandler(sys.stdout)])
logger = logging.getLogger(__name__)

bot = telegram.Bot(token=TOKEN)
translator = Translator()

def init_db():
    conn = sqlite3.connect('orders.db')
    conn.execute('CREATE TABLE IF NOT EXISTS orders (hash TEXT PRIMARY KEY, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)')
    conn.commit()
    conn.close()

def is_good(text):
    text_lower = text.lower()
    if any(stop in text_lower for stop in STOP_WORDS): return False
    if any(word in text_lower for word in KEYWORDS): return True
    return False

def translate_safe(text):
    try: return translator.translate(text, dest='ru').text
    except: return text

def scan():
    logger.info("📡 Поиск заказов (Обновленный Pitch)...")
    headers = {'User-Agent': 'Mozilla/5.0'}
    all_jobs = []

    for url in RSS_FEEDS:
        try:
            resp = requests.get(url, headers=headers, timeout=20)
            feed = feedparser.parse(resp.content)
            for entry in feed.entries[:15]:
                all_jobs.append({'title': entry.get('title', ''), 'link': entry.get('link', ''), 'src': url.split('/')[2]})
        except: pass

    try:
        r = requests.get("https://remoteok.com/api?tags=python", headers=headers, timeout=25)
        if r.status_code == 200:
            for job in r.json()[1:]:
                all_jobs.append({'title': job.get('position', ''), 'link': job.get('url', ''), 'src': 'RemoteOK'})
    except: pass

    conn = sqlite3.connect('orders.db')
    found = 0
    for job in all_jobs:
        h = hashlib.sha256(job['link'].encode()).hexdigest()
        if not conn.execute('SELECT 1 FROM orders WHERE hash=?', (h,)).fetchone():
            if is_good(job['title']):
                logger.info(f"Нашел подходящее: {job['title']}")
                translated = translate_safe(job['title'])
                msg = f"🎯 <b>ЗАКАЗ:</b> {translated}\n(<i>{job['title']}</i>)\n📍 <b>Сайт:</b> {job['src']}\n\n🔗 {job['link']}\n\n📋 <b>ОТКЛИК:</b>\n<code>{MY_PITCH}</code>"
                try:
                    bot.send_message(chat_id=CHANNEL_ID, text=msg, parse_mode='HTML', disable_web_page_preview=True)
                    conn.execute('INSERT INTO orders (hash) VALUES (?)', (h,))
                    conn.commit()
                    found += 1
                    time.sleep(2)
                except Exception as e: logger.error(f"TG Error: {e}")
    conn.close()
    logger.info(f"Цикл завершен. Найдено: {found}. Жду 30 мин.")

if __name__ == "__main__":
    init_db()
    while True:
        try: scan()
        except Exception as e: logger.error(f"Ошибка цикла: {e}")
        time.sleep(1800)
