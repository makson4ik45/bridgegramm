import random
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from .database import SessionLocal
from .models import User

from pydantic import BaseModel

class PhoneSchema(BaseModel):
    phone: str

class VerifySchema(BaseModel):
    phone: str
    code: str

router = APIRouter()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def generate_code():
    return str(random.randint(100000, 999999))

@router.post("/send-code")
def send_code(data: PhoneSchema, db: Session = Depends(get_db)):
    phone = data.phone
    if not phone.startswith("+7"):
        raise HTTPException(status_code=400, detail="Только номера РФ")

    code = generate_code()
    print(f"Код для {phone}: {code}")

    user = db.query(User).filter(User.phone == phone).first()
    if not user:
        user = User(phone=phone, code=code)
        db.add(user)
    else:
        user.code = code

    db.commit()
    return {"message": "Код отправлен"}

@router.post("/verify-code")
def verify_code(data: VerifySchema, db: Session = Depends(get_db)):
    phone = data.phone
    code = data.code
    user = db.query(User).filter(User.phone == phone, User.code == code).first()
    if not user:
        raise HTTPException(status_code=400, detail="Неверный код")

    user.is_verified = 1
    user.code = None
    db.commit()

    return {"message": "Успешный вход"}
