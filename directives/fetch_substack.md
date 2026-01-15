# Fetch Substack News Directive

**Goal**: Fetch latest posts from specified Substack newsletters, summarize them using LLM, and store them in the database.

## 1. Inputs
- **Config**: DB Table `config` (fallback: `utils/aiDB_config.json`) containing a list of `substack_targets`.
  - Format: List of Substack URLs or IDs (e.g., `["https://newsletter.pragmaticengineer.com", "blog.cryptostars.is"]`).
  - The script should automatically append `/feed` to these URLs to get the RSS feed.

## 2. Tools & Libraries
- `feedparser`: To parse Substack RSS feeds.
- `fetch_common` (Smart Fetch): To fetch full content using `curl_cffi` or Playwright.
- `curl_cffi`: Required for Smart Fetch.
- `LLMClient`: To generate JSON summaries (Summary, Keywords).
- `psycopg2`: To insert data into PostgreSQL (`data` table).

## 3. Process Flow
1. **Load Config**: Read `substack_targets` from Database (fallback: `utils/aiDB_config.json`).
2. **Iterate Targets**:
   - Construct RSS URL: `target_url + "/feed"`.
   - Parse feed using `feedparser`.
3. **Process Entries** (Newest 5 items):
   - **Extract Metadata**: Title, Link, Published Date (`pubDate`).
   - **Deduplication**: Calculate SHA256 hash of the *Link*. Check `data` table (hash) to skip duplicates.
   - **Content Extraction**:
     - Prefer `entry.content` or `entry.description` from RSS.
     - If content is short (< 500 chars), use `Smart Fetch` (`fetch_common.py`) to retrieve full content.
   - **Content Filtering**:
     - Skip if content is empty or too short.
     - **Note**: Substack fetcher explicitly ignores `skip_domains` filtering (fetches all targets).
4. **LLM Processing**:
   - Use `LLMClient` to generate a JSON summary.
   - Model: `gemma3:27b-it-qat` (or configured default).
   - Prompt: Extract `summary` (Traditional Chinese) and `keywords`.
5. **Storage**:
   - Insert into `data` table.
   - Fields:
     - `source`: "substack"
     - `title`: Entry Title
     - `keywords`: JSON list from LLM
     - `summary`: LLM Summary
     - `url`: Entry Link
     - `hash`: SHA256 Hash
     - `metadata`: JSON dump (original RSS entry data)
     - `published_at`: Parsed datetime object.

## 4. Output
- Populated `data` table with Substack articles.
- Console logs for progress and errors.
- `url_error.txt` for failed fetches/empty content.

## 5. Edge Cases
- **Bypassing Anti-Scraping**: Use standard User-Agent headers. Substack RSS is usually open.
- **Date Parsing**: Handle standard RSS date formats. Fallback to `datetime.now()` if parsing fails.
- **SSL Errors**: Retry with `verify=False` if encountered (using standard `fetch_content` robustness).
