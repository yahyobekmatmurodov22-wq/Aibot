import requests
import json
import time
import logging
import os
import threading
from flask import Flask
from google import genai

# Logging sozlash
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

# 🔑 API KEYLARNI SHU YERGA KIRITING
GEMINI_API_KEY = "AIzaSyCRSpWhSJ0RwRaNMd8q5xJdBHzjQDOONNM"  # Google AI Studio dan
TELEGRAM_BOT_TOKEN = "8494761613:AAH1LvS1YPAbnKoT2wSxSnn4PfmBl0ylMc0"

# Gemini client ni ishga tushirish
client = genai.Client(api_key=GEMINI_API_KEY)

# Foydalanuvchi sessiyalari
user_sessions = {}

def get_user_session(user_id):
    if user_id not in user_sessions:
        user_sessions[user_id] = {'chat_history': [], 'message_count': 0, 'last_active': time.time()}
    return user_sessions[user_id]

def send_telegram_message(chat_id, text, parse_mode='HTML'):
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    data = {'chat_id': chat_id, 'text': text, 'parse_mode': parse_mode}
    try:
        response = requests.post(url, json=data, timeout=10)
        return response.json()
    except Exception as e:
        print(f"Xabar yuborish xatosi: {e}")
        return None

def send_telegram_photo(chat_id, image_url, caption=None):
    """Rasm yuborish"""
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendPhoto"
    data = {'chat_id': chat_id, 'photo': image_url}
    if caption:
        data['caption'] = caption
    try:
        requests.post(url, data=data)
    except Exception as e:
        print(f"Rasm yuborish xatosi: {e}")

def ask_gemini(question, chat_history=None):
    """Matnli savollarga javob berish"""
    try:
        contents = [msg['text'] for msg in chat_history] if chat_history else []
        contents.append(question)
        response = client.models.generate_content(model="gemini-2.5-flash", contents=contents)
        return response.text
    except Exception as e:
        return f"❌ AI xatosi: {e}"

def generate_image(prompt):
    """Gemini bilan rasm generatsiya qilish"""
    try:
        response = client.models.generate_image(
            model="imagen-3.0",
            prompt=prompt
        )
        if response and response.image_url:
            return response.image_url
        else:
            return None
    except Exception as e:
        return f"❌ Rasm yaratishda xato: {e}"

def process_message(chat_id, user_id, text, first_name):
    session = get_user_session(user_id)
    text_lower = text.lower()

    if text_lower.startswith("/image") or "rasm" in text_lower or "chiz" in text_lower:
        prompt = text.replace("/image", "").strip()
        if not prompt:
            send_telegram_message(chat_id, "🎨 Iltimos, rasm mavzusini yozing. Masalan: `/image tog'li manzara`")
            return
        send_telegram_message(chat_id, "🖼️ <b>Rasm yaratilmoqda...</b>")
        image_url = generate_image(prompt)
        if image_url and not image_url.startswith("❌"):
            send_telegram_photo(chat_id, image_url, caption=f"🖼️ Siz so‘ragan rasm: {prompt}")
        else:
            send_telegram_message(chat_id, image_url or "❌ Rasm yaratib bo‘lmadi.")
    else:
        send_telegram_message(chat_id, "🔄 <b>AI javob tayyorlayapti...</b>")
        response = ask_gemini(text, session["chat_history"])
        session["chat_history"].append({"role": "user", "text": text})
        session["chat_history"].append({"role": "assistant", "text": response})
        send_telegram_message(chat_id, response)

def get_updates(offset=None):
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/getUpdates"
    params = {'timeout': 30, 'offset': offset}
    try:
        return requests.get(url, params=params, timeout=35).json()
    except Exception as e:
        print(f"Updates olish xatosi: {e}")
        return None

def main():
    print("🚀 AI Bot ishga tushdi!")
    last_update_id = None
    while True:
        updates = get_updates(last_update_id)
        if updates and updates.get('ok'):
            for update in updates['result']:
                last_update_id = update['update_id'] + 1
                if 'message' in update:
                    msg = update['message']
                    chat_id = msg['chat']['id']
                    user_id = msg['from']['id']
                    text = msg.get('text', '')
                    first_name = msg['from'].get('first_name', 'Foydalanuvchi')
                    process_message(chat_id, user_id, text, first_name)

# 🌐 Flask server — Render uchun port ochadi
app = Flask(__name__)

@app.route('/')
def home():
    return "🤖 AI Bot ishlayapti — Render uchun port ochiq!"

def run_flask():
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)

if __name__ == '__main__':
    threading.Thread(target=run_flask).start()
    main()
