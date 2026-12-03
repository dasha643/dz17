from fastapi import FastAPI, HTTPException, Depends, status
from pydantic import BaseModel, EmailStr, Field, ConfigDict
from sqlalchemy import create_engine, Column, Integer, String
from sqlalchemy.orm import declarative_base, sessionmaker, Session
from typing import List, Optional


SQLALCHEMY_DATABASE_URL = "sqlite:///./sql_app.db"

engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class UserDB(Base):
    """модель користувача для бази даних SQLAlchemy"""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True)
    email = Column(String, unique=True, index=True)
    password = Column(String)


Base.metadata.create_all(bind=engine)


class UserCreate(BaseModel):
    """для створення нового користувача"""
    name: str = Field(..., min_length=2, max_length=50, description="ім'я користувача")
    email: EmailStr = Field(..., description="електронна пошта користувача")
    password: str = Field(..., min_length=6, description="пароль")


class UserUpdate(BaseModel):
    """для оновлення даних користувача"""
    name: Optional[str] = Field(None, min_length=2, max_length=50, description="нове ім'я")
    email: Optional[EmailStr] = Field(None, description="новий email")
    password: Optional[str] = Field(None, min_length=6, description="новий пароль")


class UserResponse(BaseModel):
    """відповіді сервера"""
    id: int = Field(..., description="унікальний ID користувача")
    name: str = Field(..., description="ім'я користувача")
    email: EmailStr = Field(..., description="email користувача")

    model_config = ConfigDict(from_attributes=True)


app = FastAPI(
    title="User Management API",
    description="REST API для управління користувачами на FastAPI з використанням SQLite.",
    version="1.0.0"
)


def get_db():
    """для отримання сесії бази даних"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@app.post("/users", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def create_user(user: UserCreate, db: Session = Depends(get_db)) -> UserDB:
    """створити нового користувача"""
    existing_user = db.query(UserDB).filter(UserDB.email == user.email).first()
    if existing_user:
        raise HTTPException(status_code=400, detail="цей email використовується")

    new_user = UserDB(name=user.name, email=user.email, password=user.password)

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return new_user


@app.get("/users", response_model=List[UserResponse])
def get_users(db: Session = Depends(get_db)) -> List[UserDB]:
    """отримати список усіх користувачів"""
    return db.query(UserDB).all()


@app.get("/users/{id}", response_model=UserResponse)
def get_user(id: int, db: Session = Depends(get_db)) -> UserDB:
    """отримати користувача за його ID"""
    user = db.query(UserDB).filter(UserDB.id == id).first()
    if not user:
        raise HTTPException(status_code=404, detail="користувача не знайдено")
    return user


@app.put("/users/{id}", response_model=UserResponse)
def update_user(id: int, user_update: UserUpdate, db: Session = Depends(get_db)) -> UserDB:
    """оновити дані користувача"""
    db_user = db.query(UserDB).filter(UserDB.id == id).first()
    if not db_user:
        raise HTTPException(status_code=404, detail="користувача не знайдено")

    update_data = user_update.model_dump(exclude_unset=True)
    if not update_data:
        raise HTTPException(status_code=400, detail="немає даних для оновлення")

    if user_update.email and user_update.email != db_user.email:
        existing_email = db.query(UserDB).filter(UserDB.email == user_update.email).first()
        if existing_email:
            raise HTTPException(status_code=400, detail="цей email використовується")

    if user_update.name is not None:
        db_user.name = user_update.name
    if user_update.email is not None:
        db_user.email = user_update.email
    if user_update.password is not None:
        db_user.password = user_update.password

    db.commit()
    db.refresh(db_user)
    return db_user


@app.delete("/users/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user(id: int, db: Session = Depends(get_db)) -> None:
    """видалити користувача за ID"""
    db_user = db.query(UserDB).filter(UserDB.id == id).first()
    if not db_user:
        raise HTTPException(status_code=404, detail="користувача не знайдено")

    db.delete(db_user)
    db.commit()
    return None