from threading import Lock

from sentence_transformers import SentenceTransformer

from app.core.config import settings


class EmbeddingService:

    def __init__(self):

        self._model = None

        self._lock = Lock()

    # =================================================
    # 1. 延迟加载模型
    # =================================================

    def load_model(self) -> SentenceTransformer:

        with self._lock:

            if self._model is None:

                print("正在加载Embedding模型...")

                print(
                    f"模型：{settings.EMBEDDING_MODEL}"
                )

                print(
                    f"设备：{settings.EMBEDDING_DEVICE}"
                )

                model = SentenceTransformer(
                    settings.EMBEDDING_MODEL,
                    device=settings.EMBEDDING_DEVICE,
                    local_files_only=(
                        settings.EMBEDDING_LOCAL_ONLY
                    ),
                )

                dimension = (
                    model.get_sentence_embedding_dimension()
                )

                if dimension != settings.EMBEDDING_DIMENSION:

                    raise ValueError(
                        f"模型实际维度为{dimension}，"
                        f"配置维度为"
                        f"{settings.EMBEDDING_DIMENSION}"
                    )

                self._model = model

                print("Embedding模型加载成功")

            return self._model

    # =================================================
    # 2. 批量文本向量化
    # =================================================

    def embed_texts(
        self,
        texts: list[str],
    ) -> list[list[float]]:

        if not texts:
            return []

        if any(
            not isinstance(text, str)
            or not text.strip()
            for text in texts
        ):

            raise ValueError(
                "向量化文本不能为空"
            )

        model = self.load_model()

        with self._lock:

            embeddings = model.encode(
                texts,

                batch_size=settings.EMBEDDING_BATCH_SIZE,

                normalize_embeddings=True,

                convert_to_numpy=True,

                show_progress_bar=False,
            )

        return embeddings.tolist()

    # =================================================
    # 3. 单条问题向量化
    # =================================================

    def embed_query(
        self,
        query: str,
    ) -> list[float]:

        return self.embed_texts(
            [query]
        )[0]


# =====================================================
# 创建全局模型服务实例
# =====================================================

embedding_service = EmbeddingService()