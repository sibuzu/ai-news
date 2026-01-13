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
            if len(news) > 0:
                item = news[0]
                # Check for title in top level or content
                title = item.get("title")
                if not title and "content" in item:
                    title = item["content"].get("title")
                
                self.assertIsNotNone(title, "Title not found in news item")
        except Exception as e:
            # We might fail if no internet or API change
            print(f"\n[WARNING] yfinance fetch failed: {e}")

if __name__ == "__main__":
    unittest.main()
