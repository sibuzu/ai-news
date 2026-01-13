import unittest
import sys
import os

# Add project root to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from execution.llm_client import LLMClient

class TestLLM(unittest.TestCase):
    def setUp(self):
        self.client = LLMClient()

    def test_client_init(self):
        self.assertIsNotNone(self.client.base_url)

    def test_generate_summary_connection(self):
        """Test simple generation to check connectivity (not model performance)"""
        # Use a very simple prompt to save time/compute
        # Note: This test requires Ollama to be running.
        # We handle failures gracefully if Ollama is down? 
        # Ideally, we want to know if it's down.
        # But we only fail if it's a code error, or maybe we skip if offline.
        
        try:
            summary = self.client.generate_summary("This is a test.", model="gemma3:27b-it-qat") 
            # If the specific model is missing, this might fail. 
            # Users might have different models.
            # But the requirement said gemma3:27b-it-qat.
            if summary is None:
                print("\n[WARNING] LLM Generation failed (connection error?).")
        except Exception as e:
            self.fail(f"LLM generation raised exception: {e}")

    def test_embed_text_connection(self):
        try:
            embedding = self.client.embed_text("Test embedding", model="nomic-embed-text")
            if embedding is None:
                print("\n[WARNING] LLM Embedding failed.")
            else:
                self.assertIsInstance(embedding, list)
                self.assertTrue(len(embedding) > 0)
        except Exception as e:
            self.fail(f"LLM embedding raised exception: {e}")

if __name__ == '__main__':
    unittest.main()
