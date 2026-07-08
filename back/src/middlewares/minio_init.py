from minio import Minio
from fastapi import Depends
import dotenv
import os

dotenv.load_dotenv()


MINIO_ENDPOINT = os.getenv("MINIO_ENDPOINT")
ACCESS_KEY = os.getenv("ACCESS_KEY")
SECRET_KEY = os.getenv("MINIO_SECRET_KEY")

def get_minio_client():
    client = Minio(
        MINIO_ENDPOINT,
        access_key=ACCESS_KEY,
        secret_key=SECRET_KEY,
        secure=False  # Поставьте True, если используете HTTPS
    )
    return client