import os
import subprocess
import sys
import re

INPUT_FILE = "url_error_fmt.txt"
OUTPUT_FILE = "url_test_all.txt"
TEST_SCRIPT = "tests/test_summary.py"

def parse_input_file(filepath):
    """
    Parses the url_error_fmt.txt file.
    Returns a list of tuples: (domain, url)
    """
    targets = []
    current_domain = None
    
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            lines = f.readlines()
            
        for line in lines:
            line = line.strip()
            if not line:
                continue
                
            # Heuristic: If it starts with http, it's a URL. 
            # If it doesn't and looks like a domain, it's a domain header.
            # Based on file format: 
            # domain.com
            #   - https://...
            
            if line.startswith("http"):
                # Case where URL is on its own line (unlikely based on fmt but handle it)
                url = line
                if current_domain:
                    targets.append((current_domain, url))
                else:
                    # Try to extract domain from URL if no header
                    pass 
            elif line.startswith("- http"):
                 # Standard format in file: "  - https://..."
                 url = line.lstrip("- ").strip()
                 if current_domain:
                     targets.append((current_domain, url))
            elif "." in line and " " not in line:
                # Likely a domain header
                current_domain = line
                
    except FileNotFoundError:
        print(f"Error: {filepath} not found.")
        sys.exit(1)
        
    return targets

def run_tests(targets):
    """
    Runs the test script for each target and writes output to file.
    """
    print(f"Found {len(targets)} URLs to test.")
    
    # Clear output file first
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        f.write(f"Test Run Results\n")
        f.write("=" * 60 + "\n\n")

    for i, (domain, url) in enumerate(targets):
        print(f"[{i+1}/{len(targets)}] Testing {domain} : {url}")
        
        # Prepare header
        header = f"=== Domain: {domain} ==\n"
        header += "------------------------------------\n"
        header += f"url={url}\n\n"
        
        footer = "\n------------------------------------\n\n"
        
        # Run command
        # python tests/test_summary.py -pw <url>
        cmd = [sys.executable, TEST_SCRIPT, "-pw", url]
        
        try:
            # Capture both stdout and stderr
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=120) # 2 mins max per url
            output = result.stdout + "\n" + result.stderr
        except subprocess.TimeoutExpired:
            output = "[TIMEOUT] The test script timed out after 120 seconds.\n"
        except Exception as e:
            output = f"[ERROR] Failed to run script: {e}\n"
            
        # Write to file immediately (append mode)
        with open(OUTPUT_FILE, 'a', encoding='utf-8') as f:
            f.write(header)
            f.write(output)
            f.write(footer)

if __name__ == "__main__":
    if not os.path.exists(INPUT_FILE):
        print(f"Input file {INPUT_FILE} does not exist.")
    else:
        targets = parse_input_file(INPUT_FILE)
        run_tests(targets)
        print(f"\nDone. Results saved to {OUTPUT_FILE}")
