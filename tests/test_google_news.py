import unittest
import sys
import os
import requests
import xml.etree.ElementTree as ET
from urllib.parse import quote

# Add project root to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

class TestGoogleNews(unittest.TestCase):
    def test_rss_fetch(self):
        """Test fetching an RSS feed"""
        keyword = "台積電"
        encoded_keyword = quote(keyword)
        rss_url = f"https://news.google.com/rss/search?q={encoded_keyword}&hl=zh-TW&gl=TW&ceid=TW:zh-Hant"
        
        try:
            response = requests.get(rss_url, timeout=10)
            self.assertEqual(response.status_code, 200)
            
            # Check XML validity
            root = ET.fromstring(response.content)
            self.assertTrue(root.tag.endswith("rss") or root.tag == "rss")
            
            channel = root.find("channel")
            self.assertIsNotNone(channel)
            
            # Should have at least one item usually, but not guaranteed
            items = channel.findall("item")
            if len(items) > 0:
                title = items[0].find("title")
                self.assertIsNotNone(title)
        
        except requests.exceptions.RequestException as e:
            print(f"\n[WARNING] Google News fetch failed: {e}")

if __name__ == "__main__":
    unittest.main()
