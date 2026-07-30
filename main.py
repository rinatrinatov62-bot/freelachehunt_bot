import asyncio
import sqlite3
from datetime import datetime
import xml.etree.ElementTree as ET

import aiohttp
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import CommandStart
from aiogram.types import (
    ReplyKeyboardMarkup, KeyboardButton, 
    InlineKeyboardMarkup, InlineKeyboardButton
)

# ================= ⚙️ НАСТРОЙКИ И КОНФИГУРАЦИЯ =================
TELEGRAM_BOT_TOKEN = "8800144010:AAGHRhAPJxZsWqjKtHaYC4-j42P4nGvQ0l8"
CHECK_INTERVAL = 60
RSS_URL = "https://freelancehunt.com/rss/projects"

# 📦 1. КАТЕГОРИИ И КЛЮЧЕВЫЕ СЛОВА
CATEGORIES_DATA = {
    "programming": {
        "name": "💻 Программирование",
        "keywords": [
            "python", "пайтон", "питон", "c++", "c#", "java", "javascript", "typescript", 
            "php", "html", "css", "верстка", "backend", "frontend", "бэкенд", "фронтенд", 
            "sql", "базы данных", "бот", "bot", "парсер", "parser", "парсинг", "scraping",
            "1с", "1c", "битрикс", "bitrix", "cms", "ai", "машинное обучение", "блокчейн",
            "криптовалюта", "qa", "тестирование", "разработчик", "developer", "программист"
        ]
    },
    "texts": {
        "name": "✍️ Работа с текстами",
        "keywords": [
            "текст", "тексты", "копирайтинг", "рерайтинг", "статья", "статьи", "сценарий",
            "нейминг", "слоган", "слоганы", "объявления", "редактура", "корректура",
            "стихи", "песни", "проза", "техническая документация", "ai обработка", "контент"
        ]
    },
    "translations": {
        "name": "🌐 Переводы",
        "keywords": [
            "перевод", "переводчик", "английский", "испанский", "немецкий", "польский",
            "украинский", "французский", "локализация", "по", "игры", "сайтов"
        ]
    },
    "design": {
        "name": "🎨 Дизайн и арт",
        "keywords": [
            "дизайн", "design", "3d", "ui/ux", "логотип", "баннер", "вектор", "иллюстрация",
            "инфографика", "визитка", "интерьер", "моделирование", "полиграфия", "фирменный стиль",
            "анимация", "figma", "photoshop", "illustrator"
        ]
    },
    "mobile": {
        "name": "📱 Мобильные приложения",
        "keywords": [
            "android", "ios", "iphone", "ipad", "мобильное", "flutter", "react native",
            "swift", "kotlin", "приложение"
        ]
    },
    "services": {
        "name": "🛠 Услуги",
        "keywords": [
            "автоматизация", "интеграция", "интернет-магазин", "кибербезопасность", 
            "контент-менеджер", "обработка данных", "поиск", "сбор информации", 
            "под ключ", "сопровождение", "1с-битрикс"
        ]
    },
    "media": {
        "name": "🎬 Фото, аудио и видео",
        "keywords": [
            "видео", "аудио", "монтаж", "съемка", "озвучка", "диктор", "анимация", 
            "музыка", "обработка фото", "транскрибация", "ролик", "видеореклама"
        ]
    },
    "marketing": {
        "name": "📈 Продвижение",
        "keywords": [
            "seo", "smm", "реклама", "маркетинг", "контекстная", "таргет", "pr",
            "лиды", "продажи", "email", "серм", "serm", "продвижение", "аудит"
        ]
    },
    "admin": {
        "name": "⚙️ Администрирование",
        "keywords": [
            "devops", "linux", "unix", "windows", "сервер", "системный администратор",
            "настройка по", "сети", "системотехник"
        ]
    },
    "engineering": {
        "name": "🏗 Архитектура и инжиниринг",
        "keywords": [
            "архитектура", "инжиниринг", "чертеж", "схема", "приборостроение", 
            "проектирование", "ландшафт", "autocad", "компас"
        ]
    },
    "consulting": {
        "name": "💼 Аутсорсинг и консалтинг",
        "keywords": [
            "бухгалтер", "консалтинг", "hr", "рекрутинг", "crm", "управление проектами",
            "юрист", "юридические", "клиенты"
        ]
    }
}

# 🌍 2. СТРАНЫ И РЕГИОНЫ
COUNTRIES_DATA = {
    "remote": {
        "name": "🌐 Удаленно / Все регионы",
        "keywords": ["удаленно", "любая", "все регионы", "без привязки", "remote"]
    },
    "ua": {
        "name": "🇺🇦 Украина",
        "keywords": ["украина", "україна", "киев", "київ", "львов", "одесса", "харьков", "днепр"]
    },
    "kz": {
        "name": "🇰🇿 Казахстан",
        "keywords": ["казахстан", "алматы", "астана", "шымкент", "караганда"]
    },
    "uz": {
        "name": "🇺🇿 Узбекистан",
        "keywords": ["узбекистан", "ташкент", "самарканд"]
    },
    "kg": {
        "name": "🇰🇬 Кыргызстан",
        "keywords": ["кыргызстан", "киргизия", "бишкек"]
    },
    "md": {
        "name": "🇲🇩 Молдова",
        "keywords": ["молдова", "молдавия", "кишинев"]
    },
    "ge_am_az": {
        "name": "🇬🇪 🇦🇲 🇦🇿 Грузия, Армения, Азербайджан",
        "keywords": ["грузия", "тбилиси", "армения", "ереван", "азербайджан", "баку"]
    },
    "eu": {
        "name": "🇪🇺 Страны ЕС (Польша, Германия и др.)",
        "keywords": ["польша", "германия", "чехия", "европа", "эстония", "литва", "латвия", "кипр", "испания", "италия", "франция", "нидерланды"]
    },
    "us_ca_uk": {
        "name": "🇺🇸 🇨🇦 🇬🇧 США, Канада, Великобритания",
        "keywords": ["сша", "usa", "канада", "великобритания", "англия", "london", "uk"]
    },
    "other": {
        "name": "🌐 Другие страны / Не указано",
        "keywords": []
    }
}

DEFAULT_CATEGORIES = ",".join(CATEGORIES_DATA.keys())
DEFAULT_COUNTRIES = ",".join(COUNTRIES_DATA.keys())

bot = Bot(token=TELEGRAM_BOT_TOKEN)
dp = Dispatcher()


# ================= 💾 БАЗА ДАННЫХ =================
def init_db():
    conn = sqlite3.connect("vacancies_history.db")
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sent_jobs (
            job_id TEXT PRIMARY KEY,
            title TEXT,
            location TEXT,
            category TEXT,
            country TEXT,
            created_at DATE DEFAULT (date('now'))
        )
    """)
    cursor.execute(f"""
        CREATE TABLE IF NOT EXISTS users (
            chat_id INTEGER PRIMARY KEY,
            is_active INTEGER DEFAULT 1,
            filters TEXT DEFAULT '{DEFAULT_CATEGORIES}',
            countries TEXT DEFAULT '{DEFAULT_COUNTRIES}'
        )
    """)
    conn.commit()
    conn.close()

def is_job_sent(job_id: str) -> bool:
    conn = sqlite3.connect("vacancies_history.db")
    cursor = conn.cursor()
    cursor.execute("SELECT 1 FROM sent_jobs WHERE job_id = ?", (str(job_id),))
    res = cursor.fetchone()
    conn.close()
    return res is not None

def save_job(job_id: str, title: str, location: str, category: str, country: str, date_str: str = None):
    conn = sqlite3.connect("vacancies_history.db")
    cursor = conn.cursor()
    if not date_str:
        date_str = datetime.now().strftime("%Y-%m-%d")
    cursor.execute(
        "INSERT OR IGNORE INTO sent_jobs (job_id, title, location, category, country, created_at) VALUES (?, ?, ?, ?, ?, ?)", 
        (str(job_id), title, location, category, country, date_str)
    )
    conn.commit()
    conn.close()

def register_user(chat_id: int):
    conn = sqlite3.connect("vacancies_history.db")
    cursor = conn.cursor()
    cursor.execute(
        f"INSERT OR IGNORE INTO users (chat_id, is_active, filters, countries) VALUES (?, 1, '{DEFAULT_CATEGORIES}', '{DEFAULT_COUNTRIES}')", 
        (chat_id,)
    )
    conn.commit()
    conn.close()

def set_user_active(chat_id: int, active: int):
    conn = sqlite3.connect("vacancies_history.db")
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET is_active = ? WHERE chat_id = ?", (active, chat_id))
    conn.commit()
    conn.close()

def get_user_data(chat_id: int):
    conn = sqlite3.connect("vacancies_history.db")
    cursor = conn.cursor()
    cursor.execute("SELECT is_active, filters, countries FROM users WHERE chat_id = ?", (chat_id,))
    row = cursor.fetchone()
    conn.close()
    if row:
        return {
            "is_active": row[0], 
            "filters": row[1].split(",") if row[1] else [],
            "countries": row[2].split(",") if row[2] else []
        }
    return {"is_active": 1, "filters": list(CATEGORIES_DATA.keys()), "countries": list(COUNTRIES_DATA.keys())}

def update_user_filters(chat_id: int, filters_list: list):
    conn = sqlite3.connect("vacancies_history.db")
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET filters = ? WHERE chat_id = ?", (",".join(filters_list), chat_id))
    conn.commit()
    conn.close()

def update_user_countries(chat_id: int, countries_list: list):
    conn = sqlite3.connect("vacancies_history.db")
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET countries = ? WHERE chat_id = ?", (",".join(countries_list), chat_id))
    conn.commit()
    conn.close()

def get_all_active_users():
    conn = sqlite3.connect("vacancies_history.db")
    cursor = conn.cursor()
    cursor.execute("SELECT chat_id, filters, countries FROM users WHERE is_active = 1")
    rows = cursor.fetchall()
    conn.close()
    return [
        {
            "chat_id": r[0], 
            "filters": r[1].split(",") if r[1] else [],
            "countries": r[2].split(",") if r[2] else []
        } for r in rows
    ]


# ================= 🔘 КНОПКИ И МЕНЮ =================
def get_main_keyboard():
    kb = [
        [KeyboardButton(text="▶️ Включить"), KeyboardButton(text="⏹ Выключить")],
        [KeyboardButton(text="📜 Архив заказов"), KeyboardButton(text="⚙️ Настройка фильтров")]
    ]
    return ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)

def get_archive_inline_keyboard():
    kb = [
        [InlineKeyboardButton(text="📥 Загрузить недавние заказы с биржи", callback_data="archive:fetch_all")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=kb)

def get_settings_root_keyboard():
    kb = [
        [InlineKeyboardButton(text="📂 Категории заказов", callback_data="menu:categories")],
        [InlineKeyboardButton(text="🌍 Страны и регионы", callback_data="menu:countries")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=kb)

def get_categories_inline_keyboard(chat_id: int):
    user_data = get_user_data(chat_id)
    user_filters = user_data["filters"]
    
    inline_kb = []
    for key, data in CATEGORIES_DATA.items():
        is_enabled = key in user_filters
        toggle_status = "[ 🔘 ВКЛ ]" if is_enabled else "[ ⚪️ ВЫКЛ ]"
        
        row = [
            InlineKeyboardButton(text=data['name'], callback_data=f"toggle_cat:{key}"),
            InlineKeyboardButton(text=toggle_status, callback_data=f"toggle_cat:{key}")
        ]
        inline_kb.append(row)
    
    inline_kb.append([
        InlineKeyboardButton(text="✅ Включить все", callback_data="cat_select_all"),
        InlineKeyboardButton(text="❌ Выключить все", callback_data="cat_deselect_all")
    ])
    inline_kb.append([InlineKeyboardButton(text="⬅️ Назад в Меню", callback_data="menu:root")])
        
    return InlineKeyboardMarkup(inline_keyboard=inline_kb)

def get_countries_inline_keyboard(chat_id: int):
    user_data = get_user_data(chat_id)
    user_countries = user_data["countries"]
    
    inline_kb = []
    for key, data in COUNTRIES_DATA.items():
        is_enabled = key in user_countries
        toggle_status = "[ 🔘 ВКЛ ]" if is_enabled else "[ ⚪️ ВЫКЛ ]"
        
        row = [
            InlineKeyboardButton(text=data['name'], callback_data=f"toggle_country:{key}"),
            InlineKeyboardButton(text=toggle_status, callback_data=f"toggle_country:{key}")
        ]
        inline_kb.append(row)
    
    inline_kb.append([
        InlineKeyboardButton(text="✅ Включить все", callback_data="country_select_all"),
        InlineKeyboardButton(text="❌ Выключить все", callback_data="country_deselect_all")
    ])
    inline_kb.append([InlineKeyboardButton(text="⬅️ Назад в Меню", callback_data="menu:root")])
        
    return InlineKeyboardMarkup(inline_keyboard=inline_kb)


# ================= 📡 RSS ПАРСИНГ (С ИГНОРИРОВАНИЕМ SSL) =================
async def fetch_rss_jobs():
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    }
    try:
        # Игнорируем проверку SSL-сертификата
        connector = aiohttp.TCPConnector(ssl=False)
        async with aiohttp.ClientSession(connector=connector) as session:
            async with session.get(RSS_URL, headers=headers, timeout=10) as response:
                if response.status != 200:
                    return []
                xml_data = await response.text()
                
                root = ET.fromstring(xml_data)
                items = root.findall("./channel/item")
                
                jobs = []
                for item in items:
                    title_elem = item.find("title")
                    link_elem = item.find("link")
                    desc_elem = item.find("description")
                    
                    title = title_elem.text.strip() if title_elem is not None else ""
                    link = link_elem.text.strip() if link_elem is not None else ""
                    desc = desc_elem.text.strip() if desc_elem is not None else ""

                    if title and link:
                        jobs.append({
                            "title": title,
                            "link": link,
                            "desc": desc
                        })
                return jobs
    except Exception as e:
        print(f"Ошибка получения RSS: {e}", flush=True)
        return []

def categorize_and_locate(title: str, desc: str):
    full_text = f"{title} {desc}".lower()

    matched_categories = []
    for cat_key, cat_info in CATEGORIES_DATA.items():
        if any(kw in full_text for kw in cat_info["keywords"]):
            matched_categories.append(cat_key)
            
    if not matched_categories:
        matched_categories.append("programming")

    matched_countries = []
    for c_key, c_info in COUNTRIES_DATA.items():
        if c_info["keywords"]:
            if any(kw in full_text for kw in c_info["keywords"]):
                matched_countries.append(c_key)
    if not matched_countries:
        matched_countries.append("remote")
        matched_countries.append("other")

    return matched_categories, matched_countries

async def check_new_vacancies(is_startup: bool = False):
    active_users = get_all_active_users()
    if not active_users:
        return

    now_full_date = datetime.now().strftime("%d.%m.%Y %H:%M:%S")
    jobs = await fetch_rss_jobs()

    new_jobs_found = 0

    for job in reversed(jobs):
        link = job["link"]
        title = job["title"]
        desc = job["desc"]

        if is_job_sent(link):
            continue

        new_jobs_found += 1
        matched_categories, matched_countries = categorize_and_locate(title, desc)

        save_job(link, title, "Удаленно", matched_categories[0], matched_countries[0])

        for user in active_users:
            user_cats = set(user["filters"])
            user_countries = set(user["countries"])

            cat_match = bool(set(matched_categories) & user_cats)
            country_match = bool(set(matched_countries) & user_countries)

            if cat_match and country_match:
                prefix = "⚡️ <b>Заказ с биржи:</b>\n\n" if is_startup else "💼 <b>Новый заказ!</b>\n\n"
                msg = (
                    f"{prefix}"
                    f"<b>📌 Название:</b> {title}\n"
                    f"<b>⏰ Время:</b> {now_full_date}\n\n"
                    f"🔗 <a href='{link}'>Перейти к заказу</a>"
                )
                try:
                    await bot.send_message(user["chat_id"], msg, parse_mode="HTML")
                    await asyncio.sleep(0.3)
                except Exception:
                    pass


# ================= 🔄 БЕСКОНЕЧНЫЙ ЦИКЛ =================
async def monitoring_loop():
    await check_new_vacancies(is_startup=True)
    while True:
        try:
            await check_new_vacancies(is_startup=False)
        except Exception as e:
            print(f"Ошибка цикла: {e}", flush=True)
        await asyncio.sleep(CHECK_INTERVAL)


# ================= 🤖 ОБРАБОТЧИКИ ТЕЛЕГРАМ =================
@dp.message(CommandStart())
async def start_cmd(message: types.Message):
    register_user(message.chat.id)
    set_user_active(message.chat.id, 1)
    await message.answer(
        "👋 <b>Бот запущен и мониторит вакансии через RSS!</b>\n\nНажмите ⚙️ <b>Настройка фильтров</b>, чтобы выбрать категории.",
        parse_mode="HTML",
        reply_markup=get_main_keyboard()
    )

@dp.message(F.text == "▶️ Включить")
async def enable_cmd(message: types.Message):
    register_user(message.chat.id)
    set_user_active(message.chat.id, 1)
    await message.answer("▶️ <b>Мониторинг ВКЛЮЧЕН!</b>", parse_mode="HTML", reply_markup=get_main_keyboard())

@dp.message(F.text == "⏹ Выключить")
async def stop_cmd(message: types.Message):
    set_user_active(message.chat.id, 0)
    await message.answer("⏹ <b>Мониторинг ВЫКЛЮЧЕН.</b>", parse_mode="HTML", reply_markup=get_main_keyboard())

@dp.message(F.text == "📜 Архив заказов")
async def archive_cmd(message: types.Message):
    register_user(message.chat.id)
    await message.answer(
        "📜 <b>Архив заказов</b>\n\nНажмите кнопку ниже, чтобы загрузить свежие заказы с биржи:",
        parse_mode="HTML",
        reply_markup=get_archive_inline_keyboard()
    )

@dp.callback_query(F.data.startswith("archive:"))
async def process_archive(callback: types.CallbackQuery):
    chat_id = callback.message.chat.id
    user_data = get_user_data(chat_id)
    user_filters = set(user_data["filters"])
    user_countries = set(user_data["countries"])

    await callback.answer("⏳ Сканируем RSS ленту...")
    status_msg = await callback.message.answer("🔎 <i>Загружаем последние заказы с биржи...</i>", parse_mode="HTML")

    jobs = await fetch_rss_jobs()
    
    try:
        await status_msg.delete()
    except Exception:
        pass

    filtered_jobs = []
    for j in jobs:
        cats, cnts = categorize_and_locate(j["title"], j["desc"])
        cat_match = bool(set(cats) & user_filters) if user_filters else True
        cnt_match = bool(set(cnts) & user_countries) if user_countries else True
        
        if cat_match and cnt_match:
            filtered_jobs.append(j)

    if not filtered_jobs:
        await callback.message.answer(
            "📦 <b>Архив заказов:</b>\n\nК сожалению, совпадений по вашим фильтрам не найдено.\n"
            "💡 Попробуйте включить больше категорий в Настройках.",
            parse_mode="HTML"
        )
        return

    await callback.message.answer(
        f"📦 <b>Найдено {len(filtered_jobs)} заказов из свежей ленты биржи:</b>", 
        parse_mode="HTML"
    )

    for i in range(0, len(filtered_jobs), 5):
        chunk = filtered_jobs[i:i+5]
        msg_text = ""
        for j in chunk:
            msg_text += (
                f"📌 <b>{j['title']}</b>\n"
                f"🔗 <a href='{j['link']}'>Открыть заказ</a>\n\n"
            )
        await callback.message.answer(msg_text, parse_mode="HTML", disable_web_page_preview=True)
        await asyncio.sleep(0.3)

@dp.message(F.text == "⚙️ Настройка фильтров")
async def filters_cmd(message: types.Message):
    register_user(message.chat.id)
    await message.answer(
        "⚙️ <b>Раздел настроек:</b>\n\nВыберите, что именно вы хотите настроить:",
        parse_mode="HTML",
        reply_markup=get_settings_root_keyboard()
    )

@dp.callback_query(F.data.startswith("menu:"))
async def menu_navigation(callback: types.CallbackQuery):
    section = callback.data.split(":")[1]
    chat_id = callback.message.chat.id

    if section == "root":
        await callback.message.edit_text(
            "⚙️ <b>Раздел настроек:</b>\n\nВыберите, что именно вы хотите настроить:",
            parse_mode="HTML",
            reply_markup=get_settings_root_keyboard()
        )
    elif section == "categories":
        await callback.message.edit_text(
            "📂 <b>Настройка категорий:</b>\n\nВключайте и выключайте направления тумблерами справа:",
            parse_mode="HTML",
            reply_markup=get_categories_inline_keyboard(chat_id)
        )
    elif section == "countries":
        await callback.message.edit_text(
            "🌍 <b>Настройка стран и регионов:</b>\n\nВыберите, заказы из каких стран вы хотите получать:",
            parse_mode="HTML",
            reply_markup=get_countries_inline_keyboard(chat_id)
        )
    await callback.answer()

@dp.callback_query(F.data.startswith("toggle_cat:"))
async def toggle_category(callback: types.CallbackQuery):
    cat_key = callback.data.split(":")[1]
    chat_id = callback.message.chat.id
    
    user_data = get_user_data(chat_id)
    user_filters = user_data["filters"]
    
    if cat_key in user_filters:
        user_filters.remove(cat_key)
    else:
        user_filters.append(cat_key)
        
    update_user_filters(chat_id, user_filters)
    await callback.message.edit_reply_markup(reply_markup=get_categories_inline_keyboard(chat_id))
    await callback.answer()

@dp.callback_query(F.data == "cat_select_all")
async def select_all_cats(callback: types.CallbackQuery):
    chat_id = callback.message.chat.id
    update_user_filters(chat_id, list(CATEGORIES_DATA.keys()))
    await callback.message.edit_reply_markup(reply_markup=get_categories_inline_keyboard(chat_id))
    await callback.answer("Все категории включены 🔘")

@dp.callback_query(F.data == "cat_deselect_all")
async def deselect_all_cats(callback: types.CallbackQuery):
    chat_id = callback.message.chat.id
    update_user_filters(chat_id, [])
    await callback.message.edit_reply_markup(reply_markup=get_categories_inline_keyboard(chat_id))
    await callback.answer("Все категории выключены ⚪️")

@dp.callback_query(F.data.startswith("toggle_country:"))
async def toggle_country(callback: types.CallbackQuery):
    c_key = callback.data.split(":")[1]
    chat_id = callback.message.chat.id
    
    user_data = get_user_data(chat_id)
    user_countries = user_data["countries"]
    
    if c_key in user_countries:
        user_countries.remove(c_key)
    else:
        user_countries.append(c_key)
        
    update_user_countries(chat_id, user_countries)
    await callback.message.edit_reply_markup(reply_markup=get_countries_inline_keyboard(chat_id))
    await callback.answer()

@dp.callback_query(F.data == "country_select_all")
async def select_all_countries(callback: types.CallbackQuery):
    chat_id = callback.message.chat.id
    update_user_countries(chat_id, list(COUNTRIES_DATA.keys()))
    await callback.message.edit_reply_markup(reply_markup=get_countries_inline_keyboard(chat_id))
    await callback.answer("Все страны включены 🔘")

@dp.callback_query(F.data == "country_deselect_all")
async def deselect_all_countries(callback: types.CallbackQuery):
    chat_id = callback.message.chat.id
    update_user_countries(chat_id, [])
    await callback.message.edit_reply_markup(reply_markup=get_countries_inline_keyboard(chat_id))
    await callback.answer("Все страны выключены ⚪️")


# ================= 🚀 ТОЧКА ВХОДА =================
async def main():
    init_db()
    print("🤖 Бот запущен! Работаем через RSS...", flush=True)
    asyncio.create_task(monitoring_loop())
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())