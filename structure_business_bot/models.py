from __future__ import annotations

import enum
from datetime import datetime

from sqlalchemy import BigInteger, Boolean, DateTime, Enum, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class UserRole(str, enum.Enum):
    admin = "admin"
    manager = "manager"
    cleaner = "cleaner"


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    tg_id: Mapped[int] = mapped_column(BigInteger, unique=True, index=True)
    username: Mapped[str | None] = mapped_column(String(64), nullable=True)
    full_name: Mapped[str | None] = mapped_column(String(256), nullable=True)
    role: Mapped[UserRole | None] = mapped_column(Enum(UserRole, native_enum=False), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)

    created_orders: Mapped[list["Order"]] = relationship(back_populates="created_by", foreign_keys="Order.created_by_user_id")
    assigned_orders: Mapped[list["Order"]] = relationship(back_populates="assigned_cleaner", foreign_keys="Order.assigned_cleaner_user_id")


class AuthCode(Base):
    __tablename__ = "auth_codes"
    __table_args__ = (UniqueConstraint("code"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(64), nullable=False)
    role: Mapped[UserRole] = mapped_column(Enum(UserRole, native_enum=False), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    bound_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    bound_user: Mapped[User | None] = relationship()

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)


class OrderStatus(str, enum.Enum):
    open = "open"
    assigned = "assigned"
    in_progress = "in_progress"
    done = "done"
    canceled = "canceled"


class Order(Base):
    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    status: Mapped[OrderStatus] = mapped_column(Enum(OrderStatus, native_enum=False), default=OrderStatus.open, index=True)

    city_key: Mapped[str] = mapped_column(String(64), index=True)
    city_title: Mapped[str] = mapped_column(String(128))
    forum_chat_id: Mapped[int] = mapped_column(BigInteger)
    forum_thread_id: Mapped[int] = mapped_column(Integer)
    forum_message_id: Mapped[int | None] = mapped_column(Integer, nullable=True)

    address: Mapped[str] = mapped_column(String(512))
    client_name: Mapped[str] = mapped_column(String(256))
    client_phone: Mapped[str] = mapped_column(String(64))
    scheduled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    cleaning_type: Mapped[str] = mapped_column(String(256))
    has_equipment: Mapped[bool] = mapped_column(Boolean, default=False)
    has_supplies: Mapped[bool] = mapped_column(Boolean, default=False)
    price_rub: Mapped[int | None] = mapped_column(Integer, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_by_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_by: Mapped[User] = relationship(back_populates="created_orders", foreign_keys=[created_by_user_id])

    assigned_cleaner_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    assigned_cleaner: Mapped[User | None] = relationship(back_populates="assigned_orders", foreign_keys=[assigned_cleaner_user_id])

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)


class PhotoKind(str, enum.Enum):
    before = "before"
    after = "after"


class OrderPhoto(Base):
    __tablename__ = "order_photos"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"), index=True)
    kind: Mapped[PhotoKind] = mapped_column(Enum(PhotoKind, native_enum=False), index=True)

    tg_file_id: Mapped[str] = mapped_column(String(256))
    local_path: Mapped[str] = mapped_column(String(1024))

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
