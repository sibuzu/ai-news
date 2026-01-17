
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
- **工具庫 centralization**：
  - Embedding 與 Summary 邏輯統一封裝於 `execution/llm_client.py`。
  - 長文本處理採用 **Recursive Chunking with Overlap** 機制 (類似 llm_long)。
  - 網頁內容抓取統一使用 `execution/fetch_common.py` 中的 `fetch_html`。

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
- 確保 PostgreSQL 容器已安裝 `pgvector`。

### Step 2: 程式碼重構與集中化 (Refactoring)
- **LLM Client (`execution/llm_client.py`)**:
    - 集中管理 `embed_text` (生成向量) 與 `generate_summary` (生成摘要)。
    - 實作 **Recursive Chunking with Overlap**：當文本超過 context window 時，自動切分並使用 Map-Reduce 策略。
    - 支援 `embeddinggemma:300m` 作為預設 Embedding 模型。
- **Fetch Common (`execution/fetch_common.py`)**:
    - 提供 `fetch_html(url)`：統一的網頁抓取入口。
    - 提供 **Vector / Embedding Helpers** (`extract_text_from_html`, `compute_embedding_for_content`) 供所有模組共用。

### Step 3: Embedding 生成服務 (Generate/Backfill)
- **即時生成 (Real-time)**：
  - 各大爬蟲 (`fetch_yahoo_finance.py`, `fetch_google_news.py`, `fetch_substack.py`) 已整合 `LLMClient`。
  - 在生成摘要後，自動將 `Title + Summary` 進行 Embedding 並寫入 `data` 表。
- **回填 (Backfill / `execution/generate_embeddings.py`)**：
  - 用於處理舊資料。
  - **輸入**：讀取 `data` 表中 `embedding` 為 NULL 且 **非付費牆 (paywalled IS FALSE)** 的資料 Summary 不為空。
  - **處理**：
    1. 組合 `Title + Summary`。
    2. 呼叫 `LLMClient.embed_text()` 生成向量並寫回。

### Step 4: 查詢優化
- 在 `webclient/backend.py` 的搜尋邏輯中，結合 SQL 過濾與向量搜尋。
- 使用 `1 - (embedding <=> query_vector)` 計算相似度。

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
