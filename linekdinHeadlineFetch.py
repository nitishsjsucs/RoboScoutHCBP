import requests
from bs4 import BeautifulSoup

def fetch_html(url: str) -> BeautifulSoup:
    """Fetch HTML from a URL, imitating a browser request."""
    headers = {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
        "Accept-Encoding": "gzip, deflate, br",
        "Connection": "keep-alive",
        "Upgrade-Insecure-Requests": "1",
    }
    
    response = requests.get(url, headers=headers, timeout=10)
    response.raise_for_status()
    
    return BeautifulSoup(response.text, "html.parser")


if __name__ == "__main__":
    url = "https://example.com"  # Replace with target URL
    soup = fetch_html(url)
    print(soup.prettify())
