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
        input_text = "你是什麼模型? 什麼版本?"
        
        try:
            print(f"\n{'='*20} LLM TEST {'='*20}")
            print(f"Input Text: {input_text}")
            
            summary = self.client.generate_summary(input_text, model="gemma3:27b-it-qat") 
            
            if summary is None:
                print("\n[WARNING] LLM Generation failed (connection error?).")
            else:
                print(f"Generated Summary: {summary}")
            print(f"{'='*50}\n")
                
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
