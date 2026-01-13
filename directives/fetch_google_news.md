# Fetch Google News Directive

**Goal**: Fetch global news for specific keywords from Google News (RSS).

**Inputs**:
- List of keywords (e.g., "AI", "NVIDIA", "台積電").
- Region/Language settings (Default: TW/zh-Hant).

**Tools**:
- `execution/fetch_google_news.py`

**Process**:
1. Retrieve target keywords.
2. For each keyword:
    a. Construct RSS URL: `https://news.google.com/rss/search?q={KEYWORD}&hl=zh-TW&gl=TW&ceid=TW:zh-Hant`
    b. Parse RSS feed (XML).
    c. Extract title, link, pubDate.
    d. Check for duplicates in DB.
    e. Insert into `items` table with `source_id` "Google News".
3. Log results.

**Output**:
- News items in `items` table.
