from sqlalchemy import inspect, text

from app.db.database import Base, engine

from app.models.travel_session import TravelSession

from app.models.user import User
from app.models.travel import (
    TravelRequirementRecord,
    TravelPlan,
)
from app.models.knowledge import (
    KnowledgeDocument,
    KnowledgeChunk,
)

def init_db():

    print("正在连接MySQL数据库...")

    with engine.connect() as connection:

        database_name = connection.execute(
            text("SELECT DATABASE()")
        ).scalar()

        print(f"当前数据库：{database_name}")

    print("正在创建数据表...")

    Base.metadata.create_all(bind=engine)

    inspector = inspect(engine)

    tables = inspector.get_table_names()

    print("数据库初始化成功！")

    print("当前数据库中的表：")

    for table in tables:
        print(f"  - {table}")


if __name__ == "__main__":
    init_db()