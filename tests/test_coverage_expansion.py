import collections
import hashlib
import unittest

from edgeatlas.model import ROOT,canonical,load_cases
from scripts.generate_coverage import generate


class CoverageExpansionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases=load_cases()
        cls.old=sorted((c for c in cls.cases if c["introduced_in"]!="0.7.0"),key=lambda c:c["id"])
        cls.new=sorted((c for c in cls.cases if c["introduced_in"]=="0.7.0"),key=lambda c:c["id"])

    def test_v060_preserved(self):
        self.assertEqual(len(self.old),21435)
        digest=hashlib.sha256("".join(canonical(c)+"\n" for c in self.old).encode("ascii")).hexdigest()
        self.assertEqual(digest,(ROOT/"tests/v0.6.0-records.sha256").read_text().strip())

    def test_expanded_categories_and_reproduction(self):
        self.assertEqual(collections.Counter(c["category"] for c in self.new),
                         {"TIM":1928,"LOC":1098,"NAM":1051,"UNI":986,"MED":954,"FS":936,"NET":676,"FMT":520,"GEO":484})
        self.assertEqual(sorted(generate(self.old),key=lambda c:c["id"]),self.new)
        for tag in ("calendar-boundary","timestamp-fields","display-name","postal-shape","path-component","ipv4-octets"):
            values={c["expectations"][0]["value"]["value"] for c in self.new
                    if tag in c["tags"] and c["expectations"][0]["value"]["kind"]=="boolean"}
            self.assertEqual(values,{True,False},tag)
