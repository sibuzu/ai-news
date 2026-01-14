import sys
import os
import feedparser

# Add parent directory to path to import from execution
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from execution.fetch_common import try_local_decode_simple, resolve_redirect_safe

def test_google_news_decoder():
    # RSS Feed for "Taiwan"
    rss_url = "https://news.google.com/rss/search?q=台積電"
    
    print(f"Fetching RSS: {rss_url}")
    feed = feedparser.parse(rss_url)
    
    if not feed.entries:
        print("No entries found in RSS feed.")
        return

    # Process first 3 entries
    print(f"Total entries: {len(feed.entries)}")
    entries = feed.entries[:3]
    
    for i, entry in enumerate(entries, 1):
        print(f"\n--- News Item {i} ---")
        title = entry.title
        original_link = entry.link
        published = entry.get("published")
        
        print(f"Title: {title}")
        print(f"Published: {published}")
        print(f"Original Link: {original_link}")
        
        try:
            # 1. Try Local Decode (Simple)
            decoded_url = try_local_decode_simple(original_link)
            
            if decoded_url:
                print(f"Decoded URL (Local): {decoded_url}")
            else:
                print(f"Local Decoding Failed.")
                print("Attempting Safe Resolution (Remote Decoder with Sleep)...")
                resolved_url = resolve_redirect_safe(original_link)
                if resolved_url:
                     print(f"Resolved URL (Safe): {resolved_url}")
                else:
                     print("Safe Resolution Failed.")
                
        except Exception as e:
            print(f"Error decoding: {e}")

if __name__ == "__main__":
    test_google_news_decoder()

