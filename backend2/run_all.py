import asyncio
import threading
import time
import logging
from datetime import datetime
from apscheduler.schedulers.background import BackgroundScheduler
from dotenv import load_dotenv

# Import your Flask app and job
from app import app
from db import init_db_containers
from base import ctx
from scrape import run_scrape_job  

logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)

def run_daily_task():
    """Runs the async scraping job once per day."""
    logging.info("Starting daily scrape job...")
    try:
        load_dotenv()
        init_db_containers(ctx)
        asyncio.run(run_scrape_job(ctx))
        logging.info("Daily scrape job completed successfully.")
    except Exception as e:
        logging.exception(f"Error during daily scrape job: {e}")

def start_scheduler():
    scheduler = BackgroundScheduler()
    scheduler.add_job(run_daily_task, "cron", hour=5, minute=0)
    scheduler.start()
    logging.info("Scheduler started (daily at 05:00 UTC).")

    # Keep thread alive
    try:
        while True:
            time.sleep(3600)
    except (KeyboardInterrupt, SystemExit):
        scheduler.shutdown()

def start_flask():
    """Starts the Flask server."""
    logging.info("Starting Flask server on port 8000...")
    app.run(host="0.0.0.0", port=8000, debug=False)

if __name__ == "__main__":
    threading.Thread(target=start_scheduler, daemon=True).start()
    # Run Flask app (blocking)
    start_flask()
