from sqlalchemy import create_engine
from sqlalchemy.engine import URL
from sqlalchemy.orm import (
    DeclarativeBase,
    sessionmaker,
)

from app.core.config import settings


# =====================================================
# 1. 构建数据库连接地址
# =====================================================

DATABASE_URL = URL.create(
    drivername="mysql+pymysql",
    username=settings.DB_USER,
    password=settings.DB_PASSWORD,
    host=settings.DB_HOST,
    port=settings.DB_PORT,
    database=settings.DB_NAME,
    query={"charset": "utf8mb4"},
)


# =====================================================
# 2. 创建数据库引擎
# =====================================================

engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
    pool_recycle=3600,
    pool_size=10,
    max_overflow=20,
    echo=False,
)


# =====================================================
# 3. 创建数据库会话
# =====================================================

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    expire_on_commit=False,
)


# =====================================================
# 4. ORM模型基类
# =====================================================

class Base(DeclarativeBase):
    pass


# =====================================================
# 5. FastAPI数据库依赖
# =====================================================

def get_db():

    db = SessionLocal()

    try:
        yield db

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()