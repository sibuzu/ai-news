import unittest
import sys
import os

# Add project root to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from execution.llm_client import LLMClient

class TestLLMLong(unittest.TestCase):
    def setUp(self):
        self.client = LLMClient()
        # Create a text longer than the chunk size (12000 chars)
        # 13000 chars
        self.long_text = "This is a repeated sentence to simulate a long document about AI and Finance. " * 200 
        self.long_text += " [END OF DOCUMENT]"

    def test_map_reduce_summary(self):
        """Test Map-Reduce logic with long text"""
        print(f"\n{'='*20} LLM LONG TEXT TEST {'='*20}")
        print(f"Input Text Length: {len(self.long_text)} chars")
        print(f"Chunk Size Config: {self.client.chunk_size}")

        try:
            # We assume Ollama is running. 
            # This test might be slow.
            summary = self.client.generate_summary(self.long_text, model="gemma3:27b-it-qat") 
            
            if summary is None:
                print("\n[WARNING] LLM Generation failed.")
            else:
                print(f"Generated Summary Length: {len(summary)}")
                print(f"Summary Preview: {summary[:100]}...")
            
            self.assertIsNotNone(summary)
            # Ensure it actually produced something
            self.assertTrue(len(summary) > 0)
            
            print(f"{'='*50}\n")
                
        except Exception as e:
            self.fail(f"LLM long text generation raised exception: {e}")

if __name__ == '__main__':
    unittest.main()
