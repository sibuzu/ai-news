
import time
import random
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError

def fetch_html_playwright(url, wait_time=5):
    """
    Fetch HTML content using Playwright to bypass anti-bot protections.
    Args:
        url (str): The URL to fetch.
        wait_time (int): Time to wait for dynamic content to load.
    Returns:
        str: The HTML content of the page, or None if failed.
    """
    print(f"    [Playwright] Starting fetch for: {url}")
    
    try:
        with sync_playwright() as p:
            # 1. Launch Browser
            browser = p.chromium.launch(
                headless=True,
                args=[
                    '--disable-blink-features=AutomationControlled',
                    '--no-sandbox',
                    '--disable-setuid-sandbox',
                    '--disable-http2'
                ]
            )
            
            # 2. Create Context
            context = browser.new_context(
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                viewport={'width': 1920, 'height': 1080},
                locale='en-US',
                timezone_id='America/New_York'
            )
            
            # 3. Add Init Script
            context.add_init_script("""
                Object.defineProperty(navigator, 'webdriver', {
                    get: () => undefined
                });
            """)
            
            page = context.new_page()
            
            # 4. Navigate
            print(f"    [Playwright] Navigating...")
            response = None
            try:
                # Use 'commit' to return as soon as server connection is made
                response = page.goto(url, timeout=30000, wait_until='commit')
            except PlaywrightTimeoutError:
                print(f"    [Playwright] Warning: Navigation (commit) timeout. Anti-bot likely.")
            
            # 5. Wait for content
            # Wait for DOM to actually populate
            try:
                page.wait_for_load_state('domcontentloaded', timeout=30000)
            except PlaywrightTimeoutError:
                 print(f"    [Playwright] Warning: DOM load timeout. Proceeding...")

            # Random sleep to behave like a human reading/loading
            sleep_time = random.uniform(wait_time, wait_time + 3)
            print(f"    [Playwright] Waiting {sleep_time:.2f}s...")
            time.sleep(sleep_time)
            
            # 6. Extract Content
            content = page.content()
            
            status = response.status if response else 0
            print(f"    [Playwright] Finished. Status: {status}, Length: {len(content)}")
            
            browser.close()
            
            if status >= 400:
                print(f"    [Playwright] Warning: HTTP Status {status}")
                if status == 403 or status == 401:
                    # Even with playwright we might get blocked, but often page content is the block message.
                    # We return content anyway because sometimes the block is a soft block or requires CAPTCHA (which we can't solve easily but might want to log)
                    # For now, if it's 403, it's likely still failed to bypass if we see the status code.
                    # But often 200 OK is returned with a "Challenge" page.
                    pass
                    
            return content

    except Exception as e:
        print(f"    [Playwright] Error: {e}")
        return None

if __name__ == "__main__":
    # Test
    test_url = "https://www.google.com"
    fetch_html_playwright(test_url)
