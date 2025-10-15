import asyncio
from playwright.async_api import async_playwright
import json
import time
import llm
import stats
from base import ARTICLE_CATEGORIES, url_to_domain_path

def site_from_url(url: str) -> str:
    parts = url.split("/")[2].split(".")
    return parts[-2] + "." + parts[-1]

async def sleep(ms: int):
    await asyncio.sleep(ms / 1000.0)
    
def strip_to_json_braces(s: str) -> str:
    start = s.find('{')
    end = s.rfind('}')
    if start == -1 or end == -1 or end < start:
        return s  
    return s[start:end + 1]

async def grab_article_links_from_page(url):
    base = site_from_url(url)
    log = f"[Scrape Directory {base}] "
    data = ""
    
    async with async_playwright() as p:
        print(log + "Attempting to load page")
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()

        await page.goto(url, wait_until="domcontentloaded", timeout=10000)
        print(log + "Loaded page")

        await page.wait_for_selector("body", timeout=10000)
        print(log + "Found body selected")

        data = await page.evaluate(
            """() => Array.from(
                new Set(
                    Array.from(document.querySelectorAll('a'))
                         .map(a => a.href)
                         .filter(h => h && h.startsWith('http'))
                )
            )"""
        )

        print(log + f"Scraped {len(data)} unique links")
        await page.close()
        await browser.close()
        
    data = [ link for link in data if base in link ]
    data = stats.auto_biased_sample(data, 40, mode=stats.BIAS_EVEN)
    print(log + f"Filtered to {len(data)} links")
        
    msg = (
        "Please filter the links to only be the ones that are for specific articles. "
        "We want links that yield a specific article, not just a general topic. "
        "Please return your response in a JSON object with a single entry 'articles' "
        "which is a list of article links as strings.\n"
        + "\n".join(data)
    )
    
    resp = llm.query_gemini(msg, llm.GEMINI_20_FLASH)
   
    links = []
    try:
        parsed = json.loads(strip_to_json_braces(resp))
        if isinstance(parsed, dict) and "articles" in parsed:
            links = parsed["articles"]
        
        # if response wraps in {"text": {"value": "..."}}
        elif isinstance(parsed, list) and "text" in parsed[0]:
            inner = json.loads(parsed[0]["text"]["value"])
            links = inner["articles"]
        else:
            print(log + "Unexpected LLM format:", parsed)
            return []
    except Exception as e:
        print(log + "Failed to parse LLM response:", e)
        print(log + "Raw LLM output:", resp)
        return []
    
    print(log + f"LLM produced {len(links)} links")
    return links

async def scrape_article_body(url: str):
    log = f"[Scrape Article {url_to_domain_path(url)}] "

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()

        try:
            await page.goto(url, wait_until="domcontentloaded", timeout=10000)
        except Exception as e:
            print(log + f"Failed to load page: {e}")
            return None
        
        await page.wait_for_selector("body", timeout=10000)

        # collect body text
        text_content = await page.evaluate(
            """() => {
                let text = "";
                for (const el of document.body.querySelectorAll('p, h1, h2, h3')) {
                    text += el.innerText + "\\n";
                }
                return text;
            }"""
        )
        
        await page.close()
        await browser.close()

    print(log + f"Scraped {len(text_content)} chars of text")

    # Build prompt for LLM

    msg = f"""The following is the text scraped from an HTML page for a news article. Please return a JSON object with the following:
- "title": the title of the article (string)
- "category": the most accurate category to describe the content, one of {json.dumps(ARTICLE_CATEGORIES)}
- "content": the main body text from what you can determine. remove any text that doesn't seem to be part of the article body. do not modify the contents of the article, only remove random text which does not fit. Also, add periods before all newlines that logically corespond to breaks in the text.

The scraped text is below
=========================

{text_content}
"""

    resp = llm.query_gemini(msg, llm.GEMINI_25_FLASH)
    article = None
    try:
        parsed = json.loads(strip_to_json_braces(resp))
        article = {
            "url": url,
            "site": site_from_url(url),
            "title": parsed.get("title", ""),
            "category": parsed.get("category", ""),
            "content": parsed.get("content", ""),
            "timestamp": int(time.time() * 1000)
        }
    except json.JSONDecodeError:
        print(log + "Failed to parse LLM JSON:", resp[:500])
        return None
    
    print(log + f"Parsed {len(article['content'])} chars of content")
    return article


async def test_article_links():
    links = await grab_article_links_from_page('https://www.filmfare.com/')
    print(links)
    
async def test_article():
    article = await scrape_article_body('https://www.filmfare.com/features/10-hindi-movies-that-have-older-women-romance-younger-men-15364.html')
    print('Article properties identified:')
    print('| Title: ' + article['title'])
    print('| Category: ' + article['category'])
    print('| Content:\n', article['content'])
    
if __name__ == '__main__':
    asyncio.run(test_article())