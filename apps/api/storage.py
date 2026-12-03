"""Relational storage and portable local development configuration."""
import os
from pathlib import Path

from sqlalchemy import ForeignKey, Integer, String, Text, create_engine
from sqlalchemy.engine import URL as DatabaseURL
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker

ROOT = Path(os.environ.get("VEYORA_DATA") or Path(__file__).resolve().parents[2] / ".local" / "data")
ROOT.mkdir(parents=True, exist_ok=True)
URL = os.environ.get("DATABASE_URL", f"sqlite:///{(ROOT / 'veyora.sqlite').as_posix()}")
if os.environ.get("MYSQL_HOST") and not os.environ.get("DATABASE_URL"):
    URL = DatabaseURL.create("mysql+pymysql", username="veyora", password=os.environ["MYSQL_PASSWORD"],
                             host=os.environ["MYSQL_HOST"], database="veyora", query={"charset": "utf8mb4"})
engine = create_engine(URL, pool_pre_ping=True)
Session = sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"
    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    email: Mapped[str] = mapped_column(String(254), unique=True)
    password: Mapped[str] = mapped_column(String(255))
    motion: Mapped[str] = mapped_column(String(12), default="system")


class Workspace(Base):
    __tablename__ = "workspaces"
    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    name: Mapped[str] = mapped_column(String(100))


class Member(Base):
    __tablename__ = "workspace_members"
    workspace: Mapped[str] = mapped_column(ForeignKey("workspaces.id"), primary_key=True)
    user: Mapped[str] = mapped_column(ForeignKey("users.id"), primary_key=True, index=True)
    role: Mapped[str] = mapped_column(String(20))


class Login(Base):
    __tablename__ = "refresh_sessions"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    user: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    csrf: Mapped[str] = mapped_column(String(64))
    expires: Mapped[int] = mapped_column(Integer)


class Dataset(Base):
    __tablename__ = "datasets"
    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    workspace: Mapped[str] = mapped_column(ForeignKey("workspaces.id"), index=True)
    name: Mapped[str] = mapped_column(String(150))
    filetype: Mapped[str] = mapped_column(String(4))
    metadata_json: Mapped[str] = mapped_column(Text)


class Run(Base):
    __tablename__ = "forecasting_runs"
    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    workspace: Mapped[str] = mapped_column(ForeignKey("workspaces.id"), index=True)
    dataset: Mapped[str] = mapped_column(String(32))
    state: Mapped[str] = mapped_column(String(20))
    result: Mapped[str] = mapped_column(Text)

class IngestionJob(Base):
    __tablename__ = "ingestion_jobs"
    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    workspace: Mapped[str] = mapped_column(ForeignKey("workspaces.id"), index=True)
    state: Mapped[str] = mapped_column(String(20))
    payload: Mapped[str] = mapped_column(Text)
