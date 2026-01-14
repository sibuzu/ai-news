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
        """Simple chunking by character count."""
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
            chunks = self._chunk_text(text, self.chunk_size)
            chunk_summaries = []
            
            for i, chunk in enumerate(chunks):
                print(f"  Processing chunk {i+1}/{len(chunks)}...")
                # Summarize the chunk (Map) - Ignore formatting for intermediate chunks, we want text.
                summary = self._call_generate(chunk, model, is_partial=True)
                if isinstance(summary, dict): # Should not happen if format=None, but safety check
                    summary = summary.get("summary", "")
                if summary:
                    chunk_summaries.append(summary)
            
            # Combine summaries
            combined_text = "\n\n".join(chunk_summaries)
            print("  Reducing combined summaries...")
            # Final summary (Reduce) - Recurse with original format requirements
            return self.generate_summary(combined_text, model, format=format, summary_instruction=summary_instruction)
        else:
            # Direct summary
            return self._call_generate(text, model, is_partial=False, format=format, summary_instruction=summary_instruction)

    def _call_generate(self, text, model, is_partial=False, format=None, summary_instruction=None):
        """Internal method to call Ollama content generation."""
        url = f"{self.base_url}/generate"
        
        # Default instruction
        length_desc = summary_instruction or "約 300 字"

        if is_partial:
            prompt = f"請將以下片段內容摘要重點，保留關鍵數據與資訊：\n\n{text}"
        else:
            if format == "json":
                # Prompt tuning for JSON
                prompt = f"""請閱讀以下內容，並回傳一個 JSON 物件，格式如下。 **YOU MUST STRICTLY FOLLOW THE FORMAT**：
{{
    "summary": "{length_desc}的繁體中文摘要，重點在於投資、科技、AI 或加密貨幣等相關資訊",
    "keywords": ["關鍵字1", "關鍵字2", ...]
}}

內容：
{text}
"""
            else:
                prompt = f"請將以下內容摘要成{length_desc}的繁體中文摘要，重點在於投資、科技、AI 或加密貨幣等相關資訊：\n\n{text}"
        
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
                    
                    # Normalization logic
                    summary_text = ""
                    for key in ["summary", "answer", "output", "response"]:
                        if val := data.get(key):
                            summary_text = val
                            break
                    
                    # Ensure keywords exist
                    keywords = data.get("keywords", [])
                    
                    return {
                        "summary": summary_text,
                        "keywords": keywords,
                        "raw_json": data # Backup
                    }
                except json.JSONDecodeError:
                    print(f"Error decoding JSON from LLM: {response_text}...")
                    # Return empty structure or handle error
                    return {"summary": "", "keywords": []}
            else:
                return response_text

        except requests.exceptions.RequestException as e:
            print(f"Error calling Ollama generate: {e}")
            return None

    def embed_text(self, text, model="nomic-embed-text"):
        """
        Generate embeddings for the given text.
        """
        url = f"{self.base_url}/embeddings"
        
        payload = {
            "model": model,
            "prompt": text
        }
        
        try:
            response = requests.post(url, json=payload)
            response.raise_for_status()
            return response.json().get("embedding", [])
        except requests.exceptions.RequestException as e:
            print(f"Error calling Ollama embeddings: {e}")
            return None

if __name__ == "__main__":
    # Basic test
    client = LLMClient()
    print(f"Initialized LLMClient with host: {client.host}, context: {client.num_ctx}")
