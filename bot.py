import telebot
from telebot import types
import random
import os
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

# ⬇️ ВСТАВЬ СЮДА СВОЙ ТОКЕН В КАВЫЧКИ ⬇️
BOT_TOKEN = "9008998627:AAHmjOHXDQCjxG68vVtszFgNXRpMN8uDmZU"  

# ⬇️ ТВОЙ ID (Главный админ) ⬇️
ADMIN_ID = 216926690  

# ⬇️ ID ДРУГА (Модератор) ⬇️ (Если друга пока нет, оставь 0)
MODERATOR_ID = 7748053828  

bot = telebot.TeleBot(BOT_TOKEN)
user_packages = {}
user_currencies = {} 
user_codes = {} 
admin_states = {}

BAN_FILE = "banned_users.txt"

def load_bans():
    if os.path.exists(BAN_FILE):
        with open(BAN_FILE, "r") as f:
            return set(int(line.strip()) for line in f if line.strip())
    return set()

def save_ban(user_id):
    with open(BAN_FILE, "a") as f:
        f.write(f"{user_id}\n")

banned_users = load_bans()

def is_banned(message_or_call):
    user_id = message_or_call.from_user.id
    if user_id in banned_users:
        if isinstance(message_or_call, types.Message):
            bot.send_message(user_id, "⛔ Вы заблокированы за нарушение правил.")
        elif isinstance(message_or_call, types.CallbackQuery):
            bot.answer_callback_query(message_or_call.id, "⛔ Вы заблокированы.", show_alert=True)
        return True
    return False

@bot.message_handler(commands=['start'])
def start(message):
    if is_banned(message): return
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.add("💸 Получить выплату", "📊 Прайс-лист", "ℹ️ Информация")
    bot.send_message(message.chat.id, "Привет! Выбери действие:", reply_markup=markup)

@bot.message_handler(func=lambda m: m.text == "💸 Получить выплату")
def choose_package(message):
    if is_banned(message): return
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("15 комментариев", callback_data="pay_15"))
    markup.add(types.InlineKeyboardButton("50 комментариев", callback_data="pay_50"))
    markup.add(types.InlineKeyboardButton("100 комментариев", callback_data="pay_100"))
    markup.add(types.InlineKeyboardButton("1000 комментариев", callback_data="pay_1000"))
    bot.send_message(message.chat.id, "Выберите 1 из 4 пунктов:", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith("pay_"))
def package_selected(call):
    if is_banned(call): return
    count = call.data.split("_")[1]
    user_packages[call.from_user.id] = count
    unique_code = f"NFTUP-{random.randint(1000, 9999)}"
    user_codes[call.from_user.id] = unique_code
    bot.answer_callback_query(call.id)
    
    text = (f"Вы выбрали {count} комментариев.\n\n"
            f"⚠️ <b>Ваш уникальный код:</b> <code>{unique_code}</code>\n\n"
            f"Запишите видео по правилам:\n"
            f"1. Покажите этот код в чате бота.\n"
            f"2. Перейдите в TikTok и покажите ваши комментарии с упоминанием NFTUP. После этого обновите страницу.\n\n"
            f"Отправьте получившееся видео сюда.")
    bot.send_message(call.message.chat.id, text, parse_mode="HTML")

@bot.message_handler(content_types=['video', 'document'])
def handle_video(message):
    if is_banned(message): return
    if message.from_user.id not in user_packages:
        bot.reply_to(message, "Сначала выберите пакет через кнопку «Получить выплату».")
        return
    
    count = user_packages[message.from_user.id]
    code = user_codes.get(message.from_user.id, "неизвестно")
    
    bot.reply_to(message, "✅ Ваше видео отправлено, ожидайте проверки.")
    
    admin_text = (f"🎬 <b>Новая заявка на проверку!</b>\n"
                  f"Пользователь: @{message.from_user.username} (ID: {message.from_user.id})\n"
                  f"Пакет: {count} комментариев\n"
                  f"Код: {code}\n\n"
                  f"Выберите действие:")
    
    # Кнопки для главного админа (с баном)
    markup_main = types.InlineKeyboardMarkup()
    markup_main.row(
        types.InlineKeyboardButton("✅ Одобрить", callback_data=f"approve_{message.from_user.id}"),
        types.InlineKeyboardButton("⚠️ Отклонить", callback_data=f"reject_reason_{message.from_user.id}"),
        types.InlineKeyboardButton("❌ Бан", callback_data=f"reject_ban_{message.from_user.id}")
    )
    
    # Кнопки для модератора (без бана)
    markup_mod = types.InlineKeyboardMarkup()
    markup_mod.row(
        types.InlineKeyboardButton("✅ Одобрить", callback_data=f"approve_{message.from_user.id}"),
        types.InlineKeyboardButton("⚠️ Отклонить", callback_data=f"reject_reason_{message.from_user.id}")
    )
    
    # Отправляем главному админу
    bot.send_message(ADMIN_ID, admin_text, reply_markup=markup_main, parse_mode="HTML")
    bot.forward_message(ADMIN_ID, message.chat.id, message.message_id)
    
    # Отправляем модератору (если он указан и нажал старт)
    if MODERATOR_ID != 0:
        try:
            bot.send_message(MODERATOR_ID, admin_text, reply_markup=markup_mod, parse_mode="HTML")
            bot.forward_message(MODERATOR_ID, message.chat.id, message.message_id)
        except Exception:
            pass

@bot.callback_query_handler(func=lambda call: call.data.startswith("approve_") and call.from_user.id in [ADMIN_ID, MODERATOR_ID])
def admin_approve_video(call):
    user_id = int(call.data.split("_")[1])
    
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("Grams", callback_data=f"cur_grams_{user_id}"))
    markup.add(types.InlineKeyboardButton("Stars", callback_data=f"cur_stars_{user_id}"))
    markup.add(types.InlineKeyboardButton("Rub", callback_data=f"cur_rub_{user_id}"))
    
    try:
        bot.send_message(user_id, "🎉 Проверка прошла успешно!\nВыберите валюту выплаты:", reply_markup=markup)
        bot.answer_callback_query(call.id, "Одобрено!")
        bot.edit_message_reply_markup(call.message.chat.id, call.message.message_id, reply_markup=None)
    except Exception:
        bot.answer_callback_query(call.id, "Ошибка: возможно, пользователь заблокировал бота.")

@bot.callback_query_handler(func=lambda call: call.data.startswith("reject_reason_") and call.from_user.id in [ADMIN_ID, MODERATOR_ID])
def admin_reject_reason(call):
    user_id = int(call.data.split("_")[2])
    
    admin_states[call.from_user.id] = user_id
    
    bot.answer_callback_query(call.id)
    bot.send_message(call.from_user.id, f"Введите причину отклонения для пользователя (ID: {user_id}):\n\n(Напишите текст в чат)")
    bot.edit_message_reply_markup(call.message.chat.id, call.message.message_id, reply_markup=None)

@bot.callback_query_handler(func=lambda call: call.data.startswith("reject_ban_") and call.from_user.id == ADMIN_ID)
def admin_reject_ban(call):
    user_id = int(call.data.split("_")[2])
    
    if user_id not in banned_users:
        banned_users.add(user_id)
        save_ban(user_id)
        
    try:
        bot.send_message(user_id, "❌ Ваша заявка отклонена. Вы заблокированы за нарушение правил.")
    except Exception:
        pass
        
    bot.answer_callback_query(call.id, "Пользователь забанен!")
    bot.edit_message_reply_markup(call.message.chat.id, call.message.message_id, reply_markup=None)

@bot.message_handler(func=lambda message: message.from_user.id in [ADMIN_ID, MODERATOR_ID] and message.from_user.id in admin_states)
def send_reason_to_user(message):
    user_id = admin_states[message.from_user.id]
    reason = message.text
    
    try:
        bot.send_message(user_id, f"⚠️ <b>Ваша заявка отклонена!</b>\n\n<b>Причина:</b> {reason}\n\nВы можете исправить ошибку и отправить видео заново, нажав /start.", parse_mode="HTML")
        bot.reply_to(message, "✅ Причина отправлена пользователю.")
    except Exception:
        bot.reply_to(message, "Ошибка: пользователь заблокировал бота.")
        
    del admin_states[message.from_user.id]

@bot.message_handler(func=lambda m: m.text == "📊 Прайс-лист")
def prices(message):
    if is_banned(message): return
    price_text = (
        "15 комментариев — 15 Stars | 20 ₽ | 0.32 Gram\n"
        "50 комментариев — 25 Stars | 30 ₽ | 0.48 Gram\n"
        "100 комментариев — 50 Stars | 55 ₽ | 0.89 Gram\n"
        "1000 комментариев — 100 Stars | 110 ₽ | 1.79 Gram"
    )
    bot.send_message(message.chat.id, price_text)

@bot.message_handler(func=lambda m: m.text == "ℹ️ Информация")
def info(message):
    if is_banned(message): return
    info_text = (
        "📌 <b>Официальная информация</b>\n\n"
        "Добро пожаловать в бот <b>NFTUP Comments</b>! Мы платим за качественные комментарии.\n\n"
        "⚙️ <b>Как это работает:</b>\n"
        "1. Выберите пакет и получите уникальный код.\n"
        "2. Запишите видео: покажите код, затем ваши комментарии в TikTok. После этого обновите страницу.\n"
        "3. Отправьте видео и дождитесь проверки.\n"
        "4. Выберите валюту, укажите реквизиты и ссылку на TikTok.\n\n"
        "⏱ <b>Сроки выплат:</b> до 3 рабочих дней.\n\n"
        "⚠️ <b>Правила:</b>\n"
        "— <b>Удалять комментарии до выплаты запрещено!</b> Проверяем перед переводом. Удалили — отмена выплаты и бан.\n\n"
        "📢 <b>Наш официальный канал:</b> <a href='https://t.me/NewsNFTUP'>Новости NFTUP</a>\n"
        "👨‍💻 <b>Создатель:</b> <a href='https://t.me/wliyatelniy'>@wliyatelniy</a>\n"
        "❓ <b>Поддержка:</b> <a href='https://t.me/Russiasova'>@Russiasova</a>\n\n"
        "Спасибо, что выбираете NFTUP! 🤝"
    )
    bot.send_message(message.chat.id, info_text, parse_mode="HTML", disable_web_page_preview=True)

@bot.callback_query_handler(func=lambda call: call.data.startswith("cur_"))
def currency_selected(call):
    if is_banned(call): return
    data_parts = call.data.split("_")
    currency = data_parts[1]
    user_id = int(data_parts[2])
    
    user_currencies[user_id] = currency
    bot.answer_callback_query(call.id)
    
    if currency == "grams":
        bot.send_message(user_id, "Вы выбрали <b>Grams</b>.\nПожалуйста, отправьте ссылку на ваш кошелек (TON).", parse_mode="HTML")
    elif currency == "stars":
        bot.send_message(user_id, "Вы выбрали <b>Stars</b>.\nПожалуйста, отправьте ваш юзернейм в Telegram (например, @username).", parse_mode="HTML")
    elif currency == "rub":
        bot.send_message(user_id, "Вы выбрали <b>Rub</b>.\nПожалуйста, отправьте номер вашей карты или номер телефона (СБП).", parse_mode="HTML")

@bot.message_handler(func=lambda message: message.from_user.id in user_currencies)
def get_requisites(message):
    if is_banned(message): return
    user_id = message.from_user.id
    currency = user_currencies[user_id]
    requisites = message.text
    
    bot.send_message(message.chat.id, "✅ Заявка принята! Модератор проверит комментарии перед оплатой.")
    
    markup = types.InlineKeyboardMarkup()
    paid_btn = types.InlineKeyboardButton("💸 Выплата отправлена", callback_data=f"paid_{user_id}")
    markup.add(paid_btn)
    
    admin_text = (f"💰 <b>Заявка на выплату!</b>\n"
                  f"Пользователь: @{message.from_user.username} (ID: {user_id})\n"
                  f"Валюта: {currency.capitalize()}\n"
                  f"Реквизиты: <code>{requisites}</code>\n\n"
                  f"Проверьте TikTok и переведите деньги:")
                  
    bot.send_message(ADMIN_ID, admin_text, reply_markup=markup, parse_mode="HTML")
    if MODERATOR_ID != 0:
        try:
            bot.send_message(MODERATOR_ID, admin_text, reply_markup=markup, parse_mode="HTML")
        except Exception:
            pass
    del user_currencies[user_id]

@bot.callback_query_handler(func=lambda call: call.data.startswith("paid_") and call.from_user.id in [ADMIN_ID, MODERATOR_ID])
def admin_paid(call):
    user_id = int(call.data.split("_")[1])
    
    try:
        bot.send_message(user_id, "💸 <b>Выплата успешно отправлена!</b>\nСпасибо, что работаете с NFTUP! 🤝", parse_mode="HTML")
        bot.answer_callback_query(call.id, "Уведомление отправлено!")
        bot.edit_message_reply_markup(call.message.chat.id, call.message.message_id, reply_markup=None)
    except Exception:
        bot.answer_callback_query(call.id, "Ошибка при отправке.")

# --- КОД ДЛЯ RENDER (чтобы бот не засыпал) ---
class SimpleHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"Bot is running!")

def run_server():
    server = HTTPServer(('0.0.0.0', 10000), SimpleHandler)
    server.serve_forever()

threading.Thread(target=run_server, daemon=True).start()

bot.infinity_polling()
