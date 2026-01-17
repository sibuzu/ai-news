# ai-news 專案代碼目標

## 基於三層架構 (3-Layer Architecture)：

1. 建立一個資料庫，每日自動從網路抓取相關資料與新聞。
2. 確保所有資料與模型皆在本地 (Local) 運行。
3. 資料庫選用 PostgreSQL (支援 JSONB) 搭配 `pgvector` 擴充套件。
4. 整合本地 Windows Ollama LLM 模型 (Model: `gemma3:27b-it-qat`)。
   - **注意**：程式可能運行於 Windows、WSL 或 (同一台機器的) Docker 上，需確保連線設定 (如 `host.docker.internal`) 正確。
5. 支援多種資料來源，包括：
   - Yahoo Finance (公司新聞)
   - Google Global News
   - 台灣證交所公告與財報
   - Reddit
   - Substack
   - (未來保留擴充彈性)
6. 針對不同來源支援不同的關鍵字策略 (如 Yahoo Finance 使用股票代碼，Google News 使用關鍵字)。
7. 實作多 Agents 併發抓取以提升效率。
8. 規劃完善的資料欄位，以利後續 AI 分析。
9. 針對文件檔 (PDF, DOCX, PPTX)：
   - 依時間建立目錄存檔 (檔名格式：`日期_來源_原始標題.副檔名`)。
   - 使用 Hash 機制避免重複檔案。
   - 使用 LLM 模型生成 300 字摘要並存入 DB。
10. 資料每日抓取，需實作去重機制 (Deduplication)。
11. 鎖定主題：投資、科技、AI、加密貨幣。
12. 實作資料庫向量化 (Vectorization) 以支援語義檢索。
13. 文件說明須以繁體中文為主。

----
## 額外說明 (Additional Notes)：

1. 新增 `tests/` 目錄，包含 `test_db`、`test_llm`、`test_google_news`、`test_yahoo_finance` 等測試案例，以快速驗證連線與功能正常。
2. 關鍵字 (Keywords) 與目標 (Targets) 等設定字串，應儲存於 `utils/ai-news_config.json` (JSON 格式)。