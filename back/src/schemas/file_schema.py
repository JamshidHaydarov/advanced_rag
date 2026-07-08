
from pydantic import BaseModel
from datetime import datetime

class FilesResponse(BaseModel):
    id: int
    title: str
    user_id: int
    uploaded_at: datetime
    
    class Config:
        from_attributes = True


