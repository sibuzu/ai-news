# Web Client 開發指令 (Web Client Directive)

**目標 (Goal)**：建立一個基於網頁的互動介面，讓使用者能透過自然語言搜尋已抓取的新聞資料。

**工具 (Tools)**：
- Python
- Streamlit

**步驟 (Steps)**：

1. **建立目錄**：
   - 建立 `webclient/` 目錄，在此實作網頁用戶端程式碼。

2. **介面設計 (UI Design)**：
   - 畫面風格應類似 Gemini 的簡潔對話框 (如下圖 `fig_1.png` 所示)。
   - **輸入區塊**：
     - **對話輸入框 (Chat Input)**：供使用者輸入自然語言問題。
     - **篩選條件 (Filters)**：
       - **最近天數 (Days)**：限制搜尋的時間範圍。
       - **最多筆數 (Max Results)**：限制回傳的結果數量。
   - ![UI Example](webclient_fig/fig_1.png)

3. **查詢功能 (Search Functionality)**：
   - 支援自然語言查詢，例如：「我要找台積電法說會新聞」。
   - 程式需根據使用者的問題、設定的天數與筆數，從資料庫中找出最相關的新聞。
   - (後端應結合 SQL 時間篩選與 Vector 語義搜尋)。

4. **結果呈現 (Result Presentation)**：
   - 搜尋結果以 Markdown 格式排版列出，格式如下：

   ```markdown
   ## 1. 
    + Title: 台積電今天法說...
    + Date: 2026/01/15
    + Keyword: 台積電, 法說會, nVidia, ...
    + URL: https://...
    + Source: yahoo_finance
    + Summary: 台積電今年創新高，...
    
   ## 2.
    ...
   ```

5. **互動控制區 (Control Bar)**：
   - 回覆區上方應有一排功能圖示 (ICONS)，類似 `webclient_fig2.png`。
   - **功能**：
     - **複製 (Copy)**：複製回答內容。
     - **下載 (Download)**：下載回答內容。
     - **顯示行數控制 (Pagination)**：
       - 預設顯示 `[300]` 行。
       - 避免因結果過多導致網頁載入過慢或顯示不全。
       - 若內容超過限制，應提供「顯示更多」或分頁機制。