# Substack News 抓取指令 (Fetch Substack News Directive)

**目標 (Goal)**：從指定的 Substack 電子報抓取最新文章，使用 LLM 生成摘要，並寫入資料庫。

## 1. 輸入 (Inputs)
- **設定 (Config)**：資料庫 `config` 表 (備援：`utils/ai-news_config.json`)，包含 `substack_targets` 清單。
  - 格式：Substack URL 或 ID 列表 (例如：`["https://newsletter.pragmaticengineer.com", "blog.cryptostars.is"]`)。
  - 腳本應自動在這些 URL 後附加 `/feed` 以獲取 RSS 來源。

## 2. 工具與函式庫 (Tools & Libraries)
- `feedparser`：解析 Substack RSS feeds。
- `fetch_common` (智慧抓取)：使用 `curl_cffi` 或 Playwright 抓取完整內容。
- `curl_cffi`：Smart Fetch 所需。
- `LLMClient`：生成 JSON 格式摘要 (Summary, Keywords)。
- `psycopg2`：將資料寫入 PostgreSQL (`data` 表)。

## 3. 流程 (Process Flow)
1. **載入設定**：從資料庫讀取 `substack_targets` (備援：`utils/ai-news_config.json`)。
2. **迭代目標 (Iterate Targets)**：
   - 建構 RSS URL：`target_url + "/feed"`。
   - 使用 `feedparser` 解析摘要。
3. **處理文章 (Process Entries)** (取最新的 5 篇)：
   - **提取 Metadata**：標題 (Title)、連結 (Link)、發布時間 (Published Date / `pubDate`)。
   - **去重 (Deduplication)**：計算 *Link* 的 SHA256 Hash。檢查 `data` 表中是否已存在此 Hash，若有則略過。
   - **內容提取 (Content Extraction)**：
     - 優先使用 RSS 中的 `entry.content` 或 `entry.description`。
     - 若內容過短 (< 500 字元)，則呼叫 `Smart Fetch` (`fetch_common.py`) 抓取完整網頁內容。
   - **內容過濾**：
     - 若內容為空或過短，則略過。
     - **注意**：Substack 抓取器明確忽略 `skip_domains` 過濾機制 (即抓取所有目標)。
4. **LLM 處理**：
   - 使用 `LLMClient` 生成 JSON 摘要。
   - 模型：`embeddinggemma:300m` (或預設配置)。
   - Prompt：提取繁體中文 `summary` 與 `keywords`。
5. **儲存 (Storage)**：
   - 寫入 `data` 表。
   - 欄位：
     - `source`: "substack"
     - `title`: 文章標題
     - `keywords`: JSON 關鍵字列表
     - `summary`: LLM 摘要
     - `url`: 文章連結
     - `hash`: SHA256 Hash
     - `metadata`: JSON dump (原始 RSS entry 資料)
     - `published_at`: 解析後的 datetime 物件。

## 4. 輸出 (Output)
- 寫入 `data` 表的 Substack 文章。
- Console logs (進度與錯誤訊息)。
- `url_error.txt` (記錄失敗的抓取或空內容)。

## 5. 邊界情況 (Edge Cases)
- **繞過反爬蟲**：使用標準 User-Agent 標頭。Substack RSS 通常是公開的。
- **日期解析**：處理標準 RSS 日期格式。若解析失敗，則退回使用 `datetime.now()`。
- **SSL 錯誤**：若遇到錯誤，可在 `fetch_content` 中重試 (或使用 `verify=False`，視強韌性需求而定)。
