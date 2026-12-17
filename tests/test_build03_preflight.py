import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
class TestBuild03Preflight(unittest.TestCase):
    def test_runner_uses_project_or_home_venv(self):
        text=(ROOT/'run_build03_windows.ps1').read_text(encoding='utf-8')
        self.assertIn("'.venv\\Scripts\\python.exe'", text)
        self.assertIn("$HOME '.venv\\Scripts\\python.exe'", text)
    def test_no_implicit_model_spend(self):
        text=(ROOT/'run_build03_windows.ps1').read_text(encoding='utf-8')
        self.assertIn('if ($RunAgent)',text)
        self.assertIn('NOT_RUN',text)
    def test_business_read_only_tools(self):
        script=(ROOT/'agent_receipt.py').read_text(encoding='utf-8')
        self.assertIn('get_catalog',script)
        self.assertIn('parse_customer_message',script)
        self.assertNotIn('merchant_approve_and_reserve',script)
        self.assertNotIn('mock_payment_callback',script)
    def test_no_real_payment_claim(self):
        self.assertIn('SIMULATED_ONLY',(ROOT/'dealpilot.py').read_text(encoding='utf-8'))
