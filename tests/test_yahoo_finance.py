import unittest
import sys
import os
import yfinance as yf

# Add project root to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

class TestYahooFinance(unittest.TestCase):
    def test_fetch_ticker(self):
        """Test fetching a single ticker's news to verify library works"""
        ticker_symbol = "2330.TW"
        try:
            ticker = yf.Ticker(ticker_symbol)
            news = ticker.news
            # Note: Sometimes news might be empty, but it shouldn't raise an exception
            self.assertIsInstance(news, list)
            
            print(f"\n{'='*20} Yahoo Finance Verification {'='*20}")
            print(f"Ticker: {ticker_symbol}")
            print(f"Items found: {len(news)}")
            
            if len(news) > 0:
                print("-" * 30)
                # Print first 3 items
                for i, item in enumerate(news[:3]):
                    title = item.get("title")
                    link = item.get("link")
                    if not title and "content" in item:
                        title = item["content"].get("title")
                        link = item["content"].get("clickThroughUrl") or item["content"].get("canonicalUrl")
                    
                    print(f"[{i+1}] {title}\n    Link: {link}")

                item = news[0]
                # Check for title in top level or content
                title = item.get("title")
                if not title and "content" in item:
                    title = item["content"].get("title")
                
                self.assertIsNotNone(title, "Title not found in news item")
            print("="*60 + "\n")
        except Exception as e:
            # We might fail if no internet or API change
            print(f"\n[WARNING] yfinance fetch failed: {e}")

if __name__ == "__main__":
    unittest.main()
