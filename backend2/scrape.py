import asyncio
import random
import time
import traceback
from dotenv import load_dotenv
from base import ctx, oneway_keyify, url_to_domain_path
from db import init_db_containers
from tts import generate_tts, upload_tts, remove_file
import scraper


async def process_article(article, ctx):
    url = article["url"]
    log = f"[Process Article {url_to_domain_path(url)}] "
    logsp = ' ' * len(log)

    if url.endswith(".cms"):
        print("Skipping CMS page.")
        return False

    scraped = {}
    try:
        scraped = await scraper.scrape_article_body(url)
    except Exception as e:
        print(f"Scrape failed for {url}: {e}")
        traceback.print_exc()
        return False
    
    scraped['id'] = oneway_keyify(url)
    print(log + '\n\tArticle properties identified:')
    print('\t| Title:', scraped['title'])
    print('\t| Category:', scraped['category'])
    print('\t| Key:', scraped['id'])
    print('\t| Length:', len(scraped['content']))

    if not scraped or not scraped.get("content") or len(scraped['content']) == 0:
        print(log + f"Still no content for {url}")
        return False
    
    if  len(scraped['content']) < 500:
        print(log + f"Content length too short")
        return False

    try:
        ctx.articles_container.upsert_item(scraped)
        print(log + f"Saved {scraped['id']} to Cosmos")
    except Exception as e:
        print(log + f"Cosmos error for {url}: {e}")

    try:
        for suffix, text in [("title", scraped["title"]), ("content", scraped["content"])]:
            tts_file = f"{scraped['id']}-{suffix}.wav"
            await generate_tts(text, tts_file)
            await upload_tts(tts_file)
            await remove_file(tts_file)
        print(log + "TTS done.")
    except Exception as e:
        print(log + f"TTS error for {url}: {e}")
        traceback.print_exc()

    return True


async def process_directories(ctx, max_links=10):
    logp = '[Process Directories]'
    try:
        directories = list(ctx.directories_container.read_all_items())
    except Exception as e:
        print(logp + f"Error reading directories: {e}")
        return []

    new_articles = []
    for d in directories:
        url = d.get("url")
        if not url:
            continue
        try:
            links = await scraper.grab_article_links_from_page(url)
            for link in links[:max_links]:
                article = {
                    "id": oneway_keyify(link),
                    "url": link,
                    "title": "",
                    "content": "",
                    "category": "news",
                    "timestamp": int(time.time() * 1000),
                    "site": url,
                    "key": oneway_keyify(link)
                }
                ctx.articles_container.upsert_item(article)
                new_articles.append(article)
        except Exception as e:
            print(logp + f"Error scraping {url}: {e}")
            traceback.print_exc()

    print(logp + f"Added {len(new_articles)} new empty articles.")
    return new_articles


# ------------------------
# Main scrape loop
# ------------------------

async def run_scrape_job(ctx, min_articles=60, sleep_seconds=60):
    """Main continuous scrape loop."""
    logp = '[Process]'
    while True:
        try:
            # 1. Get all articles
            all_articles = list(ctx.articles_container.read_all_items())
            now = int(time.time())
            one_day_ago_ms = (now - 24 * 60 * 60) * 1000

            # 2. Filter new + empty
            recent = [a for a in all_articles if a.get("timestamp", 0) >= one_day_ago_ms]
            empty = [a for a in recent if not a.get("title")]

            print(logp + f"All: {len(all_articles)} | Recent: {len(recent)} | Empty: {len(empty)}")

            # 3. If not enough recent articles, fetch new ones
            if len(recent) < min_articles:
                print(logp + "Not enough recent articles -> scraping directories...")
                await process_directories(ctx)
                continue  # Immediately restart loop to refresh state

            # 4. Fill empty ones
            while empty:
                art = random.choice(empty)
                success = await process_article(art, ctx)
                empty.remove(art)
                if not success:
                    print(logp + "Skipping failed article.")
                await asyncio.sleep(2)  # small delay to avoid hammering

            print(f"All recent articles filled. Sleeping for {sleep_seconds}s...\n")
            await asyncio.sleep(sleep_seconds)

        except Exception as e:
            print(logp + f"Main loop error: {e}")
            traceback.print_exc()
            await asyncio.sleep(10)  # recover after crash delay


# ------------------------
# Entrypoint
# ------------------------

if __name__ == "__main__":
    load_dotenv()
    init_db_containers(ctx)
    asyncio.run(run_scrape_job(ctx))
