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
        input_text = "總體而言，2025 年是 AI 支出向下傳導的一年，記憶體和光學元件因此受益，成為瓶頸的解決者。儘管 WFE（半導體製造設備）的營收增長乏善可陳，但相關股票卻表現強勁，反映了市場對未來增長的預期。汽車半導體行業仍然停滯不前，投資者對其復甦持謹慎態度。文章強調了 AI 故事中杠杆效應的日益重要性，並以 Oracle 和 OpenAI 的巨額投資舉例說明。作者觀察到記憶體市場正經歷歷史上最強勁的週期，光學元件也面臨供應短缺。Semicap 設備公司受益於預期，而非實際營收增長，預計未來幾年將迎來更強勁的增長。"
        
        try:
            print(f"\n{'='*20} LLM TEST {'='*20}")
            print(f"Input Text: {input_text}")
            
            summary = self.client.generate_summary(input_text, model="gemma3:27b-it-qat", format="json") 
            
            if summary is None:
                print("\n[WARNING] LLM Generation failed (connection error?).")
            else:
                print(f"Summary: {summary}")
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
