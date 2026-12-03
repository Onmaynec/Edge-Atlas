import copy
import hashlib
import unittest

from edgeatlas.model import ROOT, canonical, load_cases, validate_cases
from edgeatlas.files_formats import component, relative_path, evaluate_files_formats
from edgeatlas.international import evaluate_international


class FilesFormatsTests(unittest.TestCase):
    def test_legacy_digest(self):
        old=sorted((c for c in load_cases() if c["introduced_in"] in {"0.1.0","0.2.0"}),key=lambda c:c["id"])
        self.assertEqual(len(old),1977)
        digest=hashlib.sha256("".join(canonical(c)+"\n" for c in old).encode("ascii")).hexdigest()
        self.assertEqual(digest,(ROOT/"tests/v0.2.0-records.sha256").read_text().strip())

    def test_byte_facts(self):
        case=copy.deepcopy(next(c for c in load_cases() if c["category"]=="MED"))
        self.assertEqual(validate_cases([case],execute=False),[])
        case["byte_facts"]["input"]["sha256"]="0"*64
        self.assertTrue(validate_cases([case],execute=False))
        case.pop("byte_facts")
        self.assertTrue(validate_cases([case],execute=False))

    def test_utf32(self):
        for codec,bom,bad in (("utf32le","fffe0000","00d80000"),("utf32be","0000feff","0000d800")):
            self.assertEqual(evaluate_international(f"encoding.{codec}_decode","bytes_hex",bom)["value"],"\ufeff")
            self.assertEqual(evaluate_international(f"encoding.{codec}_decode","bytes_hex",bad)["kind"],"error")

    def test_filename_profiles(self):
        self.assertTrue(component("é"*127,"posix"))
        self.assertFalse(component("é"*128,"posix"))
        self.assertFalse(component("COM¹.txt","windows"))
        self.assertFalse(component("😀"*128,"windows"))
        self.assertFalse(relative_path("a/../b","portable"))
        self.assertTrue(relative_path("a/b","portable"))
        self.assertFalse(component("-arg","portable"))

    def test_xml_and_yaml(self):
        def val(op,kind,value):
            return evaluate_files_formats(op,kind,value)["value"]
        self.assertEqual(val("xml.safe_text","xml_text","<a>x<b>y</b>z</a>"),"xyz")
        self.assertEqual(val("xml.safe_root","xml_text",'<!DOCTYPE a><a/>'),"invalid_xml")
        self.assertEqual(val("yaml.safe_scalar","yaml_text","true"),"true")
        self.assertEqual(val("yaml.safe_mapping","yaml_text","a: 1\na: 2"),"invalid_yaml")
        self.assertEqual(val("yaml.safe_sequence","yaml_text","[&a x, *a]"),"invalid_yaml")

    def test_media_corruption(self):
        cases=load_cases()
        for op in ("media.png_ihdr","media.gif_screen","media.wave_pcm"):
            c=next(c for c in cases if c["operation"]==op and c["expectations"][0]["value"]["kind"]=="metadata")
            raw=bytearray.fromhex(c["input"]["value"])
            raw[0]^=1
            self.assertEqual(evaluate_files_formats(op,"bytes_hex",raw.hex())["value"],"invalid_header")
