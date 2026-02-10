from fastapi import FastAPI, Request, HTTPException, Depends, Body
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from .database import Base, engine, SessionLocal
from .auth import router as auth_router
from .models import User, Chat, Message

# Создаём таблицы
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Bridgegram")
templates = Jinja2Templates(directory="app/templates")


# ---------- DB session ----------
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ---------- Главная ----------
@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


# ---------- Авторизация ----------
app.include_router(auth_router)


# ---------- Страница чатов ----------
@app.get("/chats/{phone}", response_class=HTMLResponse)
def chat_list(request: Request, phone: str, db: Session = Depends(get_db)):
    phone = phone.strip()
    if not phone.startswith("+"):
        phone = "+" + phone

    user = db.query(User).filter(User.phone == phone).first()
    chats = user.chats if user else []

    return templates.TemplateResponse(
        "chat_list.html",
        {
            "request": request,
            "phone": phone,
            "chats": chats
        }
    )


# ---------- Создание чата ----------
@app.post("/create-chat")
def create_chat(data: dict, db: Session = Depends(get_db)):
    phone1 = data.get("phone1", "").strip().replace(" ", "")
    phone2 = data.get("phone2", "").strip().replace(" ", "")

    if not phone1 or not phone2:
        raise HTTPException(status_code=400, detail="Нужны оба номера")

    if not phone1.startswith("+"):
        phone1 = "+" + phone1
    if not phone2.startswith("+"):
        phone2 = "+" + phone2

    # ⚠️ ВАЖНО: ищем ТАК ЖЕ, как search-user
    user1 = db.query(User).filter(User.phone == phone1).first()
    user2 = db.query(User).filter(User.phone.like(f"{phone2}%")).first()

    if not user1 or not user2:
        raise HTTPException(status_code=404, detail="Один из пользователей не найден")

    # Проверяем существующий чат
    for chat in user1.chats:
        if user2 in chat.participants:
            return {"message": "Чат уже существует"}

    chat = Chat(name=f"Чат {user1.phone} и {user2.phone}")
    chat.participants.extend([user1, user2])

    db.add(chat)
    db.commit()
    db.refresh(chat)

    return {"message": "Чат создан"}

# ---------- Поиск пользователя ----------
@app.get("/search-user")
def search_user(phone: str, db: Session = Depends(get_db)):
    phone = phone.strip().replace(" ", "")
    if not phone.startswith("+"):
        phone = "+" + phone

    user = db.query(User).filter(User.phone == phone).first()
    if user:
        return {"phone": user.phone}

    return {"detail": "Пользователь не найден"}

@app.get("/chat/{chat_id}", response_class=HTMLResponse)
def open_chat(request: Request, chat_id: int, phone: str, db: Session = Depends(get_db)):
    chat = db.query(Chat).filter(Chat.id == chat_id).first()
    if not chat:
        raise HTTPException(status_code=404, detail="Чат не найден")

    current_user = db.query(User).filter(User.phone == phone).first()
    if not current_user or current_user not in chat.participants:
        raise HTTPException(status_code=403, detail="Пользователь не участвует в этом чате")

    return templates.TemplateResponse(
        "chat.html",
        {
            "request": request,
            "chat": chat,
            "user": current_user
        }
    )

@app.post("/chat/{chat_id}/send-message")
def send_message(chat_id: int, data: dict = Body(...), db: Session = Depends(get_db)):
    text = data.get("text", "").strip()
    phone = data.get("phone", "").strip()

    if not text or not phone:
        raise HTTPException(status_code=400, detail="Неверные данные")

    user = db.query(User).filter(User.phone == phone).first()
    chat = db.query(Chat).filter(Chat.id == chat_id).first()

    if not user or not chat or user not in chat.participants:
        raise HTTPException(status_code=404, detail="Пользователь или чат не найден")

    message = Message(chat_id=chat.id, user_id=user.id, text=text)
    db.add(message)
    db.commit()
    db.refresh(message)

    return {"user": user.phone, "text": text}



