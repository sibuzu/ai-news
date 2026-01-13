# Daily Scheduler Directive

**Goal**: Automate the daily execution of data fetching agents.

**Frequency**: Daily (e.g., at 08:00 AM).

**Tools**:
- `execution/scheduler.py`

**Process**:
1. Initialize `BlockingScheduler` (APScheduler).
2. Schedule jobs:
    - `fetch_news` (Yahoo Finance)
    - `fetch_google_news` (Google News)
3. Start scheduler.

**Output**:
- Logs of job execution.
