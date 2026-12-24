import unittest
from unittest.mock import patch
import json
import pandas as pd
from writer import read_products, export, demo, validate, groq, ROOT

sample = read_products((ROOT / "data/products.csv").read_bytes()).drop(columns="issue")
row = sample.iloc[0].to_dict()


class Checks(unittest.TestCase):
    def test_export_both_tones(self):
        for tone in ["Premium", "Friendly"]:
            results = [validate(r, demo(r, tone)) for r in sample.to_dict("records")]
            self.assertEqual(read_products(export(pd.DataFrame(results))).shape[0], 60)

    def test_sparse(self):
        sparse = sample.head(1).copy()
        sparse.iloc[:, 2:] = ""
        self.assertIn("Missing brand", read_products(export(sparse)).issue.iloc[0])

    def test_long_brand(self):
        r = dict(row, brand="A" * 130)
        self.assertLessEqual(validate(r, demo(r, "Premium"))["title_chars"], 70)

    def test_bad_files(self):
        for raw in [
            b"",
            b"wrong\n1",
            b"\xff",
            export(sample.head(0)),
            export(sample) + b"a,b",
        ]:
            with self.assertRaises(ValueError):
                read_products(raw)

    def test_duplicate(self):
        self.assertTrue(
            read_products(export(pd.concat([sample, sample]))).issue.ne("").all()
        )

    def test_reject(self):
        good = demo(row, "Friendly")
        for change in [
            dict(title="x" * 71),
            dict(description="too short"),
            dict(keywords=["a"] * 5),
            dict(description=good["description"] + " waterproof"),
            dict(description=good["description"] + " clinically proven"),
            dict(description=good["description"].replace("899", "799")),
        ]:
            with self.assertRaises(ValueError):
                validate(row, {**good, **change})

    @patch("writer.requests.post")
    def test_api(self, post):
        response = post.return_value
        response.status_code = 200
        response.json.return_value = {"choices": []}
        with self.assertRaises(ValueError):
            groq(row, "Premium", "test")
        response.json.return_value = {
            "choices": [{"message": {"content": json.dumps(demo(row, "Premium"))}}]
        }
        for version in ["v1", "v2"]:
            validate(row, groq(row, "Premium", "test", version))
            payload = post.call_args.kwargs["json"]
            self.assertNotIn(row["product_id"], str(payload))
            self.assertEqual("72 words" in str(payload), version == "v2")
        for code in (401, 429):
            response.status_code = code
            with self.assertRaises(RuntimeError):
                groq(row, "Friendly", "test")
