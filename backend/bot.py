import os, asyncio
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher
from aiogram.filters import CommandStart
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, MenuButtonWebApp, WebAppInfo

load_dotenv()
TOKEN=os.getenv("BOT_TOKEN","")
URL=os.getenv("WEBAPP_URL","")
if not TOKEN: raise RuntimeError("Set BOT_TOKEN in backend/.env")
if not URL.startswith("https://"): raise RuntimeError("WEBAPP_URL must be HTTPS")
bot=Bot(TOKEN); dp=Dispatcher()

@dp.message(CommandStart())
async def start(m:Message):
    kb=InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="🎮 Открыть GiftStars",web_app=WebAppInfo(url=URL))
    ]])
    await m.answer("⭐ <b>GiftStars</b>\nОткрой мини-приложение ниже. Баланс — виртуальные игровые очки.",
                   reply_markup=kb,parse_mode="HTML")

async def main():
    await bot.set_chat_menu_button(menu_button=MenuButtonWebApp(text="🎮 Играть",web_app=WebAppInfo(url=URL)))
    await dp.start_polling(bot)

if __name__=="__main__": asyncio.run(main())
