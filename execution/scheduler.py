import logging
from datetime import datetime
from apscheduler.schedulers.blocking import BlockingScheduler
from execution.fetch_substack import fetch_substack_feeds
from execution.fetch_yahoo_finance import fetch_yahoo_news as fetch_yahoo
from execution.fetch_google_news import fetch_google_news as fetch_google
from execution.fetch_common import load_config, load_skip_domains

# Configure Logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

def job_fetch_all():
    """
    Execute all fetchers sequentially:
    1. Substack (ignore skip domains as per policy)
    2. Yahoo Finance
    3. Google News
    """
    start_time = datetime.now()
    logging.info(f"Starting Scheduled Batch Job at {start_time}")
    
    # Reload config/lists fresh each time from DB
    config = load_config()
    skip_domains = load_skip_domains()
    
    # 1. Substack
    try:
        logging.info(">>> Step 1/3: Fetching Substack...")
        targets = config.get("substack_targets", [])
        if targets:
            fetch_substack_feeds(targets, skip_domains)
        else:
            logging.warning("No substack_targets found.")
    except Exception as e:
        logging.error(f"Error in Substack Fetcher: {e}")

    # 2. Yahoo Finance
    try:
        logging.info(">>> Step 2/3: Fetching Yahoo Finance...")
        targets = config.get("yahoo_targets", [])
        if targets:
            fetch_yahoo(targets)
        else:
            logging.warning("No yahoo_targets found.")
    except Exception as e:
        logging.error(f"Error in Yahoo Fetcher: {e}")

    # 3. Google News
    try:
        logging.info(">>> Step 3/3: Fetching Google News...")
        keywords = config.get("google_keywords", [])
        if keywords:
            fetch_google(keywords, skip_domains)
        else:
            logging.warning("No google_keywords found.")
    except Exception as e:
        logging.error(f"Error in Google News Fetcher: {e}")

    end_time = datetime.now()
    duration = end_time - start_time
    logging.info(f"Batch Job Finished. Duration: {duration}")

if __name__ == "__main__":
    scheduler = BlockingScheduler()
    
    # Schedule: Every 8 hours (00:00, 08:00, 16:00)
    # Cron format: minute=0, hour='0,8,16'
    scheduler.add_job(job_fetch_all, 'cron', hour='0,8,16', minute=0, misfire_grace_time=3600, coalesce=True)
    
    logging.info("Scheduler started.")
    logging.info("Jobs scheduled at: 00:00, 08:00, 16:00 daily.")
    logging.info("Target Sequence: Substack -> Yahoo -> Google")
    
    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        pass
