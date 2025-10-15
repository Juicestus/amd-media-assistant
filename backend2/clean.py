import asyncio
import time
import traceback
import json
import os
from hashlib import sha1
import scraper 
from tts import generate_tts, upload_tts, remove_file
from db import init_db_containers
from base import ctx
from dotenv import load_dotenv

STALE_TIME = 0 * 60 * 60   # 12 hours   

async def run_delete_job():
    print("Deleting stale articles...")

    try:
        existing = list(ctx.articles_container.read_all_items())
    except Exception as e:
        print("Error reading existing articles:", e)
        existing = []

    
    current_time = int(time.time())
    stale_articles = [a for a in existing if current_time - a.get("timestamp", 0) < STALE_TIME]
    
    print(f"Marked {len(stale_articles)} of {len(existing)} articles for deletion.")
    
    deleted_count = 0
    for article in stale_articles:
        try:
            ctx.articles_container.delete_item(item=article, partition_key=article['id'])
            deleted_count += 1
        except Exception as e:
            print(f"Error deleting article {article.get('id')}: {e}")
    
    print(f"Deleted {deleted_count} stale articles.")
    print("Delete job completed.")

if __name__ == "__main__":
    load_dotenv()
    init_db_containers(ctx)
    asyncio.run(run_delete_job())