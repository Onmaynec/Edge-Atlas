import copy
import hashlib
import unittest

from edgeatlas.model import ROOT, canonical, load_cases
from research.coverage import build_coverage


class ResearchTests(unittest.TestCase):
    def test_v040_unchanged(self):
        old = sorted((c for c in load_cases() if c["introduced_in"] in {"0.1.0","0.2.0","0.3.0","0.4.0"}),key=lambda c:c["id"])
        self.assertEqual(len(old),9512)
        digest = hashlib.sha256("".join(canonical(c)+"\n" for c in old).encode("ascii")).hexdigest()
        self.assertEqual(digest,(ROOT/"tests/v0.4.0-records.sha256").read_text().strip())

    def test_research_categories(self):
        from collections import Counter
        self.assertEqual(Counter(c["category"] for c in load_cases() if c["introduced_in"]=="0.5.0"),
                         {"UNI":909,"FMT":536,"NET":764,"DB":1070})

    def test_coverage_separates_comparison_and_observation(self):
        cases = [next(c for c in load_cases() if c["operation"]==op) for op in ("sql.compare","net.http_uri","json.unique_keys")]
        c, uri, key = cases
        expected = c["expectations"][0]["value"]["value"]
        report = {"dataset_version":"0.5.0","environment":{"node":"example"},
                  "node_results":[{"id":c["id"],"operation":c["operation"],"expected":expected,"actual":expected,"status":"match"}],
                  "postgresql_results":[],"uri_observations":[{"id":uri["id"]}],"json_key_observations":[{"id":key["id"]}],
                  "http_response_observations":[],"decimal_results":[]}
        result=build_coverage(cases,report)
        self.assertEqual(result["peer_compared_cases"],1)
        self.assertEqual(result["reference_only_cases"],2)
        self.assertEqual(result["mismatch_ids"],[])
        self.assertEqual(sum(r["observed"] for r in result["matrix"]),2)
        self.assertEqual(sum(r["cases"] for r in result["by_category"].values()),3)
        self.assertEqual(sum(r.get("peer_compared",0) for r in result["by_introduced_in"].values()),1)
        self.assertEqual(sum(r.get("reference_only",0) for r in result["by_introduced_in"].values()),2)
        self.assertEqual(sum(r["observed"] for r in result["by_category"].values()),2)
        report["node_results"][0]["status"]="mismatch"
        self.assertEqual(build_coverage(cases,report)["mismatch_ids"],[c["id"]])
        report["node_results"].append(copy.deepcopy(report["node_results"][0]))
        with self.assertRaisesRegex(ValueError,"repeated ID"):
            build_coverage(cases,report)
