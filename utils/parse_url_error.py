import os
import sys
from urllib.parse import urlparse

# Add parent directory to path to allow importing if needed (though not strictly needed here)
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

INPUT_FILE = "url_error.txt"
OUTPUT_FILE = "url_error_fmt.txt"

def get_domain(url):
    """Extract domain from URL."""
    try:
        parsed = urlparse(url)
        # Use netloc (e.g., www.example.com)
        # To get strictly 'example.com', we might need tldextract, 
        # but for now standard hostname is likely sufficient as per user example 'stanford.edu' (which is a subdomain actually if it is from www?)
        # User example: fabricatedknowledge.com
        # - https://www.fabricatedknowledge.com...
        # So user wants the base domain if possible.
        
        hostname = parsed.netloc
        if not hostname:
            return "unknown"
            
        # simple heuristic for base domain: take last two parts
        # This is not perfect (e.g. co.uk) but avoids external dependencies like tldextract for this simple script
        # unless we want to install it.
        # Let's try to be smart about it or just return hostname if simpler.
        # User example showed 'stanford.edu' from 'news.stanford.edu' maybe? 
        # Actually user example:
        # fabricatedknowledge.com
        #  - https://www.fabricatedknowledge.com...
        # stanford.edu
        #  - https://news.stanford.edu...
        
        parts = hostname.split('.')
        if len(parts) > 2:
            # Check for common SLDs like co.uk, com.tw
            if parts[-2] in ['co', 'com', 'org', 'net', 'edu', 'gov'] and len(parts[-1]) == 2:
                 return '.'.join(parts[-3:])
            return '.'.join(parts[-2:])
        return hostname
    except:
        return "unknown"

def parse_url_errors():
    if not os.path.exists(INPUT_FILE):
        print(f"File not found: {INPUT_FILE}")
        return

    domain_map = {}

    with open(INPUT_FILE, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            
            # Format: Timestamp - Reason - URL
            # Split by " - " taking the last part as URL
            parts = line.split(" - ")
            if len(parts) < 3:
                continue
            
            url = parts[-1].strip()
            if not url.startswith("http"):
                # Maybe reason contained " - " and split went wrong, try to find http
                # fallback
                if "http" in line:
                    url = line[line.find("http"):]
                else:
                    continue

            domain = get_domain(url)
            
            if domain not in domain_map:
                domain_map[domain] = set() # Use set to deduplicate URLs for the same error? 
                                          # User didn't say to dedup, but generally good.
                                          # Re-reading: "output ... as ... list". 
                                          # I will just keep list to be safe, or set to avoid 100x same error.
                                          # Given it's an error log, deduplication seems desired.
            
            domain_map[domain].add(url)

    # Sort domains
    sorted_domains = sorted(domain_map.keys())

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        for domain in sorted_domains:
            f.write(f"{domain}\n")
            # Sort URLs for consistency
            for url in sorted(domain_map[domain]):
                f.write(f"  - {url}\n")
            f.write("\n")
            
    print(f"Processed {len(sorted_domains)} domains. Output written to {OUTPUT_FILE}")

if __name__ == "__main__":
    parse_url_errors()
