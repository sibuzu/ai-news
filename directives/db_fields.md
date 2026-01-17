## data
- source: str
- title: str
- paywalled: bool
- keywords: list[str]
- summary: str
- url: str
- hash: str
- metadata: json
- published_at: datetime
- embedding: vector (requires pgvector)

## config
- key: str (Primary Key)
- value: jsonb

## domains
- domain: str (Primary Key)
- type: str ('skip' or 'pw')
- created_at: datetime

-----------
在數萬筆新聞中也能「秒搜」，你需要針對這兩個條件建立索引：
- 時間索引 (B-tree)：加速日期篩選。
- 向量索引 (HNSW)：加速語意比對。
使用 EmbeddingGemma