0. create webclient/ directory. 在下面實作一個網頁client
1. 一開始畫面就是如 GEMINI 簡單的對話框, 如下圖。 對話框除了問問題的文字欄外，還有兩個 InputBox, 最近天數 與 最多筆數。

[image](webclient_fig/fig_1.png)

2. 使用者可以用自然語言查資料，例如「我要找台積電法說會新聞」。

3. 程式就會依使用者需求，找出最近天數內，最多筆數的新聞出來。

4. 然後以 Markdown 排版列出找到的新聞，如下格式

   ```
   ## 1. 
    + Title: 台積電今天法說...
    + Date: 2026/01/15
    + Keyword: 台積電, 法說會, nVidia, ...
    + URL: https://...
    + Source: yahoo_finance
    + Summary: 台積電今年創新高，...
    
   ## 2.
    :
    
5. 回復的排版類似 [image](webclient_fig2.png), 但在上面有一排 ICONS, 可以 copy, download 和 顯示行數[300], 顯示行數可以控制在網頁上，一次回答最多只列出[300] 行，避免太多筆數網頁顯示不下。

6. 使用 Python + Streamlit
   
   