import json
import unittest

from app.analytics.filters import apply_filters
from app.analytics.profile import profile_dataframe
from app.dashboard.generator import generate_column_dashboards, generate_dashboard
from app.ingestion.reader import read_csv_bytes


def sample():
    rows = ["employee,dept,salary,joined,note"]
    for i in range(60):
        rows.append(f"E{i},{['HR', 'IT'][i % 2]},{1000 + i},2024-{i % 12 + 1:02d}-10,")
    df = read_csv_bytes("\n".join(rows).encode()).df
    prof = profile_dataframe(df)
    return df, {c["name"]: c["type"] for c in prof["columns"]}, prof


class Filters(unittest.TestCase):
    def test_category_numeric_date(self):
        df, types, prof = sample()
        hr = apply_filters(df, types, [{"column": "dept", "values": ["HR"]}])
        self.assertEqual(len(hr), 30)
        rng = apply_filters(df, types, [{"column": "salary", "min": 1010, "max": 1019}])
        self.assertEqual(len(rng), 10)
        mar = apply_filters(df, types, [{"column": "joined", "date_from": "2024-03-01", "date_to": "2024-03-31"}])
        self.assertEqual(len(mar), sum(1 for i in range(60) if i % 12 == 2))
        both = apply_filters(df, types, [{"column": "dept", "values": ["IT"]}, {"column": "salary", "min": 1050}])
        self.assertEqual(len(both), len([i for i in range(60) if i % 2 == 1 and 1000 + i >= 1050]))
        self.assertEqual(len(apply_filters(df, types, [])), 60)

    def test_filtered_dashboard_numbers_and_edge_cases(self):
        df, types, prof = sample()
        sub = apply_filters(df, types, [{"column": "dept", "values": ["HR"]}])
        p = profile_dataframe(sub, types)
        w = generate_dashboard(sub, p)
        kpi = next(x for x in w if x["id"] == "kpi-salary")
        self.assertEqual(kpi["value"], sum(1000 + i for i in range(60) if i % 2 == 0))  # independent expected value
        cd = generate_column_dashboards(sub, p)
        self.assertEqual(len(cd), len(df.columns))
        json.dumps([w, cd], default=str)
        # a single matching row and a column that is empty in the subset must not crash
        one = apply_filters(df, types, [{"column": "employee", "values": ["E5"]}])
        p1 = profile_dataframe(one, types)
        generate_dashboard(one, p1)
        generate_column_dashboards(one, p1)
        self.assertEqual(len(apply_filters(df, types, [{"column": "dept", "values": ["nope"]}])), 0)

    def test_values_offered_for_filter_ui(self):
        _, _, prof = sample()
        dept = next(c for c in prof["columns"] if c["name"] == "dept")
        self.assertEqual(dept["values"], ["HR", "IT"])


if __name__ == "__main__":
    unittest.main()
