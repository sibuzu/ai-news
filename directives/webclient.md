# Web Client 開發指令 (Web Client Directive)

**目標 (Goal)**：建立一個基於網頁的互動介面，讓使用者能透過自然語言搜尋已抓取的新聞資料。

**架構 (Architecture)**：
- **前端 (UI)**：`webclient/app.py` (使用 Streamlit)
- **後端 (Logic)**：`webclient/backend.py` (負責資料庫連線與搜尋邏輯)

**工具 (Tools)**：
- Python, Streamlit, Psycopg2, Pgvector
- `execution.llm_client` (用於將使用者查詢轉為向量)

**步驟 (Steps)**：

1. **建立目錄**：
   - 建立 `webclient/` 目錄。

2. **後端實作 (`webclient/backend.py`)**：
   - **DB連線**：使用 `psycopg2` 連接 PostgreSQL。
   - **搜尋核心 (Hybrid Search)**：
     - **輸入**：使用者查詢 (text), 天數 (days), 筆數 (limit)。
     - **流程**：
       1. **Embedding**：呼叫 `LLMClient.embed_text(query)` 將查詢轉為向量 (768維)。
       2. **SQL 查詢**：結合向量距離排序與時間過濾。
          ```sql
          SELECT 
              title, 
              published_at, 
              source, 
              keywords, 
              url, 
              summary,
              1 - (embedding <=> %s) AS similarity
          FROM data
          WHERE published_at >= NOW() - INTERVAL '%s days'
          ORDER BY embedding <=> %s
          LIMIT %s;
          ```
       3. **回傳**：回傳字典列表 `List[Dict]`，包含前端所需欄位。

3. **介面設計 (`webclient/app.py`)**：
   - **對話框風格**：類似 Gemini/ChatGPT 的簡潔介面。
   - **側邊欄 (Sidebar)**：
     - **最近天數 (Days)**：Slider 或 Input (預設 30)。
     - **最多筆數 (Max Results)**：Input (預設 10)。
     - **顯示行數限制 (Max Lines)**：Slider (預設 300)，控制 Markdown 顯示長度。
   - **主區塊**：
     - **輸入框**：自然語言查詢 (例如：「找台積電法說會新聞」)。
     - **結果顯示**：
       - 呈現搜尋到的新聞卡片 (包含標題連結、摘要、關鍵字)。
       - 提供 **Markdown 原始碼區塊** (方便複製)。
       - 提供 **下載按鈕** (下載 .md 檔)。

4. **結果呈現格式 (Markdown)**：
   - 按相關性排序呈現：
   ```markdown
   ## 1. [標題](URL)
    + **Date:** YYYY-MM-DD
    + **Source:** ...
    + **Keyword:** [k1, k2...]
    + **Summary:** ...
   ```

5. **注意事項**：
   - 確保 `execution` 模組可被匯入 (需設定 `sys.path`)。
   - 處理資料庫連線錯誤與查無資料的情況。
   - 向量維度必須與 DB 設定 (768) 一致。

## 啟動方式 (How to Start)

在專案根目錄執行：
```bash
# 直接啟動
streamlit run webclient/app.py

# 或使用 uv (推薦)
uv run streamlit run webclient/app.py
```