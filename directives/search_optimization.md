
# 搜尋優化指南 (Search Optimization)

## 目標 (Goal)
在數萬筆新聞資料中實現「秒級搜尋」，確保在大量數據下仍能保持極佳的查詢效能。

## 策略 (Strategy)
利用 PostgreSQL 的強大索引功能，針對 **時間篩選** 與 **語意搜尋** 建立專用索引。

### 1. 時間索引 (Time-based Indexing)
- **目的**：加速日期範圍篩選 (例如：最近 7 天、特定月份)。
- **方法**：使用 **B-tree** 索引。
- **欄位**：`published_at`
- **實作指令**：
  ```sql
  CREATE INDEX IF NOT EXISTS idx_data_published_at ON data USING btree (published_at DESC);
  ```
  > *Note: 使用 DESC 排序是因為通常查詢都是找「最新」的新聞。*

### 2. 向量索引 (Vector Indexing)
- **目的**：加速語意相似度搜尋 (例如：「台積電法說會」能找到相關語意文章，而不僅僅是關鍵字匹配)。
- **方法**：使用 **HNSW (Hierarchical Navigable Small World)** 索引。
- **欄位**：`embedding` (需新增此欄位儲存向量)
- **模型**：`embeddinggemma:300m` (Local Ollama)。
- **維度**：**768** (EmbeddingGemma 2B/Content-based models 通常為 768，需確認實際輸出)。
- **距離度量**：`vector_cosine_ops` (Cosine Similarity) 或 `vector_l2_ops` (Euclidean)。
- **前置需求**：需安裝 `pgvector` 擴充套件。
- **實作指令**：
  ```sql
  -- 啟用 pgvector
  CREATE EXTENSION IF NOT EXISTS vector;
  
  -- 新增向量欄位 (維度 768)
  ALTER TABLE data ADD COLUMN IF NOT EXISTS embedding vector(768);
  
  -- 建立 HNSW 索引
  CREATE INDEX IF NOT EXISTS idx_data_embedding_hnsw ON data USING hnsw (embedding vector_cosine_ops);
  ```

## 實作步驟 (Implementation Steps)

### Step 1: 資料庫 Schema 更新
- 修改 `set_db_config.py` 或透過 Migration Script，確保 `data` 表包含 `embedding` 欄位 (dim=768)。
- 確保 PostgreSQL 容器已安裝 `pgvector` (目前的 `ankane/pgvector:latest` 映像檔已包含)。

### Step 2: Embedding 生成服務
- 建立一個新的 Execution Tool (例如 `execution/generate_embeddings.py`)。
- **輸入**：讀取 `data` 表中 `embedding` 為 NULL 的資料。
- **處理**：
  1. 將 `title` + `summary` 組合文本。
  2. 呼叫 `Ollama` 的 Embedding API (模型: `embeddinggemma:300m`) 生成向量。
- **輸出**：將生成的向量寫回資料庫的 `embedding` 欄位。
- **排程**：整合至 `scheduler.py`，在爬蟲完成後執行，或獨立週期執行。

### Step 3: 查詢優化
- 在 `webclient/backend.py` 的搜尋邏輯中，結合 SQL 過濾與向量搜尋。
- **混合搜尋 (Hybrid Search)** 範例 SQL：
  ```sql
  SELECT *, 1 - (embedding <=> '[...user_query_vector...]') AS similarity
  FROM data
  WHERE published_at >= NOW() - INTERVAL '7 days'  -- B-tree 索引加速
  ORDER BY embedding <=> '[...user_query_vector...]' LIMIT 20; -- HNSW 索引加速
  ```

## 注意事項 (Notes)
- **維度一致性**：務必確認 `embeddinggemma:300m` 輸出維度為 **768**，DB 欄位定義必須完全一致。
- **索引維護**：HNSW 索引建立較慢，建議在寫入時同步生成向量，或批次處理。
- **Ollama 設置**：確保 `docker-compose.yml` 中的 Ollama 服務有 pull `embeddinggemma:300m` 模型。
