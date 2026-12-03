import copy
from contextlib import closing
import csv
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from edgeatlas.export import build, verify, safe_csv
from edgeatlas.model import ROOT, VERSION, canonical, fingerprint, load_cases, validate_cases
from edgeatlas.reference import evaluate, valid_gregorian, valid_timestamp, json_parse


class CorpusTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases=load_cases()

    def test_reference(self):
        self.assertEqual(validate_cases(self.cases),[])
        self.assertEqual(len(self.cases),30068)
        self.assertEqual({c["category"] for c in self.cases},{"UNI","NUM","TIM","FMT","ENC","NAM","GEO","LOC","FS","MED","DB","NET"})

    def test_duplicate_id(self):
        errors=validate_cases([self.cases[0],copy.deepcopy(self.cases[0])])
        self.assertTrue(any("duplicate ID" in e for e in errors))

    def test_conflicting_contract(self):
        case=copy.deepcopy(next(c for c in self.cases if c["category"]=="FMT"))
        original=copy.deepcopy(case)
        case["id"]="EA-FMT-999999"
        case["expectations"][0]["value"]["value"]=False
        self.assertTrue(any("duplicate or conflicting" in e for e in validate_cases([original,case])))

    def test_fingerprint_ignores_title(self):
        case=copy.deepcopy(self.cases[0])
        case["title"]["ru"]="Новое название"
        self.assertEqual(fingerprint(case),fingerprint(self.cases[0]))

    def test_bad_schema(self):
        case=copy.deepcopy(self.cases[0])
        case["extra"]="unknown"
        self.assertTrue(validate_cases([case]))

    def test_bad_expectation(self):
        case=copy.deepcopy(next(c for c in self.cases if c["operation"]=="json.valid"))
        case["expectations"][0]["value"]["value"]=not case["expectations"][0]["value"]["value"]
        self.assertTrue(any("expected" in error for error in validate_cases([case])))

    def test_profile_mismatch(self):
        case=copy.deepcopy(self.cases[0])
        case["expectations"][0]["profile"]="unrelated-profile"
        self.assertTrue(any("expectation/operation mismatch" in e for e in validate_cases([case])))

    def test_source_mismatch(self):
        case=copy.deepcopy(self.cases[0])
        case["provenance"]["reference"]="unavailable"
        self.assertTrue(any("missing reference" in e for e in validate_cases([case])))

    def test_id_category_mismatch(self):
        case=copy.deepcopy(self.cases[0])
        case["id"]="EA-UNI-999999"
        self.assertTrue(any("ID/category mismatch" in e for e in validate_cases([case])))

    def test_version(self):
        from edgeatlas import __version__
        self.assertEqual(__version__,VERSION)
        self.assertEqual((ROOT/"VERSION").read_text().strip(),VERSION)
        self.assertEqual({c["introduced_in"] for c in self.cases},{"0.1.0","0.2.0","0.3.0","0.4.0","0.5.0","0.6.0",VERSION})
        self.assertEqual(sum(c["schema_version"]=="0.1.0" for c in self.cases),317)

    def test_dates(self):
        self.assertTrue(valid_gregorian("2000-02-29"))
        self.assertFalse(valid_gregorian("1900-02-29"))
        self.assertFalse(valid_gregorian("20240101"))
        self.assertFalse(valid_timestamp("2016-12-31T23:59:60Z"))
        self.assertTrue(valid_timestamp("2024-01-01T00:00:00-00:00"))

    def test_json_policy(self):
        self.assertEqual(json_parse('{"x":1,"x":2}'),{"x":2})
        for payload in ('{"x":1,"x":2}','{"x":1,"\\u0078":2}'):
            with self.assertRaises(ValueError):
                json_parse(payload,unique=True)
        for payload in ("NaN","Infinity","-Infinity"):
            with self.assertRaises(ValueError):
                json_parse(payload)

    def test_empty_corpus(self):
        self.assertTrue(validate_cases([]))


class ExportTests(unittest.TestCase):
    def test_safe_csv(self):
        self.assertEqual(safe_csv("=1+1"),"'=1+1")
        self.assertEqual(safe_csv("+1"),"'+1")
        self.assertEqual(safe_csv("normal"),"normal")
        self.assertEqual(safe_csv('{"value":"=1"}'),'{"value":"=1"}')

    def test_export_round_trip_and_integrity(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)
            manifest=build(path,"test")
            self.assertEqual(manifest["verified_cases"],30068)
            self.assertEqual(len(manifest["files"]),5)
            self.assertEqual(verify(path),30068)
            with closing(sqlite3.connect(path/"edgeatlas.sqlite")) as db:
                self.assertEqual(db.execute("SELECT COUNT(*) FROM case_texts").fetchone()[0],60136)
                self.assertEqual(db.execute("SELECT COUNT(*) FROM categories").fetchone()[0],12)
            with (path/"edgeatlas.jsonl").open("a",encoding="utf-8") as file:
                file.write("{}\n")
            with self.assertRaisesRegex(ValueError,"integrity mismatch"):
                verify(path)

    def test_rebuild_and_remove_sqlite(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)
            build(path,"first")
            self.assertEqual(verify(path),30068)
            build(path,"second")
            self.assertEqual(verify(path),30068)
            (path/"edgeatlas.sqlite").unlink()
            self.assertFalse((path/"edgeatlas.sqlite").exists())

    def test_exact_unicode_and_control_roundtrip(self):
        cases=load_cases()
        nfc=next(c for c in cases if c["id"]=="EA-UNI-000001")
        self.assertEqual(len(nfc["input"]["value"]),2)
        self.assertEqual(len(evaluate(nfc)["value"]),1)
        nul=next(c for c in cases if c["operation"]=="json.decode_string" and c["expectations"][0]["value"]["value"]=="\0")
        self.assertEqual(json.loads(canonical(nul)),nul)


if __name__=="__main__":
    unittest.main()
