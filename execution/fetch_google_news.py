import json
import feedparser

from urllib.parse import quote
from datetime import datetime
from email.utils import parsedate_to_datetime
from bs4 import BeautifulSoup
from llm_client import LLMClient
from fetch_common import (
    get_db_connection,
    get_url_hash,
    log_error_url,
    load_config,
    load_skip_domains,
    load_skip_domains,
    fetch_html,
    decode_google_news_url
)

def fetch_content(url):
    """Fetch article content using fetch_common and BeautifulSoup."""
    html_content = fetch_html(url)
    if not html_content:
        return None
        
    try:
        soup = BeautifulSoup(html_content, 'html.parser')
        
        # Heuristic for main content
        # Try common article body classes
        article_body = soup.find('article')
        if not article_body:
             article_body = soup.find('div', class_='article-body')
        if not article_body:
             article_body = soup.find('div', id='content')
        
        if article_body:
            paragraphs = article_body.find_all('p')
            text = "\n".join([p.get_text() for p in paragraphs])
        else:
            # Fallback 1: get all p tags but filter out very short ones
            paragraphs = soup.find_all('p')
            text = "\n".join([p.get_text() for p in paragraphs if len(p.get_text()) > 20])
            
            # Fallback 2: If p-tags yielded little content, try generic div/span extraction
            if len(text) < 100:
                 # Alternative: soup.get_text() and filter lines
                 raw_text = soup.get_text(separator='\n')
                 lines = [line.strip() for line in raw_text.split('\n') if len(line.strip()) > 50]
                 text = "\n".join(lines)
            
        return text
    except Exception as e:
        print(f"Error parsing content from {url}: {e}")
        return None

def fetch_google_news(keywords, skip_domains=None):
    conn = get_db_connection()
    conn.autocommit = True
    cursor = conn.cursor()
    
    llm = LLMClient()
    SKIP_DOMAINS = skip_domains or []

    for keyword in keywords:
        print(f"\nFetching Google News for '{keyword}'...")
        encoded_keyword = quote(keyword)
        
        # Dual-region feeds with 7-day filter
        rss_urls = [
            f"https://news.google.com/rss/search?q={encoded_keyword}+when:7d&hl=en-US&gl=US&ceid=US:en-US",
            f"https://news.google.com/rss/search?q={encoded_keyword}+when:7d&hl=zh-TW&gl=TW&ceid=TW:zh-Hant",
        ]
        
        for rss_url in rss_urls:
            # print(f"  Feed: {rss_url}")
            feed = feedparser.parse(rss_url)
            
            if not feed.entries:
                print("    No entries found.")
                continue
                
            # Limit entries
            for entry in feed.entries:
                title = entry.title
                google_link = entry.link
                pub_date_str = entry.get("published")
                
                print(f"    Processing: {title}")
                
                # Check date first to save processing time
                try:
                    if pub_date_str:
                        published_at = parsedate_to_datetime(pub_date_str)
                    else:
                        published_at = datetime.now()

                    # 7-day filter logic (Disabled by user request, rely on RSS 'when:7d')
                    # if published_at.tzinfo:
                    #         now_aware = datetime.now().astimezone(published_at.tzinfo)
                    #         if (now_aware - published_at).days > 7:
                    #             print(f"      Skipping: Older than 7 days ({published_at})")
                    #             continue
                    # else:
                    #     if (datetime.now() - published_at).days > 7:
                    #             print(f"      Skipping: Older than 7 days ({published_at})")
                    #             continue

                except Exception as e:
                    print(f"      Date parsing warning: {e}")
                    published_at = datetime.now()
                
                # 1. Decode URL
                try:
                    decoded = decode_google_news_url(google_link)
                    if decoded.get("status"):
                        final_link = decoded.get("decoded_url")
                    else:
                        print(f"      Decoding failed: {decoded}")
                        continue
                except Exception as e:
                    print(f"      Error decoding URL: {e}")
                    continue
                    
                if not final_link:
                    continue
                    
                # 2. Deduplication (Hash check)
                url_hash = get_url_hash(final_link)
                cursor.execute("SELECT 1 FROM data WHERE hash = %s", (url_hash,))
                if cursor.fetchone():
                    # print(f"      Skipping duplicate.")
                    continue
                
                # 3. Skip Paywalls
                if any(domain in final_link for domain in SKIP_DOMAINS):
                    print(f"      Skipping paywalled content: {final_link}")
                    continue
                    
                # 4. Fetch Content
                content = fetch_content(final_link)
                if not content or len(content) < 100:
                    content_len = len(content) if content else 0
                    print(f"      Final Link: {final_link}")
                    print(f"      Skipping: Content too short or empty. (n={content_len})")
                    log_error_url(final_link, f"Content too short/empty (n={content_len})")
                    continue
                    
                # 6. Generate Summary
                print(f"      Final Link: {final_link}")
                print(f"      Published At: {published_at}")
                print("      Generating summary...")
                try:
                    summary_data = llm.generate_summary(content, model="gemma3:27b-it-qat", format="json")
                    
                    summary_text = summary_data.get("summary", "")
                    keywords_list = summary_data.get("keywords", [])
                    
                    print(f"      Summary: n={len(summary_text)} {summary_text}")
                    # print(f"      Keywords: {keywords_list}")
                    
                except Exception as e:
                    print(f"      Error summarizing: {e}")
                    continue

                # 7. Insert into DB            
                try:
                    metadata = {}
                    
                    cursor.execute("""
                        INSERT INTO data (source, title, keywords, summary, url, hash, metadata, published_at)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                    """, (
                        "google_news",
                        title,
                        keywords_list,
                        summary_text,
                        final_link,
                        url_hash,
                        json.dumps(metadata),
                        published_at
                    ))
                    print(f"      Saved to DB.")
                except Exception as e:
                    print(f"      Error saving to DB: {e}")

    cursor.close()
    conn.close()

if __name__ == "__main__":
    CONFIG = load_config()
    GOOGLE_KEYWORDS = CONFIG.get("google_keywords", [])
    SKIP_DOMAINS = load_skip_domains()

    if not GOOGLE_KEYWORDS:
        print("No google_keywords found in config.")
    else:
        fetch_google_news(GOOGLE_KEYWORDS, SKIP_DOMAINS)
