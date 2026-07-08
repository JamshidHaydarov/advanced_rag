from fastapi import  Depends, FastAPI
from src.utils.qdrant import get_vector_store
from api.api_router import api_router
from contextlib import asynccontextmanager
from src.db.database import engine 
from src.models.models import Base
from src.utils.auth import get_current_user 
from fastapi.middleware.cors import CORSMiddleware



@asynccontextmanager
async def lifespan(app: FastAPI):
    # --- КОД ПРИ ЗАПУСКЕ ---
    
    # 1. Создаем таблицы в БД
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("Tables created successfully")

    print("Прогреваю embedding модель и подключение к Qdrant...")
    vector_store = get_vector_store()

    try:
        vector_store.similarity_search("прогрев модели", k=1)
    except Exception as e:
        print(f"Прогрев не удался (не критично): {e}")

    print("Модель загружена, приложение готово принимать запросы")


    # async with AsyncSessionLocal() as session:
    #     # Проверяем, есть ли уже админ в базе
    #     result = await session.execute(select(User).where(User.username == "admin"))
    #     admin = result.scalar_one_or_none()
        
    #     if not admin:
    #         new_admin = User(
    #             username="admin",
    #             hashed_password=get_password_hash("secure_password"),
    #             is_admin=True
    #         )
    #         session.add(new_admin)
    #         await session.commit()
    #         print("Admin user created successfully")
    # 2. Запускаем бота в фоновой задаче
    # bot_task = asyncio.create_task(start_bot())
    # print("Bot task started")
    
    yield  # Здесь приложение работает
    
    # --- КОД ПРИ ОСТАНОВКЕ ---
    
    # 3. Останавливаем бота при выключении сервера
    # bot_task.cancel()
    # try:
    #     await bot_task
    # except asyncio.CancelledError:
    #     print("Bot task cancelled successfully")



app = FastAPI(lifespan=lifespan)
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Разрешить все источники (для разработки)
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root(current_user: dict = Depends(get_current_user)):
    return {"message": "Hello World"}



