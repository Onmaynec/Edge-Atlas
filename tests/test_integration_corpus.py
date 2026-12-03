import collections
import hashlib
import unittest

from edgeatlas.model import ROOT,canonical,load_cases
from edgeatlas.adapters import select_cases


class IntegrationCorpusTests(unittest.TestCase):
    def test_v050_unchanged(self):
        old=sorted((c for c in load_cases() if c["introduced_in"] in {"0.1.0","0.2.0","0.3.0","0.4.0","0.5.0"}),key=lambda c:c["id"])
        self.assertEqual(len(old),12791)
        self.assertEqual(hashlib.sha256("".join(canonical(c)+"\n" for c in old).encode("ascii")).hexdigest(),
                         (ROOT/"tests/v0.5.0-records.sha256").read_text().strip())

    def test_integration_additions(self):
        new=select_cases(version="0.6.0")
        self.assertEqual(collections.Counter(c["category"] for c in new),
                         {"ENC":5193,"NUM":2248,"FMT":510,"LOC":421,"GEO":272})
        sample=select_cases(new,tag="base64-pair",operation="encoding.base64_decode")
        self.assertTrue(sample)
        profile=sample[0]["expectations"][0]["profile"]
        ref=sample[0]["expectations"][0]["reference"]
        self.assertEqual(sample,select_cases(new,tag="base64-pair",operation="encoding.base64_decode",profile=profile,reference=ref))
