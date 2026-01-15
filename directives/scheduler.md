# Daily Scheduler Directive

**Goal**: Automate the daily execution of data fetching agents.

**Frequency**: Daily (Configurable in DB Table `config`, keys: `scheduler.yahoo_time`, `scheduler.google_time`).

**Inputs**:
- DB Table `config` (fallback: `utils/aiDB_config.json`)

**Tools**:
- `execution/scheduler.py`

**Process**:
1. Load configuration from Database (fallback to `utils/aiDB_config.json`).
2. Initialize `BlockingScheduler` (APScheduler).
3. Schedule jobs based on configured times:
    - `fetch_news` (Yahoo Finance)
    - `fetch_google_news` (Google News)
3. Start scheduler.

**Output**:
- Logs of job execution.
