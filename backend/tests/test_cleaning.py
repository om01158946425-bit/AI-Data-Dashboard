import unittest

from app.analytics.cleaning import CleaningError, clean_dataframe
from app.analytics.profile import profile_dataframe
from app.ingestion.reader import read_csv_bytes

CSV = (b"name,city,salary\n"
       b"  Ann ,cairo,100\nBob,Cairo,200\nBob,Cairo,200\nCy,,300\nDee,alex,\nEve,alex,9000\nFay,alex,150\nGus,cairo,120\nHal,cairo,130\n")


def load():
    return read_csv_bytes(CSV).df


class Cleaning(unittest.TestCase):
    def test_original_is_never_modified(self):
        df = load()
        before = df.copy(deep=True)
        clean_dataframe(df, [{"op": "remove_duplicates"}, {"op": "trim"}])
        self.assertTrue(df.equals(before))  # reversible: cleaning works on a copy

    def test_trim_and_duplicates_and_case(self):
        out, log = clean_dataframe(load(), [{"op": "trim"}, {"op": "text_case", "column": "city", "case": "lower"}, {"op": "remove_duplicates"}])
        self.assertEqual(out["name"].iloc[0], "Ann")
        self.assertEqual(len(out), 8)  # one exact duplicate (Bob) removed
        self.assertEqual(sorted({v for v in out["city"] if v}), ["alex", "cairo"])
        self.assertEqual(log[0]["cells"], 1)
        self.assertEqual(log[2]["rows"], 1)

    def test_fill_and_drop_missing(self):
        out, log = clean_dataframe(load(), [{"op": "fill_missing", "column": "salary", "strategy": "median"}])
        self.assertEqual(log[0]["cells"], 1)
        self.assertEqual(profile_dataframe(out)["missing_cells"], 1)  # only the empty city is left
        vals = sorted(float(v) for v in out["salary"])
        self.assertEqual(len(vals), 9)
        out2, log2 = clean_dataframe(load(), [{"op": "drop_missing_rows", "columns": ["city", "salary"]}])
        self.assertEqual((len(out2), log2[0]["rows"]), (7, 2))
        out3, _ = clean_dataframe(load(), [{"op": "fill_missing", "column": "city", "strategy": "value", "value": "Unknown"}])
        self.assertIn("Unknown", out3["city"].tolist())
        out4, _ = clean_dataframe(load(), [{"op": "fill_missing", "column": "city", "strategy": "mode"}])
        self.assertEqual(out4["city"].isna().sum() + (out4["city"] == "").sum(), 0)

    def test_outliers_missing_values_are_kept(self):
        out, log = clean_dataframe(load(), [{"op": "remove_outliers", "column": "salary"}])
        self.assertEqual(log[0]["rows"], 1)  # the 9000
        self.assertNotIn("9000", out["salary"].tolist())
        self.assertIn("Dee", out["name"].tolist())  # row with missing salary is not an outlier

    def test_bad_recipes_are_rejected(self):
        for step in ({"op": "nope"}, {"op": "text_case", "column": "zzz", "case": "lower"}, {"op": "fill_missing", "column": "city", "strategy": "mean"},
                     {"op": "fill_missing", "column": "city", "strategy": "value"}, {"op": "drop_missing_rows"}, {"op": "remove_outliers", "column": "name"}):
            with self.assertRaises(CleaningError, msg=str(step)):
                clean_dataframe(load(), [step])


if __name__ == "__main__":
    unittest.main()
