import asyncio
import os
from typing import Dict, List
import cohere
import httpx
from langchain_cohere import CohereRerank
from langchain_core.documents import Document
import dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
import traceback
import time
from langchain_classic.retrievers import ContextualCompressionRetriever
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, SystemMessage

dotenv.load_dotenv()


COLLECTION_NAME= os.getenv("COLLECTION_NAME")

cohere_client = cohere.ClientV2(os.getenv("COHERE_API_KEY"))

model = ChatGoogleGenerativeAI(
    model="gemini-3.1-flash-lite", 
    google_api_key=os.getenv("GEMINI_API_KEY"),
    temperature=0.7
)


stt_tts_token = os.getenv("STT_TTS_TOKEN")

stt_time = 0
tts_time = 0
search_time = 0
llm_time = 0


MAX_HISTORY_MESSAGES = 10

tts_client = httpx.AsyncClient(timeout=60.0)

chat_histories: Dict[str, List[BaseMessage]] = {}


def get_history(session_id: str) -> List[BaseMessage]:
    return chat_histories.setdefault(session_id, [])



def add_to_history(session_id: str, question: str, answer: str) -> None:
    history = get_history(session_id)
    history.append(HumanMessage(content=question))
    history.append(AIMessage(content=answer))
 
    if len(history) > MAX_HISTORY_MESSAGES:
        chat_histories[session_id] = history[-MAX_HISTORY_MESSAGES:]
 
 
def clear_history(session_id: str) -> None:
    """Вызывай это, когда начинается новый разговор (например, новый звонок)."""
    chat_histories.pop(session_id, None)
 



async def transcribe_audio(audio_data: bytes) -> str:
    global stt_time
    start = time.time()
    url = "https://uzbekvoice.ai/api/v1/stt"
    headers = {'Authorization': f"Bearer {stt_tts_token}"}
    
    try:
        # Используем subprocess для надежной конвертации в WAV
        process = await asyncio.create_subprocess_exec(
            'ffmpeg', '-y', '-i', 'pipe:0', '-ar', '16000', '-ac', '1', '-f', 'wav', 'pipe:1',
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        wav_data, stderr = await process.communicate(input=audio_data)
        
        if process.returncode != 0:
            print(f"DEBUG: FFmpeg error: {stderr.decode()}")
            return "Ошибка конвертации"

        files = {'file': ('audio.wav', wav_data, 'audio/wav')}
        data = {'language': 'uz', 'model': 'general', 'blocking': 'true'}
        
        async with httpx.AsyncClient() as client:
            response = await client.post(url, headers=headers, data=data, files=files, timeout=60.0)
            
            # --- ВАЖНО: Добавим логирование ответа API ---
            print(f"DEBUG: Статус API: {response.status_code}")
            print(f"DEBUG: Тело ответа API: {response.text}")
            
            if response.status_code == 200:
                json_data = response.json()
                stt_time = time.time() - start
                return json_data.get('text', "") or json_data.get('result', {}).get('text', "")
            else:
                return "Ошибка API"
    except Exception as e:
        return f"Критическая ошибка: {str(e)}"
    


async def send_tts_request(text: str):
    global tts_time
    start = time.time()
    url = "https://uzbekvoice.ai/api/v1/tts"
    headers = {
        "Authorization": f"Bearer {stt_tts_token}",
        "Content-Type": "application/json"
    }
    
    # Блокирующий запрос: API ждет завершения генерации сам
    payload = {
        "text": text,
        "model": "lola",
        "blocking": "true" 
    }

    async with httpx.AsyncClient(timeout=60.0) as client: # Увеличили таймаут до 60с
        try:
            resp = await tts_client.post(url, headers=headers, json=payload)
            
            if resp.status_code == 200:
                data = resp.json()
                # Если в ответе сразу URL
                if "result" in data and "url" in data["result"]:
                    audio_url = data["result"]["url"]
                    audio_resp = await tts_client.get(audio_url)
                    tts_time = time.time() - start
                    return audio_resp.content
                else:
                    print(f"DEBUG: Ответ 200, но нет URL: {data}")
                    
                    return None
            else:
                print(f"DEBUG: Ошибка TTS API {resp.status_code}: {resp.text}")
                
                return None
                
        except Exception as e:
            print(f"DEBUG: Критическая ошибка в TTS: {e}")
            return None


# def get_department_id(query: str, departments: list[str]) -> str:
    
#     # Промпт, который заставляет модель отвечать только кодом
#     prompt = ChatPromptTemplate.from_messages([
#         ("system", f"""Sen savollar tasniflagichisiz.
         
#          So'rov qaysi bo'limga tegishli ekanligini aniqlang. Javob faqat mumkin bo'lgan javoblardan biri bo'lishi kerak ortiqcha malumotsiz. Mumkin javoblar: {departments}"""),
        
#         ("user", "{question}")
#     ])
    
#     # Создаем простую цепочку
#     chain = prompt | model | StrOutputParser()
    
#     # Получаем результат
#     result = chain.invoke({"question": query})
#     return result.strip()





async def retrieve_context(query: str, vector_store, k: int = 3) -> list[Document]:
    global search_time
    start = time.time()
    
    base_retriever = vector_store.as_retriever(
        search_kwargs={"k": 10}
    )


    compressor = CohereRerank(client=cohere_client, model="rerank-v3.5", top_n=k)

    
    compression_retriever = ContextualCompressionRetriever(
        base_compressor=compressor, base_retriever=base_retriever
    )

    
    result = await compression_retriever.ainvoke(query)
    search_time = time.time() - start

    return result


async def answer_question(query: str, vector_store, session_id: str) -> str:
    global llm_time
    docs = await retrieve_context(query, k=3, vector_store=vector_store)
    start = time.time()
    context = "\n\n".join(f"Source: {doc.metadata.get('source', 'unknown')}\n{doc.page_content}" for doc in docs)
    print(f"\n\nDEBUG: Retrieved context:\n{context}\n")
 
    system_instructions = """Sen faqat berilgan kontekst asosida javob berasan. Maksimal darajada tez va aniq javob ber. Ortiqcha malumotlarsiz berilgan savolga faqat javob ber.
            Javobda "Kontekstga ko'ra" deb yozma. Mahsus belgilarsiz, toza matn ko'rinishida javob ber.
            Agar kontekstda javob bo'lmasa, shunday deb yoz: "Yuklangan fayl asosida bunday malumotni bilmayman".
            Suhbat tarixini hisobga ol - agar foydalanuvchi oldingi savolga ishora qilsa (masalan "u", "bu haqida", "yana"), shu tarixdan foydalanib javob ber."""
            
    current_message = f"""Kontekst:
        
        {context}
            
        Savol:
        
        {query}"""
 
    history = get_history(session_id)
    messages = [SystemMessage(content=system_instructions)] + history + [HumanMessage(content=current_message)]
 
    # Используем ainvoke и извлекаем .content
    response = await model.ainvoke(messages)
    llm_time = time.time() - start

    print(f"DEBUG: LLM response content: {response.content}")
    answer_text = response.content[0].get("text")
 
    add_to_history(session_id, question=query, answer=answer_text)
 
    return answer_text

async def main(audio_data: bytes, vector_store, socket_id: str):
    try:
        query = await transcribe_audio(audio_data=audio_data)
        
        print(f"DEBUG: Распознанный текст: {query}")
        if "Ошибка" in query or not query:
            return None 

        answer_text = await answer_question(query=query, vector_store=vector_store, session_id=socket_id)
        print(f"DEBUG: Текст ответа LLM: {answer_text}")
        
        # Вызываем TTS
        result = await send_tts_request(answer_text)
        print(f"DEBUG: Результат TTS (тип): {type(result)}")
        print(f"\n\n\n\n\n\n------------------------------------------Time Results------------------------------------------")
        print(f"STT Time: {stt_time}")
        print(f"Search Time: {search_time}")
        print(f"LLM Time: {llm_time}")
        print(f"TTS Time: {tts_time}")

        return result
        
    except Exception as e:
        print(f"DEBUG: Критическая ошибка в main: {e}")
        traceback.print_exc()
        return None