import unittest

from app.analytics.profile import profile_dataframe
from app.analytics.rows import query_rows
from app.ingestion.reader import read_csv_bytes


def sample():
    rows = ["name,dept,salary,joined"] + [f"emp{i:02d},{['HR', 'IT'][i % 2]},{1000 + i},2024-{i % 12 + 1:02d}-05" for i in range(50)]
    rows.append("ghost,,,")  # a row with missing values
    df = read_csv_bytes("\n".join(rows).encode()).df
    return df, {c["name"]: c["type"] for c in profile_dataframe(df)["columns"]}


class Rows(unittest.TestCase):
    def test_pagination_covers_every_row_once(self):
        df, types = sample()
        seen = []
        for page in range(1, 4):
            r = query_rows(df, types, [], page=page, page_size=20)
            self.assertEqual(r["total"], 51)
            seen += [row[0] for row in r["rows"]]
        self.assertEqual(len(seen), 51)
        self.assertEqual(len(set(seen)), 51)  # nothing lost or repeated
        self.assertEqual(query_rows(df, types, [], page=4, page_size=20)["rows"], [])

    def test_numbers_sort_as_numbers_and_missing_goes_last(self):
        df, types = sample()
        r = query_rows(df, types, [], sort_by="salary", desc=True, page_size=3)
        self.assertEqual([row[2] for row in r["rows"]], ["1049", "1048", "1047"])  # not text order
        last = query_rows(df, types, [], sort_by="salary", page=1, page_size=100)["rows"][-1]
        self.assertEqual(last[0], "ghost")

    def test_search_and_filters_combine(self):
        df, types = sample()
        self.assertEqual(query_rows(df, types, [], search="EMP1")["total"], 10)  # emp10..emp19, case-insensitive
        both = query_rows(df, types, [{"column": "dept", "values": ["HR"]}], search="emp1")
        self.assertEqual(both["total"], 5)
        self.assertEqual(query_rows(df, types, [], search="none")["total"], 0)  # missing cells are not the text "None"
        with self.assertRaises(ValueError):
            query_rows(df, types, [], sort_by="nope")


if __name__ == "__main__":
    unittest.main()
