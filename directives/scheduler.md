# 每日排程指令 (Daily Scheduler Directive)

**目標 (Goal)**：自動化執行資料抓取 Agents。

**頻率 (Frequency)**：每日執行 (可於資料庫 `config` 表中設定，Key: `scheduler.yahoo_time`, `scheduler.google_time`)。

**輸入 (Inputs)**：
- 資料庫 `config` 表 (備援：`utils/ai-news_config.json`)

**工具 (Tools)**：
- `execution/scheduler.py`

**流程 (Process)**：
1. 從資料庫讀取設定 (若無則使用 `utils/ai-news_config.json`)。
2. 初始化 `BlockingScheduler` (APScheduler)。
3. 根據設定的時間排程工作：
    - `fetch_news` (Yahoo Finance)
    - `fetch_google_news` (Google News)
4. 啟動排程器。

**輸出 (Output)**：
- 工作執行記錄 (Logs)。
