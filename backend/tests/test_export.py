import io
import unittest

import openpyxl

from app.analytics.profile import profile_dataframe
from app.ingestion.reader import read_csv_bytes
from app.services.export import build_excel


class Export(unittest.TestCase):
    def test_all_rows_exported_and_formulas_neutralised(self):
        lines = ["name,amount"] + [f"n{i},{i}" for i in range(5000)] + ["=cmd|calc,1", "@SUM(A1),2"]
        r = read_csv_bytes("\n".join(lines).encode())
        wb = openpyxl.load_workbook(io.BytesIO(build_excel(r.df, {"source_rows": r.source_rows, "valid_rows": r.valid_rows,
            "rejected_rows": r.rejected_rows, "rejected_samples": r.rejected_samples, "encoding": r.encoding,
            "delimiter": r.delimiter, "sheet": None}, profile_dataframe(r.df))))
        data = wb["Data"]
        self.assertEqual(data.max_row, 5003)  # header + every row
        values = [c.value for c in data["A"]]
        self.assertIn("'=cmd|calc", values)
        self.assertTrue(all(c.data_type != "f" for c in data["A"]))
        self.assertEqual(wb["Quality"]["B2"].value, 5002)
        self.assertEqual(wb.sheetnames, ["Data", "Quality", "Columns"])


if __name__ == "__main__":
    unittest.main()
