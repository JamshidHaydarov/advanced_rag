import io
import os
import subprocess
import tempfile

from fastapi import UploadFile
from llama_cloud_services import LlamaParse
import pandas as pd
from openpyxl import load_workbook
import dotenv

dotenv.load_dotenv()


BUCKET_NAME = os.getenv("BUCKET_NAME")



async def convert_to_markdown(file: UploadFile):
    # 1. Читаем файл один раз
    await file.seek(0)
    content = await file.read()
    
    with tempfile.TemporaryDirectory() as temp_dir:
        temp_file_path = os.path.join(temp_dir, file.filename)
        
        # 2. Записываем файл на диск (всегда, для любого типа)
        with open(temp_file_path, 'wb') as f:
            f.write(content)
            
        
        # 3. Обработка всех остальных файлов (DOCX, PPTX, PDF) через LibreOffice
      
        # Конвертируем в PDF
        subprocess.run([
            "soffice", "--headless", "--convert-to", "pdf", 
            "--outdir", temp_dir, temp_file_path
        ], check=True)

        pdf_path = os.path.join(temp_dir, os.path.splitext(file.filename)[0] + ".pdf")

        # Парсинг через LlamaParse
        parser = LlamaParse(
            api_key="llx-dO9wuRHmdquXdqc6XoeyKbwSMg4xj3I1gbpUk7G6SEGFwiIo",
            result_type="markdown",
            verbose=True
        )
        
        documents = parser.load_data(pdf_path)
        
        if not documents:
            return "Ошибка: Не удалось извлечь текст из файла."
            
        return "\n\n".join([doc.text for doc in documents])


def excel_to_chunks(minio_client, object_name, rows_per_chunk=10):
    response = minio_client.get_object(BUCKET_NAME, object_name)
    file_data = response.read()  # Читаем байты
    
    # 2. Оборачиваем байты в файлоподобный объект
    file_stream = io.BytesIO(file_data)

    wb = load_workbook(file_stream, data_only=True)
    chunks = []

    for sheet_name in wb.sheetnames:
        ws = wb[sheet_name]

        # 1) Merged cell qiymatlarini barcha kataklarga yoyish
        for mr in list(ws.merged_cells.ranges):
            top_left = ws.cell(mr.min_row, mr.min_col).value
            ws.unmerge_cells(str(mr))
            for r in range(mr.min_row, mr.max_row + 1):
                for c in range(mr.min_col, mr.max_col + 1):
                    ws.cell(r, c).value = top_left

        # 2) DataFrame'ga o'tkazish (1-qator = header)
        data = list(ws.values)
        if not data:
            continue
        header = [str(h) if h is not None else f"col_{i}"
                  for i, h in enumerate(data[0])]
        df = pd.DataFrame(data[1:], columns=header)

        # 3) Sheet darajasidagi kontekst (har chunkda takrorlanadi)
        sheet_ctx = (
            f"[Fayl: {object_name} | Sheet: {sheet_name}]\n"
            f"[Ustunlar: {', '.join(header)}]"
        )

        # 4) Qatorlarni guruhlab serialize qilish
        for i in range(0, len(df), rows_per_chunk):
            block = df.iloc[i:i + rows_per_chunk]
            lines = []
            for _, row in block.iterrows():
                line = " | ".join(
                    f"{col}: {val}"
                    for col, val in row.items()
                    if pd.notna(val)
                )
                if line:
                    lines.append(line)

            if lines:
                chunks.append(sheet_ctx + "\n" + "\n".join(lines))

    return chunks