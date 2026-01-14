import os
import sys
import requests
import urllib3
import json
from bs4 import BeautifulSoup

# Add execution directory to path to import LLMClient
sys.path.append(os.path.join(os.path.dirname(__file__), '../execution'))
from llm_client import LLMClient

# Suppress InsecureRequestWarning
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

def get_content(url):
    # Use headers that mimics a real browser (copied from successful curl/browser)
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8',
        'Accept-Language': 'en-US,en;q=0.9',
        'Referer': 'https://www.google.com/'
    }
    try:
        print(f"Fetching URL: {url}")
        url = url.strip()
        
        session = requests.Session()
        session.headers.update(headers)
        session.verify = False
        
        # Verify=False to avoid some SSL fingerprinting issues occasionally
        response = session.get(url, timeout=15)
        
        # Debug: Print redirected URL if happened
        if response.history:
            print(f"Redirected to: {response.url}")
        response.raise_for_status()
        
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Heuristic extraction (similar to fetch_substack/google)
        # Try finding main article body
        article = soup.find('article')
        if not article:
             article = soup.find('div', class_='available-content')
        if not article:
             article = soup.find('div', id='content')
             
        if article:
            text = article.get_text(separator='\n')
        else:
            # Fallback to all p tags or body
            paragraphs = soup.find_all('p')
            text = "\n".join([p.get_text() for p in paragraphs if len(p.get_text()) > 50])
            
            if len(text) < 100:
                 # Last resort: body text lines
                 text = soup.get_text(separator='\n')
        
        # Cleanup
        lines = [line.strip() for line in text.split('\n') if len(line.strip()) > 30]
        cleaned_text = "\n".join(lines)
        
        print(f"Extracted content length: {len(cleaned_text)} chars")
        return cleaned_text
        
    except Exception as e:
        print(f"Error fetching/parsing: {e}")
        return None

def summarize_url():
    # URL to test (Direct Substack link to avoid redirect 429s)
    # url = "https://semianalysis.com/2025/09/10/another-giant-leap-the-rubin-cpx-specialized-accelerator-rack/"
    url = "https://newsletter.semianalysis.com/p/another-giant-leap-the-rubin-cpx-specialized-accelerator-rack"
    
    content = get_content(url)
    if not content:
        return

    print("Initializing LLM...")
    llm = LLMClient()
    
    print("Generating summary...")
    try:
        # Use simple summary or JSON? User just asked "print summary", simple text might be easier to read in console.
        # But our system usually output JSON. Let's do simple text for this test script so it's readable.
        summary = llm.generate_summary(content, model="gemma3:27b-it-qat")
        
        print("\n" + "="*50)
        print("SUMMARY")
        print("="*50)
        print(summary)
        print("="*50 + "\n")
        
    except Exception as e:
        print(f"LLM Error: {e}")

if __name__ == "__main__":
    summarize_url()
