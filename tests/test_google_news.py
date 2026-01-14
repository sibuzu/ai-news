import feedparser
import googlenewsdecoder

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
            # Use new_decoderv1 as requested
            result = googlenewsdecoder.new_decoderv1(original_link)
            
            if result.get("status"):
                decoded_url = result.get("decoded_url")
                print(f"Decoded URL: {decoded_url}")
            else:
                print("Decoding Failed: Status is False")
                print(f"Result: {result}")
                
        except Exception as e:
            print(f"Error decoding: {e}")

if __name__ == "__main__":
    test_google_news_decoder()
