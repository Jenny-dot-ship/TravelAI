from pathlib import Path

from app.db.database import SessionLocal

from app.rag.document_parser import (
    SUPPORTED_EXTENSIONS,
)

from app.rag.knowledge_service import (
    import_document,
)


BASE_DIR = (
    Path(__file__).resolve().parent
    / "data"
    / "travel_knowledge"
)


def main():

    if not BASE_DIR.exists():

        raise FileNotFoundError(
            f"知识库目录不存在：{BASE_DIR}"
        )

    statistics = {
        "created": 0,
        "updated": 0,
        "skipped": 0,
        "failed": 0,
        "chunks": 0,
    }

    print("=" * 60)

    print("开始导入旅游知识库")

    print("=" * 60)

    for city_dir in sorted(BASE_DIR.iterdir()):

        if not city_dir.is_dir():
            continue

        city = city_dir.name

        print(f"\n当前城市：{city}")

        for file_path in sorted(city_dir.iterdir()):

            if not file_path.is_file():
                continue

            if file_path.name.startswith("~$"):
                continue

            if (
                file_path.suffix.lower()
                not in SUPPORTED_EXTENSIONS
            ):
                continue

            with SessionLocal() as db:

                try:

                    result = import_document(
                        db=db,
                        file_path=file_path,
                        city=city,
                    )

                    status = result["status"]

                    statistics[status] += 1

                    statistics["chunks"] += (
                        result["chunks_count"]
                    )

                    print(
                        f"[{status.upper()}] "
                        f"{file_path.name} "
                        f"文本块数量："
                        f"{result['chunks_count']}"
                    )

                except Exception as exc:

                    db.rollback()

                    statistics["failed"] += 1

                    print(
                        f"[FAILED] "
                        f"{file_path.name} "
                        f"错误：{exc}"
                    )

    print("\n" + "=" * 60)

    print("旅游知识库导入结束")

    print("=" * 60)

    print(
        f"新增文档：{statistics['created']}"
    )

    print(
        f"更新文档：{statistics['updated']}"
    )

    print(
        f"跳过文档：{statistics['skipped']}"
    )

    print(
        f"失败文档：{statistics['failed']}"
    )

    print(
        f"处理文件对应文本块总数："
        f"{statistics['chunks']}"
    )

    if statistics["failed"] > 0:

        raise SystemExit(1)


if __name__ == "__main__":

    main()