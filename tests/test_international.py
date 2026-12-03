import copy
import hashlib
import json
import tempfile
import zipfile
from pathlib import Path
import unittest

from edgeatlas.model import ROOT, canonical, load_cases, validate_cases
from edgeatlas.international import evaluate_international


class InternationalTests(unittest.TestCase):
    def test_strict_hex(self):
        for value in ("A0", "0a ", "0a\n", "a", "0x0a"):
            with self.assertRaises(ValueError):
                evaluate_international("encoding.utf8_decode","bytes_hex",value)

    def test_bom_preserved(self):
        self.assertEqual(evaluate_international("encoding.utf8_decode","bytes_hex","efbbbf")["value"],"\ufeff")
        self.assertEqual(evaluate_international("encoding.utf16le_decode","bytes_hex","fffe")["value"],"\ufeff")

    def test_canonical_base64(self):
        for value in ("Zh==", "Zg=", "Zg==\n", "Zg==Zg=="):
            self.assertEqual(evaluate_international("encoding.base64_decode","base64_text",value)["kind"],"error")
        self.assertEqual(evaluate_international("encoding.base64_decode","base64_text","Zg==")["value"],"66")

    def test_coordinates_precision(self):
        self.assertFalse(evaluate_international("geo.coordinates","decimal_pair",["90.000000000000000000000000000001","0"])["value"])

    def test_names_not_ascii_only(self):
        self.assertTrue(evaluate_international("name.display_allowed","text","李")["value"])
        self.assertFalse(evaluate_international("name.display_allowed","text","李\nA")["value"])

    def test_unapproved_import(self):
        case=copy.deepcopy(next(c for c in load_cases() if c["schema_version"]=="0.2.0"))
        case["provenance"].update(kind="upstream",method="licensed-import",dataset="not-approved",locator="row 1",source_sha256="0"*64)
        self.assertTrue(any("unapproved dataset" in e for e in validate_cases([case])))

    def test_legacy_record_digest(self):
        legacy=sorted((c for c in load_cases() if c["schema_version"]=="0.1.0"),key=lambda c:c["id"])
        digest=hashlib.sha256("".join(canonical(c)+"\n" for c in legacy).encode("ascii")).hexdigest()
        self.assertEqual(digest, (ROOT/"tests/v0.1.0-records.sha256").read_text().strip())


    def test_catalog_archive(self):
        from scripts.build_catalog import build_catalog
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)
            out=path/"catalog"
            archive=path/"catalog.zip"
            self.assertEqual(build_catalog(out,archive),30068)
            payload=(out/"catalog-data.js").read_text(encoding="ascii").removeprefix("globalThis.EDGEATLAS_DATA = ").removesuffix(";\n")
            self.assertEqual(json.loads(payload)["cases"],sorted(load_cases(),key=lambda c:c["id"]))
            with zipfile.ZipFile(archive) as z:
                self.assertEqual(z.testzip(),None)
                self.assertEqual(set(z.namelist()),{".nojekyll","index.html","style.css","catalog.js","catalog-data.js","logo.svg","schemas/case-0.1.0.json","schemas/case-0.2.0.json","schemas/case-0.3.0.json","schemas/case-0.4.0.json","schemas/case-0.5.0.json","schemas/case-0.6.0.json","schemas/case-0.7.0.json"})
