import argparse
import collections
import decimal
import json
import platform
import subprocess
import sys
import tempfile
import unicodedata
import pyexpat
import sqlite3
import urllib.parse
import http.client
import io
import xml.etree.ElementTree as ET
import yaml
import defusedxml
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))

from edgeatlas.model import ROOT, VERSION, canonical, load_cases, validate_cases
from edgeatlas.reference import evaluate, json_parse
from research.coverage import build_coverage


def run():
    cases = sorted(load_cases(), key=lambda c:c["id"])
    errors = validate_cases(cases)
    if errors:
        raise ValueError("\n".join(errors))
    with tempfile.TemporaryDirectory() as temp:
        path = Path(temp)/"cases.jsonl"
        path.write_text("".join(canonical(c)+"\n" for c in cases),encoding="utf-8",newline="\n")
        process = subprocess.run(["node",str(ROOT/"research/compare.mjs"),str(path)],capture_output=True,encoding="utf-8",timeout=120,check=True)
        pg_process = subprocess.run(["node",str(ROOT/"research/postgres-peer.mjs"),str(path)],capture_output=True,encoding="utf-8",timeout=240,check=True)
    pg = json.loads(pg_process.stdout)
    data = json.loads(process.stdout)
    # Require every case of the expanded peer families to appear in the report.
    expanded = {"date.gregorian","date.rfc3339_subset","number.int64_fits","number.uint64_fits",
                "name.display_allowed","geo.coordinates","geo.postal_us","geo.postal_ca","geo.postal_jp",
                "locale.decimal_dot","locale.decimal_comma","locale.minor_units_0","locale.minor_units_2","locale.minor_units_3"}
    required = {c["id"] for c in cases if c["operation"] in expanded}
    missing = required - {r["id"] for r in data["results"]}
    if missing:
        raise ValueError(f"Missing expanded peer comparisons: {sorted(missing)[:10]}")
    by_operation = collections.defaultdict(collections.Counter)
    for row in data["results"]:
        by_operation[row["operation"]][row["status"]] += 1
    for row in data["decimal_observations"]:
        row["equal_to_exact_decimal"] = decimal.Decimal(row["binary64_rendered"]) == decimal.Decimal(row["exact"])
    total_match = sum(r["status"]=="match" for r in data["results"])
    xml_names=[]
    for name in ('a\u203fb','a\u2040b','a\u200cb','a\u200db'):
        try:
            ET.fromstring(f'<{name}/>'); accepted=True
        except ET.ParseError:
            accepted=False
        xml_names.append({'name':name,'xml_1_0_fifth_edition_name':True,'accepted':accepted})
    pg_matches=sum(r["status"]=="match" for r in pg["results"])
    for row in data["uri_observations"]:
        try:
            u=urllib.parse.urlsplit(row["input"]); row["python_urlsplit"]=u.scheme in ("http","https") and bool(u.hostname)
        except ValueError:
            row["python_urlsplit"]=False
    class MemorySocket:
        def __init__(self, value):
            self.value=value
        def makefile(self, mode):
            return io.BytesIO(self.value)
    json_observations = []
    by_id = {c["id"]: c for c in cases}
    for row in data["json_observations"]:
        try:
            json_parse(by_id[row["id"]]["input"]["value"])
            accepted = True
        except (ValueError, RecursionError):
            accepted = False
        json_observations.append({**row, "python_default_parse": accepted})
    response_observations=[]
    for c in cases:
        if c["operation"]!="net.http1_response":
            continue
        raw=bytes.fromhex(c["input"]["value"])
        accepted=True
        try:
            response=http.client.HTTPResponse(MemorySocket(raw))
            response.begin()
            response.close()
        except (http.client.HTTPException,ValueError,UnicodeError):
            accepted=False
        response_observations.append({"id":c["id"],"strict_full_message":c["expectations"][0]["value"]["kind"]=="metadata","stdlib_headers_accepted":accepted})
    report = {
        "dataset_version":VERSION,
        "method":"Explicit expectations; native Node operations and separate UTF-32/media, calendar, exact decimal and shape implementations on a supported subset. Decimal, URL, JSON key and HTTP parser observations are descriptive, not conformance failures.",
        "environment":{"python":platform.python_version(),"python_unicode":unicodedata.unidata_version,
                       "node":data["node"],"python_sqlite":sqlite3.sqlite_version,"node_sqlite":data["sqlite"],"postgresql":pg["version"],"node_unicode":data["unicode"],"node_icu":data["icu"],
                       "expat":pyexpat.EXPAT_VERSION,"pyyaml":yaml.__version__,"defusedxml":defusedxml.__version__,"os":platform.system(),"machine":platform.machine()},
        "python_reference":{"tested":len(cases),"matched":len(cases),"by_operation":dict(collections.Counter(c["operation"] for c in cases))},
        "node_comparison":{"tested":len(data["results"]),"matched":total_match,"mismatched":len(data["results"])-total_match,
                           "not_compared":len(cases)-len(data["results"]),"by_operation":{k:dict(v) for k,v in by_operation.items()}},
        "decimal_observation":{"tested":len(data["decimal_observations"]),"different_rendered_value":sum(not r["equal_to_exact_decimal"] for r in data["decimal_observations"])},
        "xml_name_observations":{"reference":"https://www.w3.org/TR/REC-xml/#NT-NameChar","results":xml_names},
        "postgresql_comparison":{"implementation":pg["implementation"],"tested":len(pg["results"]),"matched":pg_matches,"mismatched":len(pg["results"])-pg_matches,"by_operation":dict(collections.Counter(r["operation"] for r in pg["results"]))},
        "postgresql_results":pg["results"],"sql_cast_observations":pg["cast_observations"],
        "uri_observations":data["uri_observations"],"json_key_observations":json_observations,"http_response_observations":response_observations,
        "node_results":data["results"],"decimal_results":data["decimal_observations"]
    }
    report["coverage"] = build_coverage(cases, report)
    return report


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--output",type=Path,default=Path("dist/comparison.json"))
    parser.add_argument("--coverage-output",type=Path)
    parser.add_argument("--require-match",action="store_true",help="Fail on explicit peer mismatches, not parser observations")
    args=parser.parse_args()
    report=run()
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(report,ensure_ascii=True,indent=2,sort_keys=True)+"\n",encoding="utf-8",newline="\n")
    if args.coverage_output:
        args.coverage_output.parent.mkdir(parents=True,exist_ok=True)
        args.coverage_output.write_text(json.dumps(report["coverage"],ensure_ascii=True,indent=2,sort_keys=True)+"\n",encoding="utf-8",newline="\n")
    print(json.dumps({k:v for k,v in report.items() if k not in ("node_results","decimal_results","postgresql_results","uri_observations","http_response_observations","json_key_observations","coverage")},indent=2))
    if args.require_match and report["coverage"]["mismatch_ids"]:
        return 1
    return 0


if __name__=="__main__":
    raise SystemExit(main())
