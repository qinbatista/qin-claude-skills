import importlib.util
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "code-skill" / "scripts"))
from hidden_process import hidden_process_options

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "generate_test_pdf_report.py"


class PdfReportDependencyTests(unittest.TestCase):
    @unittest.skipIf(importlib.util.find_spec("PIL") and importlib.util.find_spec("reportlab"), "PDF libraries are installed")
    def test_missing_libraries_stop_with_an_install_hint_before_reading_input(self):
        result = subprocess.run([sys.executable, "-B", str(SCRIPT), "--input", "absent.json", "--output", "absent.pdf"], capture_output=True, text=True, timeout=30, **hidden_process_options())
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")
        self.assertIn("Missing Python modules for PDF reports", result.stderr)
        self.assertIn("pip install --user", result.stderr)


if __name__ == "__main__":
    unittest.main()
