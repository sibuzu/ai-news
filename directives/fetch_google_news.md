# Fetch Google News Directive

**Goal**: Fetch global news for specific keywords from Google News (RSS).

**Inputs**:
- Configuration file: `aiDB_config.json` (key: `google_keywords`).
- Region/Language settings (Default: TW/zh-Hant).

**Tools**:
- `execution/fetch_google_news.py`

**Process**:
1. Load configuration from `aiDB_config.json`.
2. Retrieve target keywords.
3. For each keyword:
    a. Construct RSS URL: `https://news.google.com/rss/search?q={KEYWORD}&hl=zh-TW&gl=TW&ceid=TW:zh-Hant`
    b. Parse RSS feed (XML).
    c. Extract title, link, pubDate.
    d. Check for duplicates in DB.
    e. Insert into `items` table with `source_id` "Google News".
3. Log results.

**Output**:
- News items in `items` table.
