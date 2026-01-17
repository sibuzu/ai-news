# AI News - AI 驅動的自動化資料庫系統

AI News 是一個基於 3-Layer Architecture 的自動化資料收集與分析系統。它整合了 PostgreSQL (pgvector) 與本地 Ollama LLM，能夠自動從多個來源 (Yahoo Finance, Google News) 抓取資料，並進行摘要與向量化儲存，以供後續語義檢索使用。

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

2. **啟動資料庫 (推薦使用 Docker)**
   由於需要 `pgvector` extension，最簡單的方式是使用我們提供的 `docker-compose.yml` (位於 `utils/postgresql/`)：
   ```bash
   # 請確保已安裝 Docker Desktop (Windows) 並開啟 WSL 整合
   # 注意：需加上 --env-file .env 以確保正確讀取密碼設定
   docker-compose -f docker/postgresql/docker-compose.yml --env-file .env up -d
   ```
   這會啟動：
   - **PostgreSQL**: Port 5432 (包含 `pgvector`)
   - **Adminer**: Port 8080 (輕量級 Web 管理介面)

3. **設定環境變數**
   複製 `.env.example` 為 `.env` 並填入設定。若使用 Docker，預設設定即可運作。
   ```bash
   cp .env.example .env
   ```

4. **初始化資料庫 Schema**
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

### 4. WSL 連線設定 (如適用)
若您在 Windows 上運行 Ollama，但在 WSL 中運行 AI News，需進行以下設定讓 WSL 能連線到 Windows 的 Ollama：

1. **Windows 端設定 Environment Variable**:
   - 設定系統環境變數 `OLLAMA_HOST` 為 `0.0.0.0`。
   - 重新啟動 Ollama (Quit from tray and run `ollama serve` or open app)。
2. **WSL 端修改 .env**:
   - 修改 `.env` 中的 `OLLAMA_HOST`:
     ```bash
     # 方法 1: 使用 host.docker.internal (若有安裝 Docker Desktop)
     OLLAMA_HOST=http://host.docker.internal:11434
     
     # 方法 2: 使用 Windows IP (Nameserver IP)
     # 可在 WSL 執行 `cat /etc/resolv.conf` 查看 nameserver
     OLLAMA_HOST=http://<YOUR_NAMESERVER_IP>:11434
     ```

## 專案結構
- `directives/`: 操作指令 (SOP) 與說明文件。
- `execution/`: Python 執行腳本 (主要邏輯)。
- `data_archive/`: 下載檔案的存放目錄。
