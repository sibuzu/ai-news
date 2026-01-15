# Fetch Yahoo Finance News Directive

**Goal**: Fetch company news for specific stock symbols from Yahoo Finance.

**Inputs**:
- Configuration: DB Table `config` (fallback: `utils/aiDB_config.json`).
- Skip Domains: DB Table `domains` (fallback: `utils/skip_domains.md`).
- Database connection (to check for duplicates and store results).

**Tools**:
- `execution/fetch_yahoo_finance.py`

**Process**:
1. Load configuration from Database (fallback to `utils/aiDB_config.json`).
2. Retrieve target stock symbols.
3. For each symbol:
    a. Use `yfinance` Ticker news.
    b. Extract title, link, publisher, timestamp.
    c. link is likely format as {'url': 'https://finance...', 'site': ...}
    d. calc hash of url of link
    c. Check if hash already exists in DB (`data` table).
    d. If exists, skip. If not, continue.
    e. Use `Smart Fetch` (`fetch_common.py`) to retrieve content:
       - Try `curl_cffi` (fast, mimicking Chrome 120).
       - Fallback to `Playwright` if blocked (403/503/Empty).
    f. find published_at from ( metadata like "pubDate": "2026-01-13T16:30:50Z")
    g. Use Ollama LLM to generate summary.
        input: {title: title, content: content}
        output: ask LLM to return required json format 
        {
            "summary": text (300 words summary)
            "keywords": ["keyword1", "keyword2", ...]
        }
    h. insert into `data` table with 
        source: 'yahoo_finance'
        title: title
        keywords: keywords
        summary: summary
        url: url
        hash: hash of url
        metadata: link without 'url' key (remaining keys are site, title, etc.)
        published_at: published_date (if available, otherwise current date)
        
3. Load skip url list from Database (fallback: `utils/skip_domains.md`).
    a. Skip domains defined in DB/File (e.g., investors.com, wsj.com).

4. Log success/failure counts.

**Output**:
- New news items stored in PostgreSQL `data` table.
- Logs of operation.
