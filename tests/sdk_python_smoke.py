"""Run from an isolated installation, not the repository."""
import base64
import hashlib
import json
from pathlib import Path
import tempfile
import sys
import unittest
from edgeatlas_sdk import Dataset, DatasetError, __version__, check_case, iter_jsonl, select_cases

DATA=Path(sys.argv.pop(1))
OUT=Path(sys.argv.pop(1))


class SDKTests(unittest.TestCase):
    def setUp(self):
        self.dataset=Dataset.open(DATA)

    def test_actual_release(self):
        self.assertEqual(__version__,"0.7.0")
        self.assertEqual(self.dataset.version,"0.7.0")
        self.assertEqual(self.dataset.count,30068)
        self.assertEqual(sum(1 for _ in self.dataset.iter_cases()),30068)
        self.assertEqual(len(self.dataset.select(version="0.7.0")),8633)
        rows=self.dataset.select(operation="encoding.base64_decode",version="0.6.0",tag="base64-pair")
        self.assertTrue(rows)
        profile=rows[0]["expectations"][0]["profile"]
        self.assertEqual(rows,self.dataset.select(operation="encoding.base64_decode",version="0.6.0",profile=profile,tag="base64-pair"))
        def evaluate(case):
            try:
                text=case["input"]["value"]
                raw=base64.b64decode(text,validate=True)
                if base64.b64encode(raw).decode("ascii")==text:return {"kind":"bytes_hex","value":raw.hex()}
            except ValueError:
                pass
            return {"kind":"error","value":"invalid_encoding"}
        for row in rows:
            check_case(row,evaluate)
        self.assertEqual(rows,select_cases(reversed(rows),profile=profile))
        with self.assertRaisesRegex(AssertionError,rows[0]["id"]):
            check_case(rows[0],lambda _ : {"kind":"wrong","value":None})
        OUT.write_text(json.dumps({"count":len(rows),"ids":hashlib.sha256("\n".join(c["id"] for c in rows).encode("ascii")).hexdigest()}),encoding="ascii")

    def test_bad_release(self):
        raw=next(self.dataset.iter_cases(version="0.1.0"))
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)
            corpus=path/"edgeatlas.jsonl"
            def write(records,count=1,version="0.1.0"):
                data=("".join(json.dumps(c,ensure_ascii=True)+"\n" for c in records)).encode("ascii")
                corpus.write_bytes(data)
                (path/"manifest.json").write_text(json.dumps({"dataset_version":version,"schema_version":version,"verified_cases":count,
                    "files":[{"name":"edgeatlas.jsonl","bytes":len(data),"sha256":hashlib.sha256(data).hexdigest()}]}),encoding="utf-8")
            write([raw])
            self.assertEqual(Dataset.open(path).select(),[raw])
            corpus.write_bytes(corpus.read_bytes()+b" ")
            with self.assertRaisesRegex(DatasetError,"integrity"): Dataset.open(path)
            write([raw],count=2)
            with self.assertRaisesRegex(DatasetError,"count"): Dataset.open(path).select()
            write([raw,raw],count=2)
            with self.assertRaisesRegex(DatasetError,"duplicate case ID"): Dataset.open(path).select()
            write([raw],version="0.8.0")
            with self.assertRaises(DatasetError):Dataset.open(path)
            write([{**raw,"schema_version":"0.8.0"}])
            with self.assertRaisesRegex(DatasetError,"unsupported schema"): list(iter_jsonl(corpus))


if __name__=="__main__":
    unittest.main()
