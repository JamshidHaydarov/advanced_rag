from fastapi import APIRouter, WebSocket, WebSocketDisconnect
import uuid
from src.utils.qdrant import get_vector_store
from .rag_output_service import main

rag_output_router = APIRouter()

@rag_output_router.websocket("/ws/answer")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    vector_store = get_vector_store()
    socket_id = str(uuid.uuid4())

    try:
        while True:
            audio_data = await websocket.receive_bytes()
            print(f"Получено аудио: {len(audio_data)} байт")
            
            if not audio_data:
                continue

            print("qabul qilindi voice")
            
            # 2. Получаем аудио (байты) из сервиса
            answer = await main(audio_data, vector_store=vector_store, socket_id=socket_id)

            if answer and isinstance(answer, bytes):
                await websocket.send_bytes(answer)
            else:
                await websocket.send_text("Не удалось сгенерировать аудио")
            
    except Exception as e:
        print(f"Ошибка WebSocket: {e}")
    except WebSocketDisconnect:
        print("Foydalanuvchi uzildi")