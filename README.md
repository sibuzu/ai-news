# aiDB - AI 驅動的自動化資料庫系統

aiDB 是一個基於 3-Layer Architecture 的自動化資料收集與分析系統。它整合了 PostgreSQL (pgvector) 與本地 Ollama LLM，能夠自動從多個來源 (Yahoo Finance, Google News) 抓取資料，並進行摘要與向量化儲存，以供後續語義檢索使用。

## 功能特色
- **自動化資料抓取**：支援 Yahoo Finance 個股新聞與 Google News 關鍵字新聞。
- **本地 AI 整合**：使用 Ollama 運行 Gemma 3 (或其他模型) 進行文章摘要。
- **向量資料庫**：使用 pgvector 儲存文章向量，支援語義搜尋。
- **檔案處理**：支援 PDF/DOCX/PPTX 檔案匯入、去重與歸檔 (基礎實作)。
- **排程執行**：內建 Scheduler 每天自動執行抓取任務。

## 系統需求
- **OS**: Linux / WSL (推薦)
- **Database**: PostgreSQL 15+ (需安裝 `pgvector` extension)
- **LLM**: Ollama (本地運行，預設 port 11434)
- **Python**: 3.8+

## 安裝與設定

1. **建立專案環境**
   ```bash
   pip install -r requirements.txt
   ```

2. **設定環境變數**
   複製 `.env.example` 為 `.env` 並填入資料庫與 Ollama 設定。
   ```bash
   cp .env.example .env
   ```

3. **初始化資料庫**
   此指令會建立 `aidb` 資料庫、啟用 vector extension 並建立所需 Tables。
   ```bash
   python execution/db_init.py
   ```

## 使用方式

### 手動執行抓取
- **Yahoo Finance** (設定於 `execution/fetch_yahoo_finance.py`):
  ```bash
  python execution/fetch_yahoo_finance.py
  ```
- **Google News** (設定於 `execution/fetch_google_news.py`):
  ```bash
  python execution/fetch_google_news.py
  ```

### 啟動排程器 (Scheduler)
每天早上 8:00 自動抓取資料。
```bash
python execution/scheduler.py
```

## 專案結構
- `directives/`: 操作指令 (SOP) 與說明文件。
- `execution/`: Python 執行腳本 (主要邏輯)。
- `data_archive/`: 下載檔案的存放目錄。
