import yfinance as yf
from datetime import datetime
import json
from bs4 import BeautifulSoup
import sys
import os

# Ensure the project root is in sys.path so 'execution' package can be found
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from execution.llm_client import LLMClient
from execution.fetch_common import (
    get_db_connection,
    get_url_hash,
    log_error_url,
    load_config,
    load_skip_domains,
    fetch_html
)

def fetch_content(url):
    """Fetch article content using fetch_common and BeautifulSoup."""
    html_content = fetch_html(url)
    if not html_content:
        return None
        
    try:
        soup = BeautifulSoup(html_content, 'html.parser')
        
        # Try to find the main article content. This is a heuristic.
        # Yahoo Finance often puts content in specific classes.
        # Fallback to all paragraph text if specific container not found.
        article_body = soup.find('div', class_='caas-body') # Common Yahoo container
        if not article_body:
             article_body = soup.find('div', class_='body') # Another common one
        
        if article_body:
            paragraphs = article_body.find_all('p')
            text = "\n".join([p.get_text() for p in paragraphs])
        else:
            # Fallback: get all p tags
            paragraphs = soup.find_all('p')
            text = "\n".join([p.get_text() for p in paragraphs])
            
        return text
    except Exception as e:
        print(f"Error parsing content from {url}: {e}")
        return None

def fetch_yahoo_news(tickers, skip_domains=None):
    conn = get_db_connection()
    conn.autocommit = True
    cursor = conn.cursor()
    
    llm = LLMClient()

    for ticker_symbol in tickers:
        print(f"Fetching news for {ticker_symbol}...")
        try:
            ticker = yf.Ticker(ticker_symbol)
            news = ticker.news
            
            for item in news:
                title = item.get("title")
                link = item.get("link")
                
                # yfinance news structure handling
                if not title and "content" in item:
                    content_data = item["content"]
                    title = content_data.get("title")
                    link = content_data.get("clickThroughUrl") or content_data.get("canonicalUrl")

                if not link:
                    continue

                # Handle dict link from yfinance (e.g. {'url': '...', ...})
                if isinstance(link, dict):
                    link = link.get('url')
                elif isinstance(link, str) and link.startswith("{") and "'url':" in link:
                    try:
                        # Fallback if it was already cast to string or came as stringified dict
                        import ast
                        link_dict = ast.literal_eval(link)
                        link = link_dict.get('url')
                    except:
                        pass
                
                if not link: 
                    continue
                    
                if title: title = str(title)
                link = str(link)
                
                # Deduplication check
                url_hash = get_url_hash(link)
                cursor.execute("SELECT 1 FROM data WHERE hash = %s", (url_hash,))
                if cursor.fetchone():
                    # print(f"Skipping duplicate: {title}")
                    continue

                print(f"Processing item: [{ticker_symbol}] {title}")


                # Extract published_at (Moved up)
                provider_publish_time = item.get("providerPublishTime")
                if provider_publish_time:
                    published_at = datetime.fromtimestamp(provider_publish_time)
                else:
                    # Fallback try to find pubDate in item or item['content']
                    pubDate = item.get("pubDate")
                    if not pubDate and "content" in item:
                         pubDate = item["content"].get("pubDate")

                    if pubDate:
                         try:
                             published_at = datetime.strptime(pubDate, "%Y-%m-%dT%H:%M:%SZ")
                         except ValueError:
                             # Try another common format or just fallback
                             try:
                                 published_at = datetime.strptime(pubDate, "%Y-%m-%d %H:%M:%S")
                             except:
                                 print(f"Warning: Failed to parse pubDate: {pubDate}. Using now().")
                                 published_at = datetime.now()
                    else:
                        # Final fallback
                        print("Warning: No date found. Using now().")
                        published_at = datetime.now()

                # Skip paywalled domains
                SKIP_DOMAINS = skip_domains or []
                if any(domain in link for domain in SKIP_DOMAINS):
                    print(f"  Skipping paywalled content: {link}")
                    try:
                        metadata = item.copy()
                        if "link" in metadata: del metadata["link"]
                        
                        cursor.execute("""
                            INSERT INTO data (source, title, keywords, summary, url, hash, paywalled, metadata, published_at)
                            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                        """, (
                            "yahoo_finance",
                            title,
                            [],
                            "", # summary is empty
                            link,
                            url_hash,
                            True, # Paywalled
                            json.dumps(metadata),
                            published_at
                        ))
                        print(f"  Saved paywalled entry to DB.")
                    except Exception as e:
                         print(f"  Error saving paywalled entry: {e}")
                    continue
                
                # Fetch Content
                content = fetch_content(link)
                if not content or len(content) < 100:
                    print(f"  Skipping: Content too short or empty. {link}")
                    log_error_url(link, f"Content too short/empty (n={len(content) if content else 0})")
                    continue

                # Generate Summary via LLM
                print("  Generating summary...")
                try:
                    summary_data = llm.generate_summary(content, model="gemma3:27b-it-qat", format="json")
                    
                    summary_text = summary_data.get("summary", "")
                    keywords = summary_data.get("keywords", [])
                    
                    # Generate Embedding
                    print("  Generating embedding...")
                    embedding_vector = llm.embed_text(f"Title: {title}\nContent: {content}", model="embeddinggemma:300m")

                    print(f"  URL: {link}")
                    print(f"  Summary: n={len(summary_text)} {summary_text}")
                    print(f"  Keywords: {keywords}")
                    print(f"  Published At: {published_at}")

                except Exception as e:
                    print(f"  Error during LLM generation: {e}")
                    continue

                # Insert into DB
                try:
                    metadata = item.copy()
                    if "link" in metadata: del metadata["link"] # Remove redundant link
                    
                    cursor.execute("""
                        INSERT INTO data (source, title, keywords, summary, url, hash, metadata, published_at, embedding)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """, (
                        "yahoo_finance",
                        title,
                        keywords,
                        summary_text,
                        link,
                        url_hash,
                        json.dumps(metadata),
                        published_at,
                        embedding_vector
                    ))
                    print(f"  Saved to DB.")
                except Exception as e:
                     print(f"  Error saving to DB: {e}")

        except Exception as e:
            print(f"Error processing ticker {ticker_symbol}: {e}")

    cursor.close()
    conn.close()

if __name__ == "__main__":
    CONFIG = load_config()
    TARGETS = CONFIG.get("yahoo_targets", [])
    SKIP_DOMAINS = load_skip_domains()
    
    if not TARGETS:
        print("No yahoo_targets found in config.")
    else:
        fetch_yahoo_news(TARGETS, SKIP_DOMAINS)
