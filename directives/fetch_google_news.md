# Google News 抓取指令 (Fetch Google News Directive)

**目標 (Goal)**：從 Google News (RSS) 抓取特定關鍵字的全球新聞。

**輸入 (Inputs)**：
- 設定：資料庫 `config` 表 (備援：`utils/ai-news_config.json`)。
- 略過網域：資料庫 `domains` 表 (備援：`utils/skip_domains.md`)。
- 地區/語言設定 (預設：TW/zh-Hant)。

**工具 (Tools)**：
- `execution/fetch_google_news.py`

**流程 (Process)**：
1. 從資料庫讀取設定 (若無則使用 `utils/ai-news_config.json`)。
2. 從資料庫讀取略過網域清單 (若無則使用 `utils/skip_domains.md`)。
3. 取得目標關鍵字。
4. 針對每個搜尋關鍵字 (search_keyword)：
    a. 建構 RSS URL (包含最近 7 天)：
       - 中文 (台灣)：`https://news.google.com/rss/search?q={KEYWORD}&hl=zh-TW&gl=TW&ceid=TW:zh-Hant`
       - 英文 (美國)：`https://news.google.com/rss/search?q={KEYWORD}&hl=en-US&gl=US&ceid=US:en-US`
    b. 解析 RSS Feed (XML)。
    c. 提取標題 (title)、連結 (link)、發布日期 (published_at)。
    d. 使用 `googlenewsdecoder` 解碼連結，並計算解碼後 URL 的 Hash 值。
    e. 檢查 Hash 是否已存在於 DB (`data` table)。
    f. 若 Hash 已存在、或是網域在 `skip_domains` 清單中、或為付費內容，則略過。否則繼續。
    g. 使用「智慧抓取 (Smart Fetch)」(`fetch_common.py`) 取得內容：
       - 優先嘗試 `curl_cffi` (快速，模擬 Chrome 120)。
       - 若被封鎖 (403/503/Empty)，則退回使用 `Playwright`。
    h. 使用 Ollama LLM 生成摘要。
        - 輸入：`{title: title, content: content}`
        - 輸出：要求 LLM 回傳下列 JSON 格式：
        ```json
        {
            "summary": "約 300 字的摘要內容",
            "keywords": ["關鍵字1", "關鍵字2", ...]
        }
        ```
    i. 寫入 `data` table：
        - `source`: 'google_news'
        - `title`: title
        - `keywords`: keywords
        - `summary`: summary
        - `url`: url
        - `hash`: url_hash
        - `metadata`: {}
        - `published_at`: published_date (若無則使用當下日期)
        
5. 記錄執行結果 (Log)。

**輸出 (Output)**：
- 儲存於 `data` table 的新聞項目。
