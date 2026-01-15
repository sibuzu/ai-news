# Fetch Google News Directive

**Goal**: Fetch global news for specific keywords from Google News (RSS).

**Inputs**:
- Configuration: DB Table `config` (fallback: `utils/aiDB_config.json`).
- Skip Domains: DB Table `domains` (fallback: `utils/skip_domains.md`).
- Region/Language settings (Default: TW/zh-Hant).

**Tools**:
- `execution/fetch_google_news.py`

**Process**:
1. Load configuration from Database (fallback to `utils/aiDB_config.json`).
2. Load skip domains from Database (fallback to `utils/skip_domains.md`).
2. Retrieve target keywords.
3. For each search_keyword:
    a. Construct RSS URL: `https://news.google.com/rss/search?q={KEYWORD}&hl=zh-TW&gl=TW&ceid=TW:zh-Hant` and English `https://news.google.com/rss/search?q={KEYWORD}&hl=en-US&gl=US&ceid=US:en-US` and the latest 7 days.
    b. Parse RSS feed (XML).
    c. Extract title, link, published date.
    d. decode link using googlenewsdecoder and calc hash of decoded link
    e. Check if hash already exists in DB (`data` table).
    f. If exists or domain in `skip_domains` (DB/File) or paid content, skip. If not, continue.
    g. Use `Smart Fetch` (`fetch_common.py`) to retrieve content:
       - Try `curl_cffi` (fast, mimicking Chrome 120).
       - Fallback to `Playwright` if blocked (403/503/Empty).
    g. Use Ollama LLM to generate summary.
        input: {title: title, content: content}
        output: ask LLM to return required json format 
        {
            "summary": text (300 words summary)
            "keywords": ["keyword1", "keyword2", ...]
        }
    h. insert into `data` table with 
        source: 'google_news'
        title: title
        keywords: keywords
        summary: summary
        url: url
        hash: hash of url
        metadata: {}
        published_at: published_date (if available, otherwise current date)
        
4. Log results.

**Output**:
- News items in `data` table.
