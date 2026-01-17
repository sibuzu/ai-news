# Yahoo Finance News 抓取指令 (Fetch Yahoo Finance News Directive)

**目標 (Goal)**：從 Yahoo Finance 抓取指定股票代碼 (Stock Symbols) 的公司新聞。

**輸入 (Inputs)**：
- 設定：資料庫 `config` 表 (備援：`utils/ai-news_config.json`)。
- 略過網域：資料庫 `domains` 表 (備援：`utils/skip_domains.md`)。
- 資料庫連線 (檢查重複與儲存結果)。

**工具 (Tools)**：
- `execution/fetch_yahoo_finance.py`

**流程 (Process)**：
1. 從資料庫讀取設定 (若無則使用 `utils/ai-news_config.json`)。
2. 取得目標股票代碼 (Stock Symbols)。
3. 針對每個代碼 (Symbol)：
    a. 使用 `yfinance` Ticker news 功能。
    b. 提取標題、連結、發布者、時間戳記。
    c. 解析連結結構 (格式通常為 `{'url': 'https://finance...', 'site': ...}`)。
    d. 計算連結 URL 的 Hash。
    e. 檢查 Hash 是否已存在於 DB (`data` table)。
    f. 若已存在，則略過；否則繼續。
    g. 使用「智慧抓取 (Smart Fetch)」(`fetch_common.py`) 取得內容：
       - 優先嘗試 `curl_cffi` (快速，模擬 Chrome 120)。
       - 若被封鎖 (403/503/Empty)，則退回使用 `Playwright`。
    h. 從 Metadata 找出發布時間 (例如 `"pubDate": "2026-01-13T16:30:50Z"`)。
    i. 使用 Ollama LLM 生成摘要。
        - 輸入：`{title: title, content: content}`
        - 輸出：要求 LLM 回傳下列 JSON 格式：
        ```json
        {
            "summary": "約 300 字摘要",
            "keywords": ["關鍵字1", "關鍵字2", ...]
        }
        ```
    j. 寫入 `data` table：
        - `source`: 'yahoo_finance'
        - `title`: title
        - `keywords`: keywords
        - `summary`: summary
        - `url`: url
        - `hash`: hash
        - `metadata`: 連結中除 `url` 外的剩餘資訊 (如 site 等)
        - `published_at`: published_date (若無則使用當下日期)

4. 載入略過網域清單 (資料庫或 `utils/skip_domains.md`)。
    - 略過清單中定義的網域 (例如 `investors.com`, `wsj.com` 等付費牆或不支援網站)。

5. 記錄成功/失敗次數 (Log)。

**輸出 (Output)**：
- 儲存於 PostgreSQL `data` table 的新新聞項目。
- 操作記錄檔 (Logs)。
