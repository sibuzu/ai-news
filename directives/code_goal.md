# aiDB Project Code

## Based on the 3-Layer Architecture:

1. 建立一個資料庫，每天從網路抓相關資料與新聞
2. 全部資料與MODEL都在LOCAL。
3. DB 用 PostgreSQL(JSONB) + pgvector
4. 有 local Windows ollama LLM Model 可以 CALL; model: gemma3:27b-it-qat, 但此程式有可能在 WINDOWS，WSL 或者 (同機器的) DOCKER 上運行，請注意 
5. 資料來源可能有多種，如 yahoo finance for company news, google global news, 台灣證交所公告與財報，reddit, substack 等，以後可能還會增加。
6. 不同來源可能用不用的關鍵字，如 yahoo finance 可能用 stock code, google global news 可能用 keyword. 
7. 不同來源抓取時，可以用不同的 agents 同時抓取，增加效率。
8. 之後這些資料會用 AI 分析，請規畫好欄位。
9. 若是 pdf, docx, pptx 等文件，請用將檔案，依時間建目錄，檔名格式 日期_來源_原始標題.副檔名，並用HASH來避免重覆檔案，然後用 LLM model 作 300 字摘要，存入 DB 中。
10. 資料會每天抓，可能會有重覆抓取，要能去除重覆資料。
11. 網路資料主要是以投資、科技、AI、加密貨幣為主。
12. DB 要有向量化，之後可以作語義檢索。
13. 文件說明以中文為主。

----
## Additional Notes:

1. 增加 tests/ 目錄，下面有 test_db, test_llm, test_google_news, test_yahoo_finance 與其他 agent test cases, 可以快速測試是否正常連線。
2. keywords, targets 等字串，存在 `utils/aiDB_config.json` (json format)。