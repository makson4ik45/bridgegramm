from sqlalchemy import Column, Integer, String, Table, ForeignKey
from sqlalchemy.orm import relationship
from .database import Base

# Таблица связи User ↔️ Chat (many-to-many)
chat_users = Table(
    "chat_users",
    Base.metadata,
    Column("chat_id", Integer, ForeignKey("chats.id")),
    Column("user_id", Integer, ForeignKey("users.id"))
)

class User(Base):
    __tablename__ = "users"  # <-- ДВА подчеркивания

    id = Column(Integer, primary_key=True)
    phone = Column(String, unique=True, index=True)
    is_verified = Column(Integer, default=0)
    code = Column(String)

    chats = relationship(
        "Chat",
        secondary=chat_users,
        back_populates="participants"
    )


class Chat(Base):
    __tablename__ = "chats"  # <-- ДВА подчеркивания

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)

    participants = relationship(
        "User",
        secondary=chat_users,
        back_populates="chats"
    )
    messages = relationship(
        "Message",
        back_populates="chat",
        cascade="all, delete"
    )

class Message(Base):
    __tablename__ = "messages"

    id = Column(Integer, primary_key=True, index=True)
    chat_id = Column(Integer, ForeignKey("chats.id"))
    user_id = Column(Integer, ForeignKey("users.id"))
    text = Column(String, nullable=False)

    user = relationship("User")  # кто отправил сообщение
    chat = relationship("Chat", back_populates="messages")