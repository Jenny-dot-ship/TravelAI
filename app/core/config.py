from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):

    # =================================================
    # 1. 项目配置
    # =================================================

    APP_NAME: str = "TravelAI"
    APP_VERSION: str = "1.0.0"

    # =================================================
    # 2. 智谱AI配置
    # =================================================

    ZHIPU_API_KEY: str
    ZHIPU_BASE_URL: str
    ZHIPU_MODEL: str

    # =================================================
    # 3. MySQL配置
    # =================================================

    DB_HOST: str = "127.0.0.1"
    DB_PORT: int = 3306
    DB_USER: str
    DB_PASSWORD: str
    DB_NAME: str = "travelai"

    # =================================================
    # 4. JWT配置
    # =================================================

    JWT_SECRET_KEY: str = Field(min_length=32)

    JWT_ALGORITHM: str = Field(
        default="HS256",
        pattern="^HS256$",
    )

    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(
        default=120,
        gt=0,
    )

    # =================================================
    # 5. 高德地图配置
    # =================================================

    AMAP_API_KEY: str = Field(
        min_length=1,
    )

    AMAP_BASE_URL: str = "https://restapi.amap.com"

    AMAP_TIMEOUT: float = Field(
        default=15,
        gt=0,
    )

    # =================================================
    # Day 7 Embedding配置
    # =================================================

    EMBEDDING_MODEL: str = "./app/models/bge-m3"

    EMBEDDING_DEVICE: str = "cpu"

    EMBEDDING_DIMENSION: int = Field(
        default=1024,
        gt=0,
    )

    EMBEDDING_BATCH_SIZE: int = Field(
        default=8,
        ge=1,
        le=128,
    )

    EMBEDDING_LOCAL_ONLY: bool = True

    # =================================================
    # Qdrant配置
    # =================================================

    QDRANT_PATH: str = "./data/qdrant"

    QDRANT_COLLECTION: str = "travel_knowledge"

    # =================================================
    # RAG配置
    # =================================================

    RAG_TOP_K: int = Field(
        default=5,
        ge=1,
        le=20,
    )

    # =================================================
    # 6. 环境变量配置
    # =================================================

    # Day 11 Redis配置
    # =================================================

    REDIS_HOST: str = "127.0.0.1"

    REDIS_PORT: int = 6379

    REDIS_DB: int = 2

    REDIS_PASSWORD: str = ""

    REDIS_TIMEOUT: float = Field(
        default=2,
        gt=0,
    )

    # =================================================
    # 缓存过期时间
    # =================================================

    CACHE_WEATHER_TTL: int = Field(
        default=600,
        gt=0,
    )

    CACHE_FORECAST_TTL: int = Field(
        default=1800,
        gt=0,
    )

    CACHE_POI_TTL: int = Field(
        default=3600,
        gt=0,
    )

    CACHE_GEOCODE_TTL: int = Field(
        default=86400,
        gt=0,
    )

    CACHE_ROUTE_TTL: int = Field(
        default=900,
        gt=0,
    )

    # =================================================
    # 用户限流配置
    # =================================================

    RATE_LIMIT_REQUESTS: int = Field(
        default=10,
        ge=1,
    )

    RATE_LIMIT_WINDOW: int = Field(
        default=60,
        ge=1,
    )

    # =================================================
    # 外部API重试配置
    # =================================================

    API_MAX_ATTEMPTS: int = Field(
        default=3,
        ge=1,
        le=5,
    )

    API_RETRY_BASE_DELAY: float = Field(
        default=1,
        gt=0,
    )

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()