"""Checks that the template's inline Lambda code is the code in lambda/index.py.

Run from the repo root:
    python3 -B -m unittest discover -s engineering/Faris-01-GRC-as-Code-Platform/tests -v
"""

import importlib.util
import pathlib
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parents[3]
FOLDER = REPO_ROOT / "engineering" / "Faris-01-GRC-as-Code-Platform"
GENERATOR = FOLDER / "tools" / "build_inline_code.py"
SOURCE = FOLDER / "lambda" / "index.py"
TEMPLATE = REPO_ROOT / "infrastructure" / "cloudformation" / "grc-platform.yaml"
INLINE_SIZE_LIMIT = 51200


def load_generator():
    spec = importlib.util.spec_from_file_location("build_inline_code", GENERATOR)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class InlineSyncTests(unittest.TestCase):
    def setUp(self):
        self.generator = load_generator()
        self.template_text = TEMPLATE.read_text(encoding="utf-8")
        self.source_text = SOURCE.read_text(encoding="utf-8")

    def test_inline_code_matches_source(self):
        self.assertEqual(self.generator.problems(self.template_text, self.source_text), [])

    def test_problems_reports_a_changed_source(self):
        changed = self.source_text.replace(
            "def handler(event, context):", "def handler(event, context):  # changed", 1
        )
        self.assertNotEqual(changed, self.source_text)
        self.assertEqual(len(self.generator.problems(self.template_text, changed)), 1)

    def test_template_is_under_inline_size_limit(self):
        self.assertLess(TEMPLATE.stat().st_size, INLINE_SIZE_LIMIT)


if __name__ == "__main__":
    unittest.main()
