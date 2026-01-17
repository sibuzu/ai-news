import os
import requests
import json
from dotenv import load_dotenv

load_dotenv()

OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434")

class LLMClient:
    def __init__(self, host=None):
        self.host = host or OLLAMA_HOST
        self.base_url = f"{self.host}/api"
        # Increased context window as requested
        self.num_ctx = 8192 
        # Conservative chunk size (chars) to fit within context. 
        # Chinese chars are 1-2 tokens usually. Safe margin for 8k tokens is ~6k tokens.
        # 12000 chars is roughly safe for mixed heavy content, allowing space for prompt.
        self.chunk_size = 12000 

    def _chunk_text(self, text, size):
        """Simple chunking by character count (Legacy)."""
        return [text[i:i+size] for i in range(0, len(text), size)]

    def generate_summary(self, text, model="gemma3:27b-it-qat", format=None, summary_instruction=None):
        """
        Generate a summary for the given text. 
        Automatically uses Map-Reduce if text is too long.
        """
        if not text or len(text.strip()) == 0:
            return {"summary": "", "keywords": []} if format == "json" else ""

        # Recursive check/Map-Reduce
        if len(text) > self.chunk_size:
            print(f"Text too long ({len(text)} chars), applying Map-Reduce...")
            
            # Use new recursive chunking with overlap (e.g. 100 chars overlap)
            # chunk_size is self.chunk_size
            chunks = self._recursive_chunk_text(text, self.chunk_size, overlap=200)
            
            chunk_summaries = []
            
            for i, chunk in enumerate(chunks):
                print(f"  Processing chunk {i+1}/{len(chunks)}...")
                # Summarize the chunk (Map)
                summary = self._call_generate(chunk, model, is_partial=True)
                if isinstance(summary, dict): 
                    summary = summary.get("summary", "")
                if summary:
                    chunk_summaries.append(summary)
            
            # Combine summaries
            combined_text = "\n\n".join(chunk_summaries)
            print("  Reducing combined summaries...")
            # Final summary (Reduce)
            return self.generate_summary(combined_text, model, format=format, summary_instruction=summary_instruction)
        else:
            # Direct summary
            return self._call_generate(text, model, is_partial=False, format=format, summary_instruction=summary_instruction)

    def _call_generate(self, text, model, is_partial=False, format=None, summary_instruction=None):
        """Internal method to call Ollama content generation."""
        url = f"{self.base_url}/generate"
        
        length_desc = summary_instruction or "約 300 字"

        if is_partial:
            prompt = f"請將以下片段內容摘要重點，保留關鍵數據與資訊：\n\n{text}"
        else:
            if format == "json":
                prompt = f"""請閱讀以下內容，並回傳一個 JSON 物件，格式如下。 **YOU MUST STRICTLY FOLLOW THE FORMAT**：
{{
    "summary": "{length_desc}的繁體中文摘要",
    "keywords": ["關鍵字1", "關鍵字2", ...]
}}

內容：
{text}
"""
            else:
                prompt = f"請將以下內容摘要成{length_desc}的繁體中文摘要：\n\n{text}"
        
        payload = {
            "model": model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "num_ctx": self.num_ctx
            }
        }

        if format:
            payload["format"] = format
        
        try:
            response = requests.post(url, json=payload)
            response.raise_for_status()
            response_text = response.json().get("response", "")
            
            if format == "json":
                try:
                    data = json.loads(response_text)
                    summary_text = ""
                    for key in ["summary", "answer", "output", "response"]:
                        if val := data.get(key):
                            summary_text = val
                            break
                    keywords = data.get("keywords", [])
                    return {
                        "summary": summary_text,
                        "keywords": keywords,
                        "raw_json": data
                    }
                except json.JSONDecodeError:
                    print(f"Error decoding JSON from LLM: {response_text}...")
                    return {"summary": "", "keywords": []}
            else:
                return response_text

        except requests.exceptions.RequestException as e:
            print(f"Error calling Ollama generate: {e}")
            return None

    def _recursive_chunk_text(self, text, chunk_size, overlap):
        """
        Recursive chunking with overlap. 
        Tries to split by separators: \n\n, \n, 。(period), ，(comma), space, or just char.
        Simplified to 'Sliding Window' for reliability in this implementation.
        """
        text_len = len(text)
        if text_len <= chunk_size:
            return [text]
        
        chunks = []
        start = 0
        while start < text_len:
            end = min(start + chunk_size, text_len)
            
            # If we are not at end, try to find a natural break point (newline/period) within the last 10% of the window
            if end < text_len:
                lookback = int(chunk_size * 0.1)
                found_break = False
                for sep in ["\n", "。", "，"]:
                    r_index = text.rfind(sep, start, end)
                    if r_index != -1 and r_index > (end - lookback):
                        end = r_index + 1 # Include the separator
                        found_break = True
                        break
                if not found_break:
                    pass # Force cut
            
            chunks.append(text[start:end])
            
            # Advance start, backing up by overlap
            start = end - overlap
            if start >= end: # Prevent infinite loop
                start = end
        
        return chunks

    def embed_text(self, text, model="embeddinggemma:300m"):
        """
        Generate embeddings for the given text.
        """
        url = f"{self.base_url}/embeddings"
        
        # Retry logic
        for attempt in range(3):
            try:
                payload = {
                    "model": model,
                    "prompt": text
                }
                response = requests.post(url, json=payload, timeout=30)
                response.raise_for_status()
                return response.json().get("embedding", [])
            except requests.exceptions.RequestException as e:
                print(f"Error calling Ollama embeddings (Attempt {attempt+1}): {e}")
                if attempt == 2:
                    return None
        return None

if __name__ == "__main__":
    # Basic test
    client = LLMClient()
    print(f"Initialized LLMClient with host: {client.host}, context: {client.num_ctx}")
