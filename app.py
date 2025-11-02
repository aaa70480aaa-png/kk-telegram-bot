import os
import re
from fastapi import FastAPI, Request, Response
from telegram import Update
from telegram.constants import ParseMode, ChatType
from telegram.ext import Application, CommandHandler, MessageHandler, filters

# === Environment variables ===
TOKEN = os.environ["BOT_TOKEN"]                                # BotFather token
ADMIN_GROUP_ID = int(os.environ.get("ADMIN_GROUP_ID", "-100")) # 先可用假值，之後用 /groupid 取真值
BASE_URL = os.environ["APP_BASE_URL"]                          # 例: https://kk-telegram-bot.onrender.com
WEBHOOK_SECRET = os.environ.get("WEBHOOK_SECRET", "webhook")   # webhook 路徑片段
# 可選：逗號分隔的管理員數字 ID（白名單），例 "123,456"
ALLOWED_ADMINS_ENV = os.environ.get("ALLOWED_ADMINS", "").strip()
ALLOWED_ADMINS = {int(x) for x in ALLOWED_ADMINS_ENV.split(",") if x.strip().isdigit()}

# === PTB Application ===
tg_app: Application = Application.builder().token(TOKEN).build()

# === FastAPI app ===
app = FastAPI()

# === Helpers ===
UID_TAG = re.compile(r"\[uid:(\d+)\]")

def trim(text: str, limit: int = 4000) -> str:
    return text if len(text) <= limit else text[: limit - 10] + "…(truncated)"

def user_label(user) -> str:
    parts = []
    if user.first_name:
        parts.append(user.first_name)
    if user.last_name:
        parts.append(user.last_name)
    name = " ".join(parts).strip()
    return (f"{name} @{user.username}".strip() if user.username else name) or f"id:{user.id}"

# === Commands ===
async def cmd_start(update: Update, _):
    if update.effective_chat.type == ChatType.PRIVATE:
        await update.message.reply_text("嗨～這裡是客服機器人，直接輸入問題就可以囉！")

async def cmd_groupid(update: Update, _):
    if update.effective_chat.type in (ChatType.GROUP, ChatType.SUPERGROUP):
        await update.message.reply_text(f"Group ID：{update.effective_chat.id}")

async def cmd_whoami(update: Update, _):
    u = update.effective_user
    await update.message.reply_text(f"你的 Telegram 數字ID：{u.id}\n(提供給管理員設定白名單用)")

# === Handlers ===
async def from_user_to_admin(update: Update, context):
    """使用者私聊 → 轉發到管理群（帶 [uid:xxx] 標記）"""
    if update.effective_chat.type != ChatType.PRIVATE:
        return

    u = update.effective_user
    prefix = f"[uid:{u.id}] {user_label(u)}"
    msg = update.message

    if msg.text:
        await context.bot.send_message(chat_id=ADMIN_GROUP_ID, text=f"{prefix}\n{trim(msg.text)}")
        return

    if msg.sticker:
        await context.bot.send_sticker(chat_id=ADMIN_GROUP_ID, sticker=msg.sticker.file_id)
        await context.bot.send_message(chat_id=ADMIN_GROUP_ID, text=f"{prefix}\n(Sticker)")
        return

    if msg.photo:
        await context.bot.send_photo(chat_id=ADMIN_GROUP_ID, photo=msg.photo[-1].file_id,
                                     caption=f"{prefix}\n{msg.caption or '(Photo)'}")
        return

    if msg.document:
        await context.bot.send_document(chat_id=ADMIN_GROUP_ID, document=msg.document.file_id,
                                        caption=f"{prefix}\n{msg.caption or '(Document)'}")
        return

    if msg.voice:
        await context.bot.send_voice(chat_id=ADMIN_GROUP_ID, voice=msg.voice.file_id,
                                     caption=f"{prefix}\n(Voice)")
        return

    if msg.video:
        await context.bot.send_video(chat_id=ADMIN_GROUP_ID, video=msg.video.file_id,
                                     caption=f"{prefix}\n(Video)")
        return

    await context.bot.send_message(chat_id=ADMIN_GROUP_ID, text=f"{prefix}\n(Unsupported message type)")

async def from_admin_to_user(update: Update, context):
    """管理群回覆 → 回到對應用戶（必須用 Reply 回覆帶 tag 的訊息）"""
    if update.effective_chat.id != ADMIN_GROUP_ID:
        return

    msg = update.message
    if not msg.reply_to_message:
        return

    seed = (msg.reply_to_message.text or msg.reply_to_message.caption or "")
    m = UID_TAG.search(seed)
    if not m:
        return
    uid = int(m.group(1))

    if ALLOWED_ADMINS and (msg.from_user.id not in ALLOWED_ADMINS):
        await msg.reply_text("你沒有回覆權限，請找管理員設定白名單（ALLOWED_ADMINS）。")
        return

    if msg.text:
        await context.bot.send_message(chat_id=uid, text=trim(msg.text), parse_mode=ParseMode.HTML)
        return
    if msg.photo:
        await context.bot.send_photo(chat_id=uid, photo=msg.photo[-1].file_id, caption=msg.caption)
        return
    if msg.document:
        await context.bot.send_document(chat_id=uid, document=msg.document.file_id, caption=msg.caption)
        return
    if msg.voice:
        await context.bot.send_voice(chat_id=uid, voice=msg.voice.file_id, caption=msg.caption)
        return
    if msg.video:
        await context.bot.send_video(chat_id=uid, video=msg.video.file_id, caption=msg.caption)
        return

    await context.bot.send_message(chat_id=uid, text="(收到客服回覆，但目前不支援此訊息型態)")

# 綁定 handlers
tg_app.add_handler(CommandHandler("start", cmd_start))
tg_app.add_handler(CommandHandler("groupid", cmd_groupid))
tg_app.add_handler(CommandHandler("whoami", cmd_whoami))
tg_app.add_handler(MessageHandler(filters.ChatType.PRIVATE & ~filters.COMMAND, from_user_to_admin))
tg_app.add_handler(MessageHandler(filters.ALL, from_admin_to_user))

# === FastAPI routes ===
@app.post("/{secret_path}")
async def webhook(secret_path: str, req: Request):
    if secret_path != WEBHOOK_SECRET:
        return Response(status_code=404)
    data = await req.json()
    update = Update.de_json(data, tg_app.bot)
    await tg_app.process_update(update)
    return Response(status_code=200)

@app.get("/")
async def health():
    return {"ok": True}

# === Proper lifecycle for PTB v21 with FastAPI ===
@app.on_event("startup")
async def on_startup():
    # 先初始化與啟動 PTB Application，之後才能 process_update
    await tg_app.initialize()
    await tg_app.start()
    # 綁定 webhook
    await tg_app.bot.set_webhook(f"{BASE_URL.rstrip('/')}/{WEBHOOK_SECRET}")

@app.on_event("shutdown")
async def on_shutdown():
    # 可選：也可刪除 webhook：await tg_app.bot.delete_webhook()
    await tg_app.stop()
    await tg_app.shutdown()

if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", "8000"))
    uvicorn.run("app:app", host="0.0.0.0", port=port, log_level="info")
