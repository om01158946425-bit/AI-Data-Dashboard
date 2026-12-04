try:
    from . import _env  # noqa: F401  (python -m unittest tests.test_x)
except ImportError:
    import _env  # noqa: F401  (python -m unittest discover -s tests)

import unittest

from fastapi.testclient import TestClient

from app.main import app

CSV = b"employee,dept,salary\nA,HR,100\nB,IT,200\nC,HR,300\n"


class Api(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._cm = TestClient(app)
        cls.c = cls._cm.__enter__()  # runs startup: creates tables

    @classmethod
    def tearDownClass(cls):
        cls._cm.__exit__(None, None, None)

    def register(self, email, plan=None):
        r = self.c.post("/api/auth/register", json={"email": email, "password": "password123"})
        self.assertEqual(r.status_code, 201, r.text)
        if plan:
            self.set_plan(email, plan)
        return {"Authorization": "Bearer " + r.json()["token"]}

    def set_plan(self, email, plan):
        r = self.c.post("/api/auth/register", json={"email": "admin@example.com", "password": "password123"})
        if r.status_code != 201:
            r = self.c.post("/api/auth/login", json={"email": "admin@example.com", "password": "password123"})
        h = {"Authorization": "Bearer " + r.json()["token"]}
        self.assertEqual(self.c.put("/api/admin/plan", json={"email": email, "plan": plan}, headers=h).status_code, 200)
        return h

    def test_auth_flow(self):
        h = self.register("a@example.com")
        self.assertEqual(self.c.get("/api/auth/me", headers=h).json()["email"], "a@example.com")
        self.assertEqual(self.c.post("/api/auth/register", json={"email": "A@example.com", "password": "password123"}).status_code, 409)
        self.assertEqual(self.c.post("/api/auth/login", json={"email": "a@example.com", "password": "password123"}).status_code, 200)
        self.assertEqual(self.c.post("/api/auth/login", json={"email": "a@example.com", "password": "nope"}).status_code, 401)
        self.assertEqual(self.c.post("/api/auth/login", json={"email": "zz@example.com", "password": "nope"}).status_code, 401)
        self.assertEqual(self.c.post("/api/auth/register", json={"email": "bad", "password": "password123"}).status_code, 422)
        self.assertEqual(self.c.post("/api/auth/register", json={"email": "s@example.com", "password": "short"}).status_code, 422)
        self.assertEqual(self.c.get("/api/auth/me").status_code, 401)

    def test_project_dataset_flow_and_isolation(self):
        a, b = self.register("owner@example.com"), self.register("other@example.com")
        pid = self.c.post("/api/projects", json={"name": "Sales"}, headers=a).json()["id"]
        up = self.c.post(f"/api/projects/{pid}/datasets", headers=a, files={"file": ("../../evil.csv", CSV)})
        self.assertEqual(up.status_code, 201, up.text)
        body = up.json()
        self.assertEqual(body["filename"], "evil.csv")  # path stripped
        self.assertEqual(body["ingest"]["valid_rows"], 3)
        self.assertEqual(len(body["column_dashboards"]), 3)
        did = body["id"]
        self.assertEqual(self.c.get(f"/api/datasets/{did}", headers=a).json()["profile"]["rows"], 3)
        self.assertEqual(self.c.put(f"/api/datasets/{did}/theme", json={"theme": "purple"}, headers=a).status_code, 200)
        self.assertEqual(self.c.get(f"/api/datasets/{did}", headers=a).json()["theme"], "purple")
        self.assertEqual(self.c.put(f"/api/datasets/{did}/theme", json={"theme": "x"}, headers=a).status_code, 422)
        # another user must not see or touch it
        self.assertEqual(self.c.get(f"/api/datasets/{did}", headers=b).status_code, 404)
        self.assertEqual(self.c.get(f"/api/projects/{pid}/datasets", headers=b).status_code, 404)
        self.assertEqual(self.c.post(f"/api/projects/{pid}/datasets", headers=b, files={"file": ("x.csv", CSV)}).status_code, 404)
        self.assertEqual(self.c.delete(f"/api/projects/{pid}", headers=b).status_code, 404)
        self.assertEqual(self.c.get("/api/projects", headers=b).json(), [])
        self.assertEqual(self.c.get(f"/api/datasets/{did}").status_code, 401)
        self.assertEqual(self.c.delete(f"/api/projects/{pid}", headers=a).status_code, 204)

    def test_dashboard_config(self):
        a, b = self.register("cfg@example.com", "pro"), self.register("cfg2@example.com")
        pid = self.c.post("/api/projects", json={"name": "P"}, headers=a).json()["id"]
        did = self.c.post(f"/api/projects/{pid}/datasets", headers=a, files={"file": ("x.csv", CSV)}).json()["id"]
        self.assertEqual(self.c.get(f"/api/datasets/{did}", headers=a).json()["config"]["hidden"], [])
        cfg = {"hidden": ["overview:bar"], "chartTypes": {"overview:bar": "donut"}, "colors": {"primary": "#112233"}}
        self.assertEqual(self.c.put(f"/api/datasets/{did}/config", json=cfg, headers=a).status_code, 200)
        saved = self.c.get(f"/api/datasets/{did}", headers=a).json()["config"]
        self.assertEqual(saved["hidden"], ["overview:bar"])
        self.assertEqual(saved["colors"]["primary"], "#112233")
        bad = {"chartTypes": {"k": "pie3d"}}
        self.assertEqual(self.c.put(f"/api/datasets/{did}/config", json=bad, headers=a).status_code, 422)
        self.assertEqual(self.c.put(f"/api/datasets/{did}/config", json={"colors": {"primary": "red"}}, headers=a).status_code, 422)
        self.assertEqual(self.c.put(f"/api/datasets/{did}/config", json=cfg, headers=b).status_code, 404)

    def test_share_and_export(self):
        import io

        import openpyxl

        a, b = self.register("sh1@example.com", "business"), self.register("sh2@example.com")
        pid = self.c.post("/api/projects", json={"name": "P"}, headers=a).json()["id"]
        did = self.c.post(f"/api/projects/{pid}/datasets", headers=a, files={"file": ("x.csv", CSV)}).json()["id"]
        self.assertEqual(self.c.post(f"/api/datasets/{did}/share", json={}, headers=b).status_code, 404)
        s = self.c.post(f"/api/datasets/{did}/share", json={"expires_days": 7}, headers=a).json()
        pub = self.c.get(f"/api/public/{s['token']}")  # no auth header
        self.assertEqual(pub.status_code, 200)
        self.assertNotIn("stored_path", pub.text)
        self.assertEqual(pub.json()["ingest"]["valid_rows"], 3)
        self.assertEqual(self.c.get("/api/public/not-a-real-token").status_code, 404)
        self.assertEqual(self.c.delete(f"/api/shares/{s['id']}", headers=b).status_code, 404)
        self.assertEqual(len(self.c.get(f"/api/datasets/{did}/shares", headers=a).json()), 1)
        self.assertEqual(self.c.delete(f"/api/shares/{s['id']}", headers=a).status_code, 204)
        self.assertEqual(self.c.get(f"/api/public/{s['token']}").status_code, 404)  # revoked
        x = self.c.get(f"/api/datasets/{did}/export.xlsx", headers=a)
        self.assertEqual(x.status_code, 200)
        wb = openpyxl.load_workbook(io.BytesIO(x.content))
        self.assertEqual(wb.sheetnames, ["Data", "Quality", "Columns"])
        self.assertEqual(wb["Data"].max_row, 4)  # header + 3 rows
        self.assertEqual(self.c.get(f"/api/datasets/{did}/export.xlsx", headers=b).status_code, 404)
        self.assertEqual(self.c.get(f"/api/datasets/{did}/export.xlsx").status_code, 401)

    def test_filtered_dashboard(self):
        a, b = self.register("flt1@example.com"), self.register("flt2@example.com")
        pid = self.c.post("/api/projects", json={"name": "P"}, headers=a).json()["id"]
        did = self.c.post(f"/api/projects/{pid}/datasets", headers=a, files={"file": ("x.csv", CSV)}).json()["id"]
        r = self.c.post(f"/api/datasets/{did}/dashboard", json={"filters": [{"column": "dept", "values": ["HR"]}]}, headers=a)
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual((r.json()["total_rows"], r.json()["filtered_rows"]), (3, 2))
        none = self.c.post(f"/api/datasets/{did}/dashboard", json={"filters": [{"column": "dept", "values": ["zzz"]}]}, headers=a).json()
        self.assertEqual((none["filtered_rows"], none["widgets"]), (0, []))
        self.assertEqual(self.c.post(f"/api/datasets/{did}/dashboard", json={"filters": [{"column": "nope"}]}, headers=a).status_code, 422)
        self.assertEqual(self.c.post(f"/api/datasets/{did}/dashboard", json={"filters": []}, headers=b).status_code, 404)

    def test_login_is_rate_limited_and_headers_set(self):
        from app.api import limits

        limits.DISABLED = False
        limits._limiter.hits.clear()
        try:
            codes = [self.c.post("/api/auth/login", json={"email": "rl@example.com", "password": "x"}).status_code for _ in range(12)]
            self.assertEqual(codes[:10], [401] * 10)
            self.assertEqual(codes[10], 429)
            self.assertIn("retry-after", self.c.post("/api/auth/login", json={"email": "rl@example.com", "password": "x"}).headers)
        finally:
            limits.DISABLED = True
            limits._limiter.hits.clear()
        h = self.c.get("/health").headers
        self.assertEqual(h["x-content-type-options"], "nosniff")
        self.assertEqual(h["x-frame-options"], "DENY")
        self.assertEqual(self.c.get("/api/auth/me").headers["cache-control"], "no-store")

    def test_cleaning_and_report(self):
        a, b = self.register("cl1@example.com", "pro"), self.register("cl2@example.com")
        pid = self.c.post("/api/projects", json={"name": "P"}, headers=a).json()["id"]
        csv = b"name,city\nA,x\nA,x\nB,y\n"
        did = self.c.post(f"/api/projects/{pid}/datasets", headers=a, files={"file": ("d.csv", csv)}).json()["id"]
        recipe = {"recipe": [{"op": "remove_duplicates"}]}
        pv = self.c.post(f"/api/datasets/{did}/clean/preview", json=recipe, headers=a).json()
        self.assertEqual((pv["rows_before"], pv["rows_after"]), (3, 2))
        self.assertEqual(self.c.get(f"/api/datasets/{did}", headers=a).json()["cleaning"], None)  # preview saves nothing
        out = self.c.put(f"/api/datasets/{did}/clean", json=recipe, headers=a).json()
        self.assertEqual(out["profile"]["rows"], 2)
        self.assertEqual(out["raw_profile"]["rows"], 3)  # original analysis is kept
        self.assertEqual(out["ingest"]["valid_rows"], 3)
        rep = self.c.get(f"/api/datasets/{did}/report?lang=ar", headers=a)
        self.assertEqual(rep.status_code, 200)
        self.assertIn("attachment", rep.headers["content-disposition"])
        self.assertIn("default-src 'none'", rep.headers["content-security-policy"])
        self.assertIn('dir="rtl"', rep.text)
        flt = self.c.post(f"/api/datasets/{did}/dashboard", json={"filters": [{"column": "city", "values": ["x"]}]}, headers=a).json()
        self.assertEqual((flt["total_rows"], flt["filtered_rows"]), (2, 1))  # filters use the cleaned data
        self.assertEqual(self.c.put(f"/api/datasets/{did}/clean", json={"recipe": [{"op": "text_case", "column": "zzz", "case": "lower"}]}, headers=a).status_code, 422)
        self.assertEqual(self.c.put(f"/api/datasets/{did}/clean", json=recipe, headers=b).status_code, 404)
        self.assertEqual(self.c.get(f"/api/datasets/{did}/report", headers=b).status_code, 404)
        back = self.c.delete(f"/api/datasets/{did}/clean", headers=a).json()
        self.assertEqual((back["profile"]["rows"], back["cleaning"]), (3, None))  # reverted

    def test_plan_limits_are_enforced_on_the_server(self):
        a = self.register("free1@example.com")
        for i in range(3):
            self.assertEqual(self.c.post("/api/projects", json={"name": f"P{i}"}, headers=a).status_code, 201)
        r = self.c.post("/api/projects", json={"name": "P4"}, headers=a)
        self.assertEqual((r.status_code, r.json()["detail"]), (402, "plan:projects"))
        pid = self.c.get("/api/projects", headers=a).json()[0]["id"]
        big = b"a,b\n" + b"1,2\n" * (6 * 1024 * 1024 // 4)  # about 6 MB, over the Free limit of 5 MB
        self.assertEqual(self.c.post(f"/api/projects/{pid}/datasets", headers=a, files={"file": ("big.csv", big)}).json()["detail"], "plan:upload_size")
        did = self.c.post(f"/api/projects/{pid}/datasets", headers=a, files={"file": ("x.csv", CSV)}).json()["id"]
        self.assertEqual(self.c.get(f"/api/datasets/{did}/export.xlsx", headers=a).json()["detail"], "plan:export")
        self.assertEqual(self.c.get(f"/api/datasets/{did}/report", headers=a).status_code, 402)
        self.assertEqual(self.c.post(f"/api/datasets/{did}/share", json={}, headers=a).status_code, 402)
        self.assertEqual(self.c.put(f"/api/datasets/{did}/theme", json={"theme": "emerald"}, headers=a).status_code, 402)
        self.assertEqual(self.c.put(f"/api/datasets/{did}/theme", json={"theme": "purple"}, headers=a).status_code, 200)
        self.assertEqual(self.c.put(f"/api/datasets/{did}/config", json={"colors": {"primary": "#112233"}}, headers=a).status_code, 402)
        info = self.c.get("/api/me/plan", headers=a).json()
        self.assertEqual((info["plan"]["id"], info["usage"]["projects"]), ("free", 3))
        # a user cannot upgrade themselves; only an administrator can
        self.assertEqual(self.c.put("/api/admin/plan", json={"email": "free1@example.com", "plan": "enterprise"}, headers=a).status_code, 404)
        self.set_plan("free1@example.com", "pro")
        self.assertEqual(self.c.get(f"/api/datasets/{did}/export.xlsx", headers=a).status_code, 200)
        self.assertEqual(self.c.post(f"/api/datasets/{did}/share", json={}, headers=a).status_code, 402)  # share needs Business
        self.assertEqual(len(self.c.get("/api/plans").json()), 4)

    def test_overview_lists_and_default_theme(self):
        a, b = self.register("ov1@example.com", "business"), self.register("ov2@example.com")
        pid = self.c.post("/api/projects", json={"name": "Alpha"}, headers=a).json()["id"]
        did = self.c.post(f"/api/projects/{pid}/datasets", headers=a, files={"file": ("x.csv", CSV)}).json()["id"]
        rows = self.c.get("/api/datasets", headers=a).json()
        self.assertEqual([(r["id"], r["project_name"], r["theme"]) for r in rows], [(did, "Alpha", "ocean")])
        self.assertEqual(self.c.get("/api/datasets", headers=b).json(), [])  # nobody else sees them
        self.assertEqual(self.c.get("/api/datasets").status_code, 401)
        s = self.c.post(f"/api/datasets/{did}/share", json={}, headers=a).json()
        shares = self.c.get("/api/shares", headers=a).json()
        self.assertEqual([(x["id"], x["filename"], x["expired"]) for x in shares], [(s["id"], "x.csv", False)])
        self.assertEqual(self.c.get("/api/shares", headers=b).json(), [])
        self.assertEqual(self.c.delete(f"/api/shares/{s['id']}", headers=a).status_code, 204)
        self.assertEqual(self.c.get("/api/shares", headers=a).json(), [])
        pb = self.c.post("/api/projects", json={"name": "B"}, headers=b).json()["id"]
        db_ = self.c.post(f"/api/projects/{pb}/datasets", headers=b, files={"file": ("y.csv", CSV)}).json()["id"]
        self.assertEqual(self.c.put(f"/api/datasets/{db_}/theme", json={"theme": "ocean"}, headers=b).status_code, 200)  # in the Free plan

    def test_data_explorer(self):
        a, b = self.register("rw1@example.com"), self.register("rw2@example.com")
        pid = self.c.post("/api/projects", json={"name": "P"}, headers=a).json()["id"]
        did = self.c.post(f"/api/projects/{pid}/datasets", headers=a, files={"file": ("x.csv", CSV)}).json()["id"]
        r = self.c.post(f"/api/datasets/{did}/rows", json={"sort_by": "salary", "desc": True, "page_size": 2}, headers=a)
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual((r.json()["total"], [x[2] for x in r.json()["rows"]]), (3, ["300", "200"]))
        f = self.c.post(f"/api/datasets/{did}/rows", json={"filters": [{"column": "dept", "values": ["HR"]}]}, headers=a).json()
        self.assertEqual(f["total"], 2)
        self.assertEqual(self.c.post(f"/api/datasets/{did}/rows", json={"sort_by": "zzz"}, headers=a).status_code, 422)
        self.assertEqual(self.c.post(f"/api/datasets/{did}/rows", json={"page_size": 500}, headers=a).status_code, 422)
        self.assertEqual(self.c.post(f"/api/datasets/{did}/rows", json={}, headers=b).status_code, 404)
        self.assertEqual(self.c.post(f"/api/datasets/{did}/rows", json={}).status_code, 401)

    def test_bad_upload(self):
        a = self.register("u@example.com")
        pid = self.c.post("/api/projects", json={"name": "P"}, headers=a).json()["id"]
        r = self.c.post(f"/api/projects/{pid}/datasets", headers=a, files={"file": ("x.exe", b"MZ")})
        self.assertEqual(r.status_code, 400)

    def test_anonymous_analyze(self):
        r = self.c.post("/api/analyze", files={"file": ("a.csv", CSV)})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["ingest"]["valid_rows"], 3)


if __name__ == "__main__":
    unittest.main()
