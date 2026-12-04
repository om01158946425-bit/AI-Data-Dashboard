import io
import json
import unittest

import numpy as np
import openpyxl
import pandas as pd

from app.analytics.profile import profile_dataframe
from app.dashboard.generator import generate_column_dashboards, generate_dashboard
from app.ingestion.reader import read_csv_bytes, read_excel_bytes, read_file


def make_csv(n, sep=","):
    rng = np.random.default_rng(1)
    lines = [sep.join(["order_id", "region", "revenue", "date"])]
    total = 0
    for i in range(n):
        rev = int(rng.integers(10, 1000))
        total += rev
        lines.append(sep.join([str(i + 1), ["North", "South", "East"][i % 3], str(rev), f"2025-{i % 12 + 1:02d}-15"]))
    return ("\n".join(lines) + "\n").encode(), total


class Ingestion(unittest.TestCase):
    def test_no_rows_lost_at_all_sizes(self):
        for n in (10, 1000, 10000, 100000):
            data, total = make_csv(n)
            r = read_csv_bytes(data)
            self.assertEqual((r.source_rows, r.valid_rows, r.rejected_rows), (n, n, 0))
            self.assertEqual(len(r.df), n)
            prof = profile_dataframe(r.df)
            rev = next(c for c in prof["columns"] if c["name"] == "revenue")
            self.assertEqual(rev["sum"], total)  # independent expected value

    def test_rejected_rows_are_counted(self):
        data = b"a,b\n1,2\n\n3,4\n5,6,7\n8,9\n"
        r = read_csv_bytes(data)
        self.assertEqual((r.source_rows, r.valid_rows, r.rejected_rows), (5, 3, 2))
        self.assertEqual(r.valid_rows + r.rejected_rows, r.source_rows)
        self.assertEqual({s["reason"] for s in r.rejected_samples}, {"empty_row", "too_many_fields"})

    def test_semicolon_and_arabic_cp1256(self):
        raw = "الاسم;الراتب\nأحمد;100\nمريم;200\n".encode("cp1256")
        r = read_csv_bytes(raw)
        self.assertEqual(r.delimiter, ";")
        self.assertEqual(r.encoding, "cp1256")
        self.assertEqual(list(r.df.columns), ["الاسم", "الراتب"])
        self.assertEqual(r.df["الاسم"].tolist(), ["أحمد", "مريم"])

    def test_excel_sheets_and_empty_rows(self):
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Sales"
        ws.append(["item", "qty"]); ws.append(["a", 2]); ws.append([None, None]); ws.append(["b", 3])
        wb.create_sheet("Other").append(["x"])
        buf = io.BytesIO(); wb.save(buf)
        r = read_excel_bytes(buf.getvalue())
        self.assertEqual(r.sheets, ["Sales", "Other"])
        self.assertEqual((r.source_rows, r.valid_rows, r.rejected_rows), (3, 2, 1))
        self.assertEqual(read_excel_bytes(buf.getvalue(), "Other").sheet, "Other")

    def test_unsupported_type(self):
        with self.assertRaises(ValueError):
            read_file("x.exe", b"")


class Analytics(unittest.TestCase):
    def test_types_missing_duplicates(self):
        csv = b"id,name,salary,joined,active\n1,Ann,100,2024-01-05,yes\n2,Bob,,2024-02-10,no\n2,Bob,,2024-02-10,no\n3,Cy,300,2024-03-01,yes\n"
        p = profile_dataframe(read_csv_bytes(csv).df)
        t = {c["name"]: c["type"] for c in p["columns"]}
        self.assertEqual((t["salary"], t["joined"], t["active"]), ("numeric", "date", "boolean"))
        self.assertEqual(p["duplicates"], 1)
        sal = next(c for c in p["columns"] if c["name"] == "salary")
        self.assertEqual((sal["missing"], sal["count"], sal["sum"], sal["median"]), (2, 2, 400, 200))
        json.dumps(p)  # must be JSON-serialisable

    def test_dashboard_matches_data_not_a_sales_template(self):
        csv = b"employee,department,salary,joined\n" + "\n".join(
            f"E{i},{['HR', 'IT'][i % 2]},{1000 + i},2024-{i % 12 + 1:02d}-01" for i in range(60)).encode()
        df = read_csv_bytes(csv).df
        p = profile_dataframe(df)
        w = generate_dashboard(df, p)
        titles = " ".join(x["title"] for x in w)
        self.assertIn("salary", titles)
        self.assertNotIn("revenue", titles.lower())
        bar = next(x for x in w if x["id"] == "bar")
        self.assertEqual(sum(d["y"] for d in bar["data"]), sum(1000 + i for i in range(60)))
        json.dumps(w, default=str)


class ColumnDashboards(unittest.TestCase):
    def test_one_dashboard_per_column_with_correct_numbers(self):
        rows = ["employee,dept,salary,joined,active"]
        for i in range(30):
            rows.append(f"E{i},{['HR', 'IT', 'Ops'][i % 3]},{1000 + i},2024-{i % 12 + 1:02d}-01,{'yes' if i % 2 else 'no'}")
        rows.append("E30,,,,")  # one row with missing values
        df = read_csv_bytes("\n".join(rows).encode()).df
        p = profile_dataframe(df)
        cd = generate_column_dashboards(df, p)
        self.assertEqual([d["column"] for d in cd], list(df.columns))  # 5 columns -> 5 dashboards
        by = {d["column"]: d for d in cd}
        sal = {w["source"]["agg"]: w for w in by["salary"]["widgets"] if w["type"] == "kpi"}
        self.assertEqual(sal["sum"]["value"], sum(1000 + i for i in range(30)))
        self.assertEqual(sal["missing"]["value"], 1)
        dept_bar = next(w for w in by["dept"]["widgets"] if w["id"] == "dept-bar")
        self.assertEqual(sum(d["y"] for d in dept_bar["data"]), 30)  # only non-empty dept values
        self.assertEqual(dept_bar["excluded_rows"], 1)
        self.assertTrue(any(w["type"] == "donut" for w in by["active"]["widgets"]))
        json.dumps(cd, default=str)


if __name__ == "__main__":
    unittest.main()
