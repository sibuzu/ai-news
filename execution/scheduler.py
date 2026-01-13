import logging
from apscheduler.schedulers.blocking import BlockingScheduler
from execution.fetch_yahoo_finance import fetch_news as fetch_yahoo
from execution.fetch_google_news import fetch_google_news as fetch_google

import json

# Configure Logging
logging.basicConfig(level=logging.INFO)

def load_config():
    try:
        with open("aiDB_config.json", "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        logging.warning("Config file not found. Using defaults.")
        return {}

def job_yahoo():
    logging.info("Starting Yahoo Finance Fetcher...")
    config = load_config()
    targets = config.get("yahoo_targets", ["AAPL", "NVDA", "TSM", "2330.TW", "MSFT", "GOOGL"])
    fetch_yahoo(targets)
    logging.info("Yahoo Finance Fetcher Finished.")

def job_google():
    logging.info("Starting Google News Fetcher...")
    config = load_config()
    keywords = config.get("google_keywords", ["人工智慧", "台積電", "NVIDIA", "加密貨幣", "生成式AI"])
    fetch_google(keywords)
    logging.info("Google News Fetcher Finished.")

if __name__ == "__main__":
    scheduler = BlockingScheduler()
    config = load_config()
    sched_config = config.get("scheduler", {})
    
    # Parse times from config or default
    y_time = sched_config.get("yahoo_time", "08:00").split(":")
    g_time = sched_config.get("google_time", "08:10").split(":")
    
    scheduler.add_job(job_yahoo, 'cron', hour=int(y_time[0]), minute=int(y_time[1]))
    scheduler.add_job(job_google, 'cron', hour=int(g_time[0]), minute=int(g_time[1]))
    
    print("Scheduler started. Press Ctrl+C to exit.")
    print(f"Jobs scheduled: Yahoo ({sched_config.get('yahoo_time', '08:00')}), Google ({sched_config.get('google_time', '08:10')})")
    
    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        pass
