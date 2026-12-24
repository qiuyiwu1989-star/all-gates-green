"""python3 test_gates.py: each repaired gate must fail on its fault and pass on clean input."""
import json, unittest
import demo
from example import toy_run as t
from gates import after as A, before as B


class T(unittest.TestCase):
    def test_before_misses_after_catches(self):
        for name, b, a in demo.ROWS:
            with self.subTest(name):
                self.assertFalse(b); self.assertTrue(a)

    def test_clean_input_passes(self):
        self.assertFalse(A.unsourced_numbers(t.REPORT[:1], A.allowed_numbers(t.ARTIFACTS)))
        self.assertLessEqual(A.template_share([r.split('T03')[1] for r in t.REASONS]), .30)
        self.assertFalse(A.forbidden_phrases(t.REPORT))
        self.assertFalse(A.novelty_searched({'T01': 'new principle'}, t.QUERIES, t.EXECUTED, t.CATEGORY))
        self.assertFalse(A.estimate_mismatches(t.SCRIPT, {**t.ESTIMATE, 'total_mm': 0.69}))

    def test_known_gap_hedged_numbers(self):
        """Still open: a hedge such as "about" exempts an invented number from the check."""
        self.assertFalse(A.unsourced_numbers(['刀片寿命约 370 小时。'], A.allowed_numbers(t.ARTIFACTS)))

    def test_known_gap_varied_opening(self):
        """Still open: if the text right after the prefix varies, the first four characters differ and the share stays low."""
        self.assertLessEqual(A.template_share([r.replace('T03', '') for r in t.REASONS]), .30)


if __name__ == '__main__':
    unittest.main()
