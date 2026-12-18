from pathlib import Path
from threading import RLock

from qdrant_client import QdrantClient, models

from app.core.config import settings


class VectorStore:

    def __init__(self):

        self._client = None

        self._lock = RLock()

        self.collection_name = (
            settings.QDRANT_COLLECTION
        )

    # =================================================
    # 1. 初始化Qdrant客户端
    # =================================================

    def get_client(self) -> QdrantClient:

        with self._lock:

            if self._client is None:

                path = Path(
                    settings.QDRANT_PATH
                ).resolve()

                path.mkdir(
                    parents=True,
                    exist_ok=True,
                )

                self._client = QdrantClient(
                    path=str(path),
                )

            return self._client

    # =================================================
    # 2. 确保向量集合存在
    # =================================================

    def ensure_collection_exists(self):

        with self._lock:

            client = self.get_client()

            exists = client.collection_exists(
                collection_name=self.collection_name
            )

            if not exists:

                client.create_collection(

                    collection_name=self.collection_name,

                    vectors_config=models.VectorParams(

                        size=settings.EMBEDDING_DIMENSION,

                        distance=models.Distance.COSINE,
                    ),
                )

                print(
                    f"创建向量集合："
                    f"{self.collection_name}"
                )

            else:

                info = client.get_collection(
                    self.collection_name
                )

                vector_config = (
                    info.config.params.vectors
                )

                if (
                    isinstance(vector_config, dict)
                    or vector_config.size
                    != settings.EMBEDDING_DIMENSION
                    or vector_config.distance
                    != models.Distance.COSINE
                ):

                    raise ValueError(
                        "现有向量集合的维度或距离配置不匹配"
                    )

    # =================================================
    # 3. 写入向量
    # =================================================

    def upsert_points(
        self,
        points: list[models.PointStruct],
    ):

        if not points:
            return

        with self._lock:

            client = self.get_client()

            client.upsert(

                collection_name=self.collection_name,

                points=points,

                wait=True,
            )

    # =================================================
    # 4. 获取已有向量ID
    # =================================================

    def get_all_ids(self) -> set[int]:

        with self._lock:

            client = self.get_client()

            ids = set()

            offset = None

            while True:

                points, offset = client.scroll(

                    collection_name=self.collection_name,

                    limit=256,

                    offset=offset,

                    with_payload=False,

                    with_vectors=False,
                )

                ids.update(
                    int(point.id)
                    for point in points
                )

                if offset is None:
                    break

            return ids

    # =================================================
    # 5. 删除已经失效的向量
    # =================================================

    def delete_points(
        self,
        point_ids: list[int],
    ):

        if not point_ids:
            return

        with self._lock:

            client = self.get_client()

            client.delete(

                collection_name=self.collection_name,

                points_selector=models.PointIdsList(
                    points=point_ids
                ),

                wait=True,
            )

    # =================================================
    # 6. 语义检索
    # =================================================

    def search(
        self,
        vector: list[float],
        top_k: int = 5,
        city: str | None = None,
        category: str | None = None,
        score_threshold: float | None = None,
    ) -> list[dict]:

        with self._lock:

            client = self.get_client()

            if not client.collection_exists(
                self.collection_name
            ):

                raise RuntimeError(
                    "向量集合尚未建立，请先运行"
                    " build_vector_index.py"
                )

            conditions = []

            if city:

                conditions.append(
                    models.FieldCondition(

                        key="city",

                        match=models.MatchValue(
                            value=city
                        ),
                    )
                )

            if category:

                conditions.append(
                    models.FieldCondition(

                        key="category",

                        match=models.MatchValue(
                            value=category
                        ),
                    )
                )

            query_filter = None

            if conditions:

                query_filter = models.Filter(
                    must=conditions
                )

            response = client.query_points(

                collection_name=self.collection_name,

                query=vector,

                query_filter=query_filter,

                limit=top_k,

                score_threshold=score_threshold,

                with_payload=True,

                with_vectors=False,
            )

            results = []

            for point in response.points:

                payload = point.payload or {}

                results.append({

                    "chunk_id": int(point.id),

                    "score": round(
                        float(point.score),
                        6,
                    ),

                    "document_id": payload.get(
                        "document_id"
                    ),

                    "city": payload.get("city"),

                    "category": payload.get(
                        "category"
                    ),

                    "filename": payload.get(
                        "filename"
                    ),

                    "page_number": payload.get(
                        "page_number"
                    ),

                    "chunk_index": payload.get(
                        "chunk_index"
                    ),

                    "content": payload.get(
                        "content",
                        "",
                    ),

                    "source": payload.get(
                        "source"
                    ),
                })

            return results

    # =================================================
    # 7. 获取向量数据库统计信息
    # =================================================

    def get_stats(self) -> dict:

        with self._lock:

            client = self.get_client()

            exists = client.collection_exists(
                self.collection_name
            )

            if not exists:

                return {
                    "collection": self.collection_name,
                    "exists": False,
                    "points_count": 0,
                }

            count = client.count(

                collection_name=self.collection_name,

                exact=True,
            ).count

            return {
                "collection": self.collection_name,
                "exists": True,
                "points_count": count,
                "dimension": settings.EMBEDDING_DIMENSION,
                "distance": "Cosine",
                "storage_mode": "local",
            }

    # =================================================
    # 8. 关闭数据库
    # =================================================

    def close(self):

        with self._lock:

            if self._client is not None:

                self._client.close()

                self._client = None


vector_store = VectorStore()