import requests
import json
import time
import logging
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
    """Foydalanuvchi sessiyasini olish"""
    if user_id not in user_sessions:
        user_sessions[user_id] = {
            'chat_history': [],
            'message_count': 0,
            'last_active': time.time()
        }
    return user_sessions[user_id]

def send_telegram_message(chat_id, text, parse_mode='HTML'):
    """Telegramga xabar yuborish"""
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    data = {
        'chat_id': chat_id,
        'text': text,
        'parse_mode': parse_mode
    }
    
    try:
        response = requests.post(url, json=data, timeout=10)
        return response.json()
    except Exception as e:
        print(f"Xabar yuborish xatosi: {e}")
        return None

def delete_telegram_message(chat_id, message_id):
    """Xabarni o'chirish"""
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/deleteMessage"
    data = {
        'chat_id': chat_id,
        'message_id': message_id
    }
    
    try:
        requests.post(url, json=data)
    except:
        pass

def ask_gemini(question, chat_history=None):
    """Google Gemini 2.5 Flash ga savol berish"""
    try:
        # Chat tarixini tayyorlash
        contents = []
        
        # Sistemaga yo'riqnoma
        system_prompt = """Siz foydali, batafsil va aniq javob beradigan AI yordamchisiz. 
Foydalanuvchilarga turli mavzularda yordam bering.
O'zbek, rus va ingliz tillarida javob bera olasiz.
Javoblaringiz tushunarli va foydali bo'lsin.
Har doim hurmatli va yordamchi bo'ling."""
        
        # Agar chat tarixi bo'lsa
        if chat_history:
            for msg in chat_history:
                contents.append(msg['text'])
        else:
            contents.append(system_prompt)
        
        contents.append(question)
        
        # Gemini AI ga so'rov yuborish
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=contents
        )
        
        return response.text
        
    except Exception as e:
        return f"❌ AI xatosi: {str(e)}"

def process_message(chat_id, user_id, text, first_name):
    """Xabarni qayta ishlash"""
    try:
        # Kutish xabarini yuborish
        wait_msg = send_telegram_message(chat_id, "🔄 <b>AI javob tayyorlayapti...</b>")
        wait_msg_id = wait_msg['result']['message_id'] if wait_msg and 'result' in wait_msg else None
        
        # Chat tarixini olish
        session = get_user_session(user_id)
        chat_history = session['chat_history']
        
        # Gemini AI dan javob so'rash
        response = ask_gemini(text, chat_history)
        
        # Kutish xabarini o'chirish
        if wait_msg_id:
            delete_telegram_message(chat_id, wait_msg_id)
        
        # Chat tarixini yangilash
        session['chat_history'].append({"role": "user", "text": text})
        session['chat_history'].append({"role": "assistant", "text": response})
        session['message_count'] += 1
        session['last_active'] = time.time()
        
        # Tarixni cheklash (oxirgi 10 ta suhbat)
        if len(session['chat_history']) > 20:
            session['chat_history'] = session['chat_history'][-20:]
        
        # Javobni yuborish
        send_telegram_message(chat_id, response)
        
    except Exception as e:
        send_telegram_message(chat_id, f"❌ Xatolik yuz berdi: {str(e)}")

def get_updates(offset=None):
    """Yangi yangilanishlarni olish"""
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/getUpdates"
    params = {'timeout': 30, 'offset': offset}
    
    try:
        response = requests.get(url, params=params, timeout=35)
        return response.json()
    except Exception as e:
        print(f"Updates olish xatosi: {e}")
        return None

def main():
    print("🚀 AI Bot ishga tushirilmoqda...")
    
    # Tokenlarni tekshirish
    if TELEGRAM_BOT_TOKEN == "YOUR_TELEGRAM_BOT_TOKEN":
        print("❌ Iltimos, TELEGRAM_BOT_TOKEN ni kiriting!")
        return
        
    if GEMINI_API_KEY == "YOUR_GEMINI_API_KEY":
        print("❌ Iltimos, GEMINI_API_KEY ni kiriting!")
        return
    
    # Gemini client ni tekshirish
    try:
        test_response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents="Salom, test"
        )
        print("✅ Gemini AI muvaffaqiyatli ulandi!")
    except Exception as e:
        print(f"❌ Gemini ulanish xatosi: {e}")
        return
    
    print("✅ Barcha sozlamalar tekshirildi")
    print("🤖 Bot ishga tushdi...")
    print("📍 Model: gemini-2.5-flash")
    print("👤 Developer: @yahyobek_04_26")
    print("⏳ Yangilanishlar kutilmoqda...")
    
    last_update_id = None
    
    while True:
        try:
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
                        
                        print(f"📩 {first_name}: {text}")
                        
                        # Commandalar
                        if text == '/start':
                            welcome = f"""🤖 <b>Assalomu alaykum {first_name}!</b>

Men <b>Google Gemini 2.5 Flash</b> bilan ishlaydigan mukammal AI yordamchiman! 

🎯 <b>Menga savolingizni bering:</b>
• 📚 Dasturlash va texnologiya
• 🔬 Matematika va fan  
• 📖 Til va adabiyot
• 💼 Biznes va marketing
• 🏃 Sport va sog'ligni saqlash
• 🎨 San'at va ijod
• 📊 Tadqiqot va loyihalar

💡 <b>Misol savollar:</b>
• "Python dasturlashda OOP nima?"
• "Sunnat to'g'risida batafsil ma'lumot bering"
• "Biznes reja qanday yoziladi?"
• "O'zbekiston tarixi haqida gapiring"
• "Fizikadan masala yechishda yordam ber"

⚡ <b>Qo'shimcha imkoniyatlar:</b>
✅ Eng yangi Gemini 2.5 Flash modeli
✅ Kontekstni eslab qolish
✅ 40+ tilni qo'llab-quvvatlash  
✅ Tez va aniq javoblar
✅ Xavfsiz va ishonchli

🚀 <b>Yozishni boshlang!</b>"""
                            send_telegram_message(chat_id, welcome)
                            
                        elif text == '/help':
                            help_text = """🆘 <b>Yordam</b>

<b>Buyruqlar ro'yxati:</b>
/start - Botni ishga tushirish
/help - Yordam ko'rsatish  
/about - Bot haqida ma'lumot
/stats - Sizning statistikangiz
/clear - Chat tarixini tozalash

<b>Qanday foydalanish:</b>
Shunchaki savolingizni yozing va yuboring. Men Google Gemini 2.5 Flash AI yordamida batafsil javob beraman.

<b>Muammo bo'lsa:</b> @yahyobek_04_26"""
                            send_telegram_message(chat_id, help_text)
                            
                        elif text == '/about':
                            about_text = """🤖 <b>AI Bot Haqida</b>

<b>Texnologiyalar:</b>
• Google Gemini 2.5 Flash AI
• Python requests
• google-genai kutubxonasi

<b>Imkoniyatlar:</b>
✅ Haqiqiy Sun'iy Intellekt
✅ Eng yangi Gemini 2.5 Flash modeli
✅ Kontekstni eslab qolish
✅ Tez va aniq javoblar
✅ Ko'p tilli qo'llab-quvvatlash

<b>Model:</b> gemini-2.5-flash
<b>Developer:</b> @yahyobek_04_26
<b>Platforma:</b> Google AI Studio"""
                            send_telegram_message(chat_id, about_text)
                            
                        elif text == '/stats':
                            session = get_user_session(user_id)
                            stats_text = f"""📊 <b>Statistika</b>

👤 <b>Foydalanuvchi:</b> {first_name}
💬 <b>Xabarlar soni:</b> {session['message_count']}
💾 <b>Chat tarixi:</b> {len(session['chat_history'])} ta xabar
🕐 <b>Oxirgi faollik:</b> {time.strftime('%Y-%m-%d %H:%M', time.localtime(session['last_active']))}

<code>/clear</code> - tarixni tozalash"""
                            send_telegram_message(chat_id, stats_text)
                            
                        elif text == '/clear':
                            session = get_user_session(user_id)
                            session['chat_history'] = []
                            send_telegram_message(chat_id, "✅ <b>Chat tarixi tozalandi!</b> Yangi suhbat boshlanadi.")
                            
                        elif text.startswith('/'):
                            send_telegram_message(chat_id, "❌ <b>Noma'lum buyruq!</b>\n/help - yordam olish uchun")
                            
                        else:
                            # Oddiy xabarni qayta ishlash
                            process_message(chat_id, user_id, text, first_name)
                            
        except Exception as e:
            print(f"❌ Asosiy tsikl xatosi: {e}")
            time.sleep(5)
            import os
import threading
from flask import Flask

# Flask server yaratamiz
app = Flask(__name__)

@app.route('/')
def home():
    return "🤖 AI Bot ishlayapti — Render uchun port ochiq!"

def run_flask():
    # Render server tomonidan berilgan portni olamiz
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)

if __name__ == '__main__':
    # Flask serverni alohida threadda ishga tushuramiz
    threading.Thread(target=run_flask).start()

    # Asosiy bot funksiyasini chaqiramiz
    main()

if __name__ == '__main__':
    main()
    import os
from flask import Flask

# Flask server yaratamiz
app = Flask(__name__)

@app.route('/')
def home():
    return "🤖 AI Bot ishlayapti — Render uchun port ochiq!"

def run_flask():
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)

if __name__ == '__main__':
    # Flask serverni alohida threadda ishga tushuramiz
    import threading
    threading.Thread(target=run_flask).start()

    # Asosiy Telegram bot funksiyasi
    main()
