
import os
import json
import uuid
import asyncio
from aiogram import Bot, Dispatcher, types
from aiogram.filters import CommandStart
from github import Github, Auth
from aiogram.exceptions import TelegramAPIError

# ================= НАСТРОЙКИ =================
TOKEN = "8403212330:AAHwFyXyDU99vx45jkimFdIdXjpSuLKNEyw"
GITHUB_TOKEN = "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"
GITHUB_USER = "ydydhdgk"
REPO = "ydydhdgk.github.io"
CHANNEL = "@biskvit701"
TG_LINK = "https://t.me/biskvit701"
FILES = "files"
DATA = "users.json"
# ============================================

bot = Bot(TOKEN)
dp = Dispatcher()
os.makedirs(FILES, exist_ok=True)

# ============ БАЗА ============

def load():
    if not os.path.exists(DATA):
        return {}
    with open(DATA, "r", encoding="utf-8") as f:
        return json.load(f)

def save(d):
    with open(DATA, "w", encoding="utf-8") as f:
        json.dump(d, f, indent=2)

users = load()
state = {}

# ============ ПРОВЕРКА ПОДПИСКИ ============

async def subscribed(uid):
    try:
        m = await bot.get_chat_member(CHANNEL, uid)
        return m.status in ["member", "administrator", "creator"]
    except TelegramAPIError:
        return False

# ============ МЕНЮ ============

def menu():
    return types.ReplyKeyboardMarkup(
        keyboard=[
            [types.KeyboardButton(text="🆕 Создать сайт")],
            [types.KeyboardButton(text="✏️ Изменить сайт")],
            [types.KeyboardButton(text="🌐 Мой сайт")],
            [types.KeyboardButton(text="❌ Удалить")]
        ],
        resize_keyboard=True
    )

# ============ START ============

@dp.message(CommandStart())
async def start(msg: types.Message):
    state.pop(str(msg.from_user.id), None)
    if not await subscribed(msg.from_user.id):
        await msg.answer(f"❌ Подпишись: {CHANNEL}\nПотом /start")
        return
    await msg.answer("✅ Бот готов", reply_markup=menu())

# ============ СОЗДАНИЕ САЙТА ============

@dp.message(lambda m: m.text == "🆕 Создать сайт")
async def create(msg: types.Message):
    uid = str(msg.from_user.id)
    users.setdefault(uid, {})
    state[uid] = "media"
    await msg.answer("📷 Отправь фото или видео для сайта")

# ============ МЕДИА (ФОТО / ВИДЕО) ============

@dp.message(lambda m: m.content_type in ["photo", "video"])
async def media_handler(msg: types.Message):
    uid = str(msg.from_user.id)
    if state.get(uid) not in ["media", "edit_media"]:
        return

    os.makedirs(f"{FILES}/{uid}", exist_ok=True)

    if msg.content_type == "photo":
        file = await bot.get_file(msg.photo[-1].file_id)
        path = f"{FILES}/{uid}/photo.jpg"
        await bot.download_file(file.file_path, path)
        users[uid]["media"] = path
        users[uid]["type"] = "img"

    elif msg.content_type == "video":
        file = await bot.get_file(msg.video.file_id)
        path = f"{FILES}/{uid}/video.mp4"
        await bot.download_file(file.file_path, path)
        users[uid]["media"] = path
        users[uid]["type"] = "video"

    if state.get(uid) == "edit_media":
        await msg.answer("🕒 Обновляю сайт...")
        asyncio.create_task(build(uid, msg))
    else:
        state[uid] = "music"
        await msg.answer("✅ Фото/видео получено! Теперь отправьте MP3 для сайта 🎵", reply_markup=types.ReplyKeyboardRemove())

    save(users)

# ============ МУЗЫКА ============

@dp.message(lambda m: m.content_type in ["audio", "document"])
async def music(msg: types.Message):
    uid = str(msg.from_user.id)
    if state.get(uid) not in ["music", "edit_music"]:
        return

    if msg.content_type == "audio":
        file = await bot.get_file(msg.audio.file_id)
    elif msg.content_type == "document" and msg.document.mime_type in ["audio/mpeg", "audio/mp3"]:
        file = await bot.get_file(msg.document.file_id)
    else:
        await msg.answer("❌ Неверный формат, отправьте MP3")
        return

    path = f"{FILES}/{uid}/music.mp3"
    await bot.download_file(file.file_path, path)
    users[uid]["music"] = path

    if state.get(uid) in ["edit_music"]:
        await msg.answer("🕒 Обновляю сайт...")
        asyncio.create_task(build(uid, msg))
    else:
        state[uid] = None
        await msg.answer("🕒 Создаю сайт...")
        asyncio.create_task(build(uid, msg))

    save(users)
    state.pop(uid, None)

# ================== РЕДАКТИРОВАНИЕ САЙТА ==================

@dp.message(lambda m: m.text == "✏️ Изменить сайт")
async def edit(msg: types.Message):
    uid = str(msg.from_user.id)
    if uid not in users or "site" not in users[uid]:
        await msg.answer("❌ Сайт ещё не создан", reply_markup=menu())
        return

    kb = types.ReplyKeyboardMarkup(
        keyboard=[
            [types.KeyboardButton(text="📷 Фото/Видео")],
            [types.KeyboardButton(text="🎵 Музыка")],
            [types.KeyboardButton(text="❌ Отмена")]
        ],
        resize_keyboard=True
    )

    user_data = users[uid]
    msg_text = "Выбери, что изменить:\n"
    if "media" in user_data:
        msg_text += f"📷 Текущее медиа: {os.path.basename(user_data['media'])}\n"
    if "music" in user_data:
        msg_text += f"🎵 Текущая музыка: {os.path.basename(user_data['music'])}\n"

    await msg.answer(msg_text, reply_markup=kb)
    state[uid] = "edit"

@dp.message(lambda m: m.text == "📷 Фото/Видео")
async def edit_media(msg: types.Message):
    uid = str(msg.from_user.id)
    if state.get(uid) != "edit":
        return
    state[uid] = "edit_media"
    await msg.answer(
        f"📷 Текущее медиа: {os.path.basename(users[uid].get('media','нет'))}\nОтправь новое фото или видео:",
        reply_markup=types.ReplyKeyboardRemove()
    )

@dp.message(lambda m: m.text == "🎵 Музыка")
async def edit_music(msg: types.Message):
    uid = str(msg.from_user.id)
    if state.get(uid) != "edit":
        return
    state[uid] = "edit_music"
    await msg.answer(
        f"🎵 Текущая музыка: {os.path.basename(users[uid].get('music','нет'))}\nОтправь новый MP3 файл:",
        reply_markup=types.ReplyKeyboardRemove()
    )

@dp.message(lambda m: m.text == "❌ Отмена")
async def cancel_edit(msg: types.Message):
    uid = str(msg.from_user.id)
    state.pop(uid, None)
    await msg.answer("❌ Редактирование отменено", reply_markup=menu())

# ============ МОЙ САЙТ ============

@dp.message(lambda m: m.text == "🌐 Мой сайт")
async def my(msg: types.Message):
    uid = str(msg.from_user.id)
    state.pop(uid, None)
    if uid not in users or "site" not in users[uid]:
        await msg.answer("❌ Сайт не найден", reply_markup=menu())
        return
    site = users[uid]["site"]
    url = f"https://{GITHUB_USER}.github.io/sites/{site}"
    await msg.answer(f"🌐 {url}\n⏱ Подожди 1–2 минуты для прогрузки сайта", reply_markup=menu())

# ============ УДАЛИТЬ ============

@dp.message(lambda m: m.text == "❌ Удалить")
async def delete(msg: types.Message):
    uid = str(msg.from_user.id)
    state.pop(uid, None)
    if uid in users:
        del users[uid]
        save(users)
    await msg.answer("🗑 Удалено", reply_markup=menu())

# ============ HTML & GITHUB ============

def html(uid):
    media_name = os.path.basename(users[uid]['media'])
    music_name = os.path.basename(users[uid]['music'])
    return f"""<!doctype html>
<html lang="ru">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>SoundVoulme</title>
<style>
body {{
    margin: 0; background: #000; color: #fff; font-family: Arial, sans-serif; text-align: center;
}}
.screen {{ display: none; height: 100vh; width: 100%; align-items: center; justify-content: center; flex-direction: column; }}
#screen-error {{ display: flex; cursor: pointer; }}
.error-icon {{ font-size: 120px; color: #ffcc00; }}
.error-text {{ margin-top: 20px; font-size: 20px; color: #ffcc00; }}
#screen-main {{ display: none; }}
.logo-text {{ font-size: 42px; font-weight: bold; color: #b041ff; margin-top: 20px; }}
.sub-text {{ font-size: 16px; color: white; opacity: 0.7; margin-bottom: 10px; }}
.avatar {{ width: 220px; height: 220px; border-radius: 50%; margin-top: 20px; object-fit: cover; cursor: pointer; }}
.btn {{ margin-top: 20px; padding: 10px 22px; background: #222; color: white; border: none; border-radius: 10px; font-size: 16px; cursor: pointer; }}
.btn:hover {{ background: #333; }}
</style>
</head>
<body>
<div id="screen-error" class="screen">
<div class="error-icon">⚠</div>
<div class="error-text">Произошла неизвестная ошибка</div>
</div>
<div id="screen-main" class="screen">
<div class="logo-text">SoundVoulme</div>
<div class="sub-text">by: @kondrachew</div>
<img src="assets/{media_name}" class="avatar" id="avatar">
<button class="btn" id="btnMute">Mute 🔇</button>
<a href="{TG_LINK}"><button class="btn">Telegram</button></a>
</div>
<script>
const audio = new Audio("assets/{music_name}");
audio.loop = true;
const screenError = document.getElementById("screen-error");
const screenMain = document.getElementById("screen-main");
const muteBtn = document.getElementById("btnMute");
screenError.addEventListener("click", () => {{
    screenError.style.display = "none";
    screenMain.style.display = "flex";
    audio.play();
}});
muteBtn.addEventListener("click", () => {{ audio.pause(); }});
</script>
</body>
</html>
"""

def upload(repo, path, data):
    try:
        f = repo.get_contents(path)
        repo.update_file(path, "upd", data, f.sha)
    except:
        repo.create_file(path, "new", data)

async def build(uid, msg):
    if "media" not in users[uid] or "music" not in users[uid]:
        await msg.answer("❌ Не хватает медиа или музыки для сайта")
        return

    site = users[uid].get("site") or str(uuid.uuid4())[:8]
    users[uid]["site"] = site

    g = Github(auth=Auth.Token(GITHUB_TOKEN))
    repo = g.get_user().get_repo(REPO)
    folder = f"sites/{site}"
    
    await asyncio.to_thread(upload, repo, f"{folder}/index.html", html(uid))

    # Медиа
    media_name = os.path.basename(users[uid]["media"])
    with open(users[uid]["media"], "rb") as f:
        await asyncio.to_thread(upload, repo, f"{folder}/assets/{media_name}", f.read())

    # Музыка
    music_name = os.path.basename(users[uid]["music"])
    with open(users[uid]["music"], "rb") as f:
        await asyncio.to_thread(upload, repo, f"{folder}/assets/{music_name}", f.read())

    save(users)
    state.pop(uid, None)
    await bot.send_message(
        msg.from_user.id,
        f"✅ Готово!\nhttps://{GITHUB_USER}.github.io/sites/{site}\n⏱ Подожди 1–2 минуты для прогрузки сайта",
        reply_markup=menu()
    )

# ============ RUN ============

async def main():
    await dp.start_polling(bot, skip_updates=True)

if __name__ == "__main__":
    asyncio.run(main())
