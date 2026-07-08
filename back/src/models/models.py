from datetime import datetime
from enum import Enum
from sqlalchemy import Column, Integer, String, ForeignKey, DateTime, func, Enum as SQLAlchemyEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from src.db.database import Base

class UserRole(str, Enum):
    SUPERUSER = "SUPERUSER"
    ADMIN = "ADMIN"
    USER = "USER"

class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), 
        server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), 
        server_default=func.now(), 
        onupdate=func.now()
    )

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String, nullable=False, unique=True)
    role = Column(SQLAlchemyEnum(UserRole, native_enum=False), nullable=False, default=UserRole.USER)
    password = Column(String, nullable=False)
    
    department_id: Mapped[int] = mapped_column(
        ForeignKey("departments.id", ondelete="SET NULL"), 
        nullable=True
    )
    
    # Связи
    department: Mapped["Department"] = relationship("Department", back_populates="users")
    files: Mapped[list["File"]] = relationship("File", back_populates="user")

class Department(Base, TimestampMixin):
    __tablename__ = "departments"

    id = Column(Integer, primary_key=True)
    title = Column(String, nullable=False, unique=True)
    
    users: Mapped[list["User"]] = relationship("User", back_populates="department")
    files: Mapped[list["File"]] = relationship("File", back_populates="department")

class File(Base):
    __tablename__ = "files"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String, nullable=False)
    
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    
    department_id: Mapped[int] = mapped_column(
        ForeignKey("departments.id", ondelete="SET NULL"), 
        nullable=True
    )
    
    # ИСПРАВЛЕННАЯ СВЯЗЬ:
    # Теперь back_populates указывает на 'files', так как в модели Department 
    # поле называется именно так.
    department: Mapped["Department"] = relationship("Department", back_populates="files")
    
    uploaded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), 
        server_default=func.now()
    )
    
    user: Mapped["User"] = relationship("User", back_populates="files")