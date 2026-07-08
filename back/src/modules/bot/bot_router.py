from aiogram import Bot, Dispatcher, F
from aiogram.types import BotCommand, KeyboardButtonRequestChat, Message, ReplyKeyboardMarkup, KeyboardButton
import dotenv
import os
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from src.middlewares.db_middleware import DbSessionMiddleware

from .bot_service import Registration, change_password, file_uploader, get_current_user, log_out_service, send_welcome, waiting_new_password
from src.db.database import AsyncSessionLocal
from sqlalchemy.ext.asyncio import AsyncSession

dotenv.load_dotenv()


bot = Bot(token=os.getenv('BOT_TOKEN'))
dp = Dispatcher()


@dp.message(F.text == "Parolni o'zgartirish ♻️")
async def  change_password_handler(message: Message, state: FSMContext): 
    await waiting_new_password(message=message, state=state)


@dp.message(F.text == "Accountdan chiqish ❌")
async def log_out(message: Message, state: FSMContext):
    if await log_out_service(message, state) != False:
        await start_func(message, state)


@dp.message(Command('start'))
async def start_func(message: Message, state: FSMContext):
    await send_welcome(message, state)



@dp.message(F.document)
async def handle_document(message: Message, state: FSMContext, bot: Bot):
    await file_uploader(message=message, bot=bot, state=state)



@dp.message(Registration.waiting_for_username_and_password)
async def registration(message: Message, state: FSMContext, session: AsyncSession):
    await get_current_user(message, state, session)



@dp.message(Registration.waiting_for_new_password)
async def handle_new_password(message: Message, state: FSMContext, session: AsyncSession):
    await change_password(message=message, state=state, session=session)

async def start_bot():
    # Настройка команд и middleware должна быть ДО запуска
    await bot.set_my_commands([BotCommand(command="start", description="Запуск")])
    
    # Middleware лучше подключать ДО запуска
    dp.update.middleware(DbSessionMiddleware(session_pool=AsyncSessionLocal))
    
    print("Бот запущен")
    try:
        # Важно: передаем bot в start_polling
        await dp.start_polling(bot)
    finally:
        # Закрываем сессию бота при остановке
        await bot.session.close()
        print("Бот остановлен")