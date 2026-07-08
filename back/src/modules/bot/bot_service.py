from aiogram import Bot
from aiogram.types import KeyboardButton, Message, ReplyKeyboardMarkup, ReplyKeyboardRemove
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from pydantic import ValidationError
from src.modules.bot.bot_repo import update_password_in_db
from src.schemas.auth_user_schema import AuthUserUpdate
from src.utils.user_crud import get_user_by_username
from sqlalchemy.ext.asyncio import AsyncSession
from passlib.context import CryptContext
import os



pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")


class Registration(StatesGroup):
    waiting_for_username_and_password = State()
    waiting_for_new_password = State()

async def send_welcome(message: Message, state: FSMContext):
    ver = await verify(state=state)
    if ver:
        markup = ReplyKeyboardMarkup(
            keyboard=[
                [
                    KeyboardButton(text="Parolni o'zgartirish ♻️"),
                ],
                [
                    KeyboardButton(text="Accountdan chiqish ❌")
                ]
            ],

            resize_keyboard=True,
            one_time_keyboard=False,
        )
        await message.answer(f"Assalomu alaykum, {ver['username']}!\n\nFile yuklashingiz mumkin...", reply_markup=markup)
        return
    else:
        await message.answer("""Assalomu alaykum! Toshkent viloyati hokimiyati xodimlariga moʻljallangan rasmiy maʼlumotlar botiga xush kelibsiz."""
        """\n\nUshbu bot faqat tashkilotimiz xodimlari uchun moʻljallangan yopiq platforma hisoblanadi. Bot orqalik bajarilgan ishlar haqida malumot joylab borishingiz mumkin."""
        """\n\nIltimos shaxsingizni tasdiqlash uchun login va parolni quyidagi formatda kiriting: """
        """LOGIN PAROL""")
        await state.set_state(Registration.waiting_for_username_and_password)


# try except qoshish kerak, agar user topilmasa
async def get_current_user(message: Message, state: FSMContext, session: AsyncSession):
    username_password = message.text.split()     

    username = username_password[0]
    await state.update_data(username=username)

    plain_password = username_password[1]
    await state.update_data(password=plain_password)
    

    user = await get_user_by_username(session, username)
        

    if user is None or not pwd_context.verify(plain_password, user.password):
        await message.delete()
        await message.answer("Login yoki parol notog'ri, iltimos tekshirib qaytatdan urinib ko'ring...")
        await state.set_state(Registration.waiting_for_username_and_password)
        return
    
    await state.update_data(login=True)
    
    await message.delete()
    markup = ReplyKeyboardMarkup(
            keyboard=[
                [
                    KeyboardButton(text="Parolni o'zgartirish ♻️"),
                ],
                [
                    KeyboardButton(text="Accountdan chiqish ❌")
                ]
            ],

            resize_keyboard=True,
            one_time_keyboard=False,
        )
    await message.answer(f"Hush kelibsiz, {username}! File ni yuborishingiz mumkin...", reply_markup=markup)


async def log_out_service(message: Message, state: FSMContext):
    ver = verify(state=state)
    if ver:
        await state.update_data(login=False)
        await message.answer("Account dan chiqildi!" ,reply_markup=ReplyKeyboardRemove())
        return True
    

async def file_uploader(message:Message, bot: Bot, state: FSMContext):
        ver = await verify(state=state)
        if ver:
            # 1. Создаем папку, если она еще не существует
            os.makedirs("files", exist_ok=True)
            
            # 2. Получаем объект файла с серверов Telegram
            file_info = await bot.get_file(message.document.file_id)
            
            # 3. Формируем путь сохранения
            # Используем оригинальное имя файла
            file_path = os.path.join("files", message.document.file_name)
            
            # 4. Скачиваем файл
            # bot.download_file принимает путь к файлу на сервере Telegram
            await bot.download_file(file_info.file_path, destination=file_path)
            
            await message.answer(f"Fayl {message.document.file_name} muvaffaqiyatlik saqlandi!")
        else:
            await message.answer("Iltimos file yuklash uchun hisobdan o'ting")

async def change_password(message: Message, state: FSMContext, session: AsyncSession):
    ver = await verify(state=state)
    if ver:
        password = message.text
        try:
            # Пытаемся создать объект модели. Если данные плохие, будет вызвано исключение
            AuthUserUpdate(password=password)
            
            # Если код дошел сюда — значит пароль валидный!
            
            hashed_password = pwd_context.hash(password)    

            # Здесь вы можете сохранить пароль в БД
            await update_password_in_db(password=hashed_password, username=ver['username'], session=session)            
            await message.answer("Parol muvaffaqiyatli o'zgartirildi! ✅")

        except ValidationError as e:
            # Получаем первое сообщение об ошибке из Pydantic
            error_msg = e.errors()[0]['msg']
            await message.answer(f"Xatolik: {error_msg}. Qaytadan urinib ko'ring.")
            # Состояние не очищаем, чтобы пользователь ввел пароль снова
        return


async def verify(state: FSMContext):
    data = await state.get_data()
    print(data.get('login'))
    if data.get('login') == True:
        return data
    else:
        return False
    
async def waiting_new_password(message: Message, state: FSMContext):
    ver = await verify(state=state)
    if ver:
        await state.set_state(Registration.waiting_for_new_password) 
        await message.answer("Yangi parolni kiriting...", reply_markup=ReplyKeyboardRemove())