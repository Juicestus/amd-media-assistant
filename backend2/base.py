from urllib.parse import urlparse
import re

ARTICLE_CATEGORIES = ['politics', 'sports', 'economy', 'news']

class Context:
    def __init__(self):
        self.directories_container = None
        self.articles_container = None
        self.app = None
        
ctx = Context()

def url_to_path(url: str) -> str:
    parsed = urlparse(url)
    return parsed.path or "/"

def url_to_domain_path(url: str) -> str:
    parsed = urlparse(url)
    path = parsed.path or ""
    return f"{parsed.netloc}{path}"
    
def oneway_keyify(k) -> str:
    k = k.replace(" ", "-").lower()
    return re.sub(r"[^a-z0-9-]", "", k)
