# Fetch Yahoo Finance News Directive

**Goal**: Fetch company news for specific stock symbols from Yahoo Finance.

**Inputs**:
- Configuration file: `aiDB_config.json` (key: `yahoo_targets`).
- Database connection (to check for duplicates and store results).

**Tools**:
- `execution/fetch_yahoo_finance.py`

**Process**:
1. Load configuration from `aiDB_config.json`.
2. Retrieve target stock symbols.
3. For each symbol:
    a. Use `yfinance` Ticker news.
    b. Extract title, link, publisher, timestamp.
    c. Check if URL/Hash already exists in DB (`items` table).
    d. If new, insert into `items` table with `source_id` pointing to "Yahoo Finance".
3. Log success/failure counts.

**Output**:
- New news items stored in PostgreSQL `items` table.
- Logs of operation.
