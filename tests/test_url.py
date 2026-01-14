import requests
import urllib3

# Suppress InsecureRequestWarning
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

def test_fetch_ssl_url():
    url = "https://www.weforum.org/stories/2026/01/how-business-ai-can-return-humanity-s-most-precious-resource-time/"
    print(f"Testing URL: {url}")

    try:
        print("Attempting with verify=True...")
        response = requests.get(url, timeout=10)
        print(f"Success with verify=True: {response.status_code}")
        print(f"Content length: {len(response.text)}")
    except requests.exceptions.SSLError as e:
        print(f"Failed with verify=True as expected: {e}")
        
        # Retry with verify=False
        try:
            print("Attempting with verify=False...")
            response = requests.get(url, verify=False, timeout=10)
            print(f"Success with verify=False: Status Code {response.status_code}")
            print(f"Content length: {len(response.text)}")
            
            with open("debug_content.html", "w", encoding="utf-8") as f:
                f.write(response.text)
            print("Saved content to debug_content.html")
            
        except Exception as e2:
             print(f"Failed with verify=False: {e2}")

    except Exception as e:
        print(f"Failed with verify=True (Other error): {e}")

if __name__ == "__main__":
    test_fetch_ssl_url()
