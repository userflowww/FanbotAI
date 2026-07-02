import asyncio
import logging
from collections import deque
from typing import Dict

from aiogram import Bot, Dispatcher, F
from aiogram.types import Message


from mistralai.client import MistralClient
from mistralai.exceptions import MistralAPIException

# === НАСТРОЙКИ ===
mistral_api_key = "ВАШ_API_КЛЮЧ_MISTRAL"
token = "ВАШ_ТОКЕН_TELEGRAM_BOT"
model = "mistral-large-latest"
request_timeout = 30
history_size = 20

# === ИНИЦИАЛИЗАЦИЯ ===
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
bot = Bot(token=token)
dp = Dispatcher()


client = MistralClient(api_key=mistral_api_key)   # CHANGED

# Хранилище истории
chat_history: Dict[int, deque] = {}

@dp.message(F.text)
async def handle_message(message: Message):
    chat_id = message.chat.id
    user_text = message.text.strip()

    # Инициализация истории
    if chat_id not in chat_history:
        chat_history[chat_id] = deque(maxlen=history_size)
        chat_history[chat_id].append({
            "role": "system",
            "content": "Ты полезный ассистент. Отвечай кратко, по делу и сохраняй контекст беседы."
        })

    # Добавляем сообщение пользователя
    chat_history[chat_id].append({"role": "user", "content": user_text})

    try:
        # ИЗМЕНЕНО: асинхронный вызов API
        resp = await client.chat.complete_async(  # CHANGED
            model=model,
            messages=list(chat_history[chat_id]),
            timeout=request_timeout
        )
        reply = resp.choices[0].message.content

    except MistralAPIException as err:  # CHANGED
        logging.error(f"[CHAT #{chat_id}] ERROR: {err}")
        chat_history.pop(chat_id, None)
        await message.answer("🆘 Нейросеть временно перегружена. Попробуйте повторить запрос позже.")
        return

    # Проверка на пустой ответ
    if not reply or not reply.strip():
        await message.answer("🤖 Ответ получился пустым. Возможно, запрос слишком сложный?")
        return

    # Добавляем ответ ассистента в историю
    chat_history[chat_id].append({"role": "assistant", "content": reply})
    await message.answer(reply)

async def main():
    await bot.delete_webhook(drop_pending_updates=True)

    try:
        logging.info("📢 vexsusAI_bot снова в строю!")
        await dp.start_polling(bot)
    finally:
        await bot.session.close()

if __name__ == "__main__":
    asyncio.run(main())