import unittest

from app.analytics.profile import profile_dataframe
from app.dashboard.generator import generate_dashboard
from app.ingestion.reader import read_csv_bytes
from app.services.report import build_report


class Report(unittest.TestCase):
    def make(self, lang="en", name="<b>x</b>.csv"):
        rows = ["<script>alert(1)</script>,dept,salary,joined"] + [f"u{i},{['HR', 'IT'][i % 2]},{1000 + i},2024-{i % 12 + 1:02d}-01" for i in range(40)]
        r = read_csv_bytes("\n".join(rows).encode())
        p = profile_dataframe(r.df)
        ing = {"rejected_rows": 0, "source_rows": 40, "valid_rows": 40}
        return build_report(name, ing, p, generate_dashboard(r.df, p), lang), p

    def test_numbers_and_escaping(self):
        html, p = self.make()
        total = sum(1000 + i for i in range(40))
        self.assertIn(f"{total:,}", html)  # sum computed independently
        self.assertNotIn("<script>alert(1)</script>", html)  # column name is escaped
        self.assertNotIn("<b>x</b>", html)  # file name is escaped
        self.assertIn("&lt;script&gt;", html)
        self.assertIn('dir="ltr"', html)

    def test_arabic_is_rtl(self):
        html, _ = self.make("ar")
        self.assertIn('dir="rtl"', html)
        self.assertIn("تقرير البيانات", html)

    def test_cleaning_section(self):
        _, p = self.make()
        html = build_report("f.csv", {"rejected_rows": 0}, p, [], "en", {"rows_before": 50, "rows_after": 40, "log": [{"op": "remove_duplicates", "rows": 10, "column": None}]})
        self.assertIn("Removed duplicate rows: 10", html)


if __name__ == "__main__":
    unittest.main()
