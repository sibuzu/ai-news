import json
import feedparser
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
    fetch_html
)

def fetch_content_from_url(url):
    """Fetch article content using fetch_common and BeautifulSoup (Fallback)."""
    html_content = fetch_html(url, timeout=10) # 10s default in common is 15s but ok
    if not html_content:
        return None
        
    try:
        soup = BeautifulSoup(html_content, 'html.parser')
        
        # Substack content usually in div class="available-content" or "post-bate-content" (for paywalled)
        # or main article tag
        article_body = soup.find('div', class_='available-content')
        if not article_body:
             article_body = soup.find('article')
        
        if article_body:
            text = article_body.get_text(separator='\n') # Get all text
        else:
             # Fallback generic
             text = soup.get_text(separator='\n')
             
        # Cleanup
        lines = [line.strip() for line in text.split('\n') if len(line.strip()) > 30]
        return "\n".join(lines)
        
    except Exception as e:
        print(f"      Error parsing content from {url}: {e}")
        return None

def fetch_substack_feeds(targets, skip_domains=None):
    conn = get_db_connection()
    conn.autocommit = True
    cursor = conn.cursor()
    
    llm = LLMClient()
    SKIP_DOMAINS = skip_domains or []

    for target in targets:
        name = target.get("name")
        feed_url = target.get("url")
        note = target.get("note", "")
        
        # Check if target is enabled (default True)
        if target.get("enabled", True) is False:
            print(f"Skipping disabled target: {name}")
            continue
        
        print(f"\nFetching Substack: {name} ({note})")
        print(f"  Feed: {feed_url}")
        
        feed = feedparser.parse(feed_url)
        
        if not feed.entries:
            print("    No entries found (or parse error).")
            continue

        # Process entries
        print(f"    Total entries: {len(feed.entries)}")
        for entry in feed.entries:
            title = entry.title
            link = entry.link
            pub_date_str = entry.get("published")
            print(f"    Processing: {title}")
            print(f"      URL: {link}")
            
            # Date Parsing & Filter
            try:
                published_at = parsedate_to_datetime(pub_date_str)
                # Remove timezone for calculation if needed, or rely on timedelta
                if published_at.tzinfo:
                     now_aware = datetime.now().astimezone(published_at.tzinfo)
                     delta = now_aware - published_at
                else:
                     delta = datetime.now() - published_at

                # if delta.days > 14:
                #      print(f"    Skipping: Older than 14 days ({published_at})")
                #      continue

            except Exception as e:
                print(f"    Date warning: {e}")
                print(f"    Url: {link}") 
                continue

            content_summary = entry.get("summary", "")
            content_full = ""
            
            # Substack RSS often has "content" field with full HTML
            if "content" in entry:
                 content_full_list = [c.value for c in entry.content]
                 content_full = "\n".join(content_full_list)
            
            # Clean up HTML tags from RSS content
            if content_full:
                soup = BeautifulSoup(content_full, 'html.parser')
                text_content = soup.get_text(separator='\n')
            else:
                 # Fallback to description/summary
                 soup = BeautifulSoup(content_summary, 'html.parser')
                 text_content = soup.get_text(separator='\n')

            # If RSS content is suspiciously short, try fetching
            if len(text_content) < 500:
                print(f"    RSS content short ({len(text_content)} chars). Attempting web scrape...")
                web_content = fetch_content_from_url(link)
                if web_content and len(web_content) > len(text_content):
                    text_content = web_content
            
            if len(text_content) < 100:
                 print(f"    Skipping: Content too short. {link}")
                 log_error_url(link, f"Content too short (n={len(text_content)})")
                 continue

            # Deduplication
            url_hash = get_url_hash(link)
            cursor.execute("SELECT 1 FROM data WHERE hash = %s", (url_hash,))
            if cursor.fetchone():
                # print(f"    Skipping duplicate: {title}")
                continue
            
            # Paywall Check
            if any(domain in link for domain in SKIP_DOMAINS):
                print(f"    Marking as paywalled coverage: {title}")
                try:
                    # Insert "paywalled" record
                    metadata = {"rss_source": feed_url, "blog_name": name, "note": note}
                    cursor.execute("""
                        INSERT INTO data (source, title, keywords, summary, url, hash, paywalled, metadata, published_at)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """, (
                        "substack",
                        title,
                        [],
                        "", # summary is empty
                        link,
                        url_hash,
                        True, # paywalled
                        json.dumps(metadata),
                        published_at
                    ))
                    print(f"    Saved paywalled entry to DB.")
                except Exception as e:
                    print(f"    Error saving paywalled entry: {e}")
                continue
            
            # LLM Summarization
            print(f"      Published At: {published_at}")
            print(f"      Generating summary (text length={len(text_content)}) ...")
            try:
                # Add note regarding the blog's focus to context? Maybe not needed, LLM is smart.
                summary_data = llm.generate_summary(
                    text_content, 
                    model="gemma3:27b-it-qat", 
                    format="json",
                    summary_instruction="約 1000 字"
                )
                
                summary_text = summary_data.get("summary", "")
                keywords_list = summary_data.get("keywords", []) 

                print(f"      Summary: n={len(summary_text)} {summary_text}")

                # skip to write db if summary is empty
                if not summary_text:
                    log_error_url(link, f"Summary too short (n={len(summary_text)})")
                    continue
                
                # Insert DB
                metadata = {"rss_source": feed_url, "blog_name": name, "note": note}
                
                cursor.execute("""
                    INSERT INTO data (source, title, keywords, summary, url, hash, metadata, published_at)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """, (
                    "substack",
                    title,
                    keywords_list,
                    summary_text,
                    link,
                    url_hash,
                    json.dumps(metadata),
                    published_at
                ))
                print(f"      Saved to DB.")

            except Exception as e:
                print(f"      Error processing entry: {e}")
                continue

    cursor.close()
    conn.close()

if __name__ == "__main__":
    config = load_config()
    TARGETS = config.get("substack_targets", [])
    SKIP_DOMAINS = load_skip_domains()
    
    if not TARGETS:
        print("No substack_targets found in config.")
    else:
        fetch_substack_feeds(TARGETS, SKIP_DOMAINS)
