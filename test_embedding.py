import time

import numpy as np

from app.rag.embedding_service import (
    embedding_service,
)


def main():

    print("=" * 60)

    print("TravelAI Embedding模型测试")

    print("=" * 60)

    texts = [

        "带父母去成都旅行，怎样安排才不会太累？",

        "携带老人旅行时应减少长时间步行，"
        "每天安排一到两个景点并预留休息时间。",

        "成都火锅是当地具有代表性的特色美食。",

        "北京故宫博物院拥有丰富的历史文化资源。",
    ]

    start_time = time.perf_counter()

    vectors = embedding_service.embed_texts(
        texts
    )

    duration = (
        time.perf_counter() - start_time
    )

    vectors = np.array(vectors)

    print("\n向量化完成")

    print(f"文本数量：{len(texts)}")

    print(f"向量矩阵形状：{vectors.shape}")

    print(f"向量维度：{vectors.shape[1]}")

    print(f"耗时：{duration:.2f}秒")

    print("\n第一条向量的前10个数值：")

    print(vectors[0][:10])

    print("\n向量模长：")

    print(
        np.linalg.norm(
            vectors,
            axis=1,
        )
    )

    print("\n语义相似度测试：")

    query_vector = vectors[0]

    for index in range(1, len(texts)):

        score = float(
            np.dot(
                query_vector,
                vectors[index],
            )
        )

        print("-" * 60)

        print(
            f"候选文本：{texts[index]}"
        )

        print(
            f"相似度：{score:.4f}"
        )

    if vectors.shape != (4, 1024):

        raise RuntimeError(
            "向量维度异常"
        )

    if not np.isfinite(vectors).all():

        raise RuntimeError(
            "向量包含无效数值"
        )

    print("\nEmbedding基础测试通过！")


if __name__ == "__main__":

    main()