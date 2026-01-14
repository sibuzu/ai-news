import requests
import urllib3

# Suppress InsecureRequestWarning
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

def test_fetch_ssl_url():
    url = "https://iknow.stpi.narl.org.tw/Post/Read.aspx?PostID=22689"
    url = "https://www.facebook.com/ctee.fans/posts/%E7%A4%BE%E8%AB%96-%E4%BA%BA%E5%B7%A5%E6%99%BA%E6%85%A7m%E5%9E%8B%E5%8C%96-%E5%8F%B0%E4%BC%81%E6%8A%80%E8%A1%93%E8%83%BD%E6%87%89%E7%94%A8%E5%9C%A8%E5%93%AA%E7%AB%8B%E6%B3%95%E9%99%A2%E6%97%A5%E5%89%8D%E4%B8%89%E8%AE%80%E9%80%9A%E9%81%8E%E4%BA%BA%E5%B7%A5%E6%99%BA%E6%85%A7%E5%9F%BA%E6%9C%AC%E6%B3%95%E6%98%8E%E5%AE%9A%E5%9C%8B%E7%A7%91%E6%9C%83%E7%82%BA%E4%B8%BB%E7%AE%A1%E6%A9%9F%E9%97%9C%E8%A1%8C%E6%94%BF%E9%99%A2%E6%88%90%E7%AB%8B%E5%9C%8B%E5%AE%B6ai%E6%88%B0%E7%95%A5%E5%A7%94%E5%93%A1%E6%9C%83%E4%B8%A6%E6%8F%90%E5%87%BA%E6%B0%B8%E7%BA%8C%E7%99%BC%E5%B1%95%E4%BA%BA%E9%A1%9E%E8%87%AA%E4%B8%BB%E9%9A%B1%E7%A7%81%E4%BF%9D%E8%AD%B7%E7%AD%89%E4%B8%83%E5%A4%A7%E5%8E%9F%E5%89%87/1302608825227859/"
    url = "https://www.microsoft.com/en-us/corporate-responsibility/topics/ai-economy-institute/reports/global-ai-adoption-2025/"
    print(f"Testing URL: {url}")

    # 1. Try default verify=True (Expected to fail)
    try:
        print("Attempting with verify=True...")
        requests.get(url, timeout=10)
        print("Success with verify=True (Unexpected)")
    except requests.exceptions.SSLError as e:
        print(f"Failed with verify=True as expected: {e}")
    except Exception as e:
        print(f"Failed with verify=True (Other error): {e}")

    try:
        print("Attempting with verify=False...")
        response = requests.get(url, verify=False, timeout=10)
        print(f"Success with verify=False: Status Code {response.status_code}")
        print(f"Content length: {len(response.text)}")
        
        with open("debug_content.html", "w", encoding="utf-8") as f:
            f.write(response.text)
        print("Saved content to debug_content.html")
        
    except Exception as e:
        print(f"Failed with verify=False: {e}")

if __name__ == "__main__":
    test_fetch_ssl_url()
