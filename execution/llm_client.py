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

    def generate_summary(self, text, model="gemma3:27b-it-qat"):
        """
        Generate a summary for the given text using the specified model.
        """
        url = f"{self.base_url}/generate"
        # Prompt designed for Traditional Chinese summary
        prompt = f"請將以下內容摘要成約 300 字的繁體中文摘要，重點在於投資、科技、AI 或加密貨幣等相關資訊：\n\n{text}"
        
        payload = {
            "model": model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "num_ctx": 4096 # Ensure enough context window
            }
        }
        
        try:
            response = requests.post(url, json=payload)
            response.raise_for_status()
            return response.json().get("response", "")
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
    print(f"Initialized LLMClient with host: {client.host}")
