import os
import sys
import requests
import urllib3
import json
from bs4 import BeautifulSoup

# Add execution directory to path to import LLMClient
sys.path.append(os.path.join(os.path.dirname(__file__), '../execution'))
from llm_client import LLMClient
from fetch_common import fetch_html

# Suppress InsecureRequestWarning
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

def get_content(url):
    print(f"Fetching URL: {url}")
    url = url.strip()
    
    # Use shared fetcher
    html_content = fetch_html(url)
    if not html_content:
        print("Failed to fetch content (fetch_html returned None).")
        return None
        
    try:
        soup = BeautifulSoup(html_content, 'html.parser')
        
        # Heuristic extraction (similar to fetch_substack/google)
        # Try finding main article body
        # Robust Extraction Strategy: Check multiple candidates and pick the longest one
        candidates = []
        
        # 1. Semantic Article
        candidates.append(soup.find('article'))
        
        # 2. Known Platform Classes
        candidates.append(soup.find('div', class_='foolcom-grid-content-sidebar')) # Motley Fool
        candidates.append(soup.find('div', class_='article-body'))
        candidates.append(soup.find('div', class_='available-content')) # Substack
        
        # 3. Generic IDs
        candidates.append(soup.find('div', id='content-page')) # Motley Fool wrapper
        candidates.append(soup.find('div', id='content'))
        
        best_element = None
        max_len = 0
        
        for cand in candidates:
            if not cand: continue
            # Basic cleanup to estimate length
            text_len = len(cand.get_text(strip=True))
            if text_len > max_len:
                max_len = text_len
                best_element = cand
                
        article = best_element
             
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
        print(f"Error parsing: {e}")
        return None

def summarize_url():
    # Check for CLI argument
    if len(sys.argv) > 1:
        url = sys.argv[1]
    else:
        # Default URL (fallback)
        url = "https://newsletter.semianalysis.com/p/another-giant-leap-the-rubin-cpx-specialized-accelerator-rack"
    
    content = get_content(url)
    if not content:
        print("Failed to fetch content.")
        return

    print(f"Content: n={len(content)}, content={content}")
    
    print("Initializing LLM...")
    llm = LLMClient()
    
    print("Generating summary...")
    try:
        # Use simple summary or JSON? User just asked "print summary", simple text might be easier to read in console.
        # But our system usually output JSON. Let's do simple text for this test script so it's readable.
        summary = llm.generate_summary(content, model="gemma3:27b-it-qat")
        
        print("\n" + "="*50)
        print(f"SUMMARY (n={len(summary)})")
        print("="*50)
        print(summary)
        print("="*50 + "\n")
        
    except Exception as e:
        print(f"LLM Error: {e}")

if __name__ == "__main__":
    summarize_url()
