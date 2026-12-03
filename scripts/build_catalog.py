import argparse
import shutil
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from edgeatlas.model import ROOT, VERSION, canonical, load_cases, read_json, validate_cases


def build_catalog(output, archive=None):
    cases = sorted(load_cases(), key=lambda c: c["id"])
    errors = validate_cases(cases)
    if errors:
        raise ValueError("\n".join(errors))
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    for name in ("index.html", "style.css", "catalog.js"):
        shutil.copyfile(ROOT/"site"/name, output/name)
    shutil.copyfile(ROOT/"assets"/"logo.svg",output/"logo.svg")
    payload = {"version":VERSION,"cases":cases,"categories":read_json(ROOT/"taxonomy/categories.json"),"operations":read_json(ROOT/"taxonomy/operations.json"),"references":read_json(ROOT/"sources/references.json")}
    (output/"catalog-data.js").write_text("globalThis.EDGEATLAS_DATA = "+canonical(payload)+";\n",encoding="ascii",newline="\n")
    (output/".nojekyll").write_text("",encoding="ascii")
    (output/"schemas").mkdir(exist_ok=True)
    for src,name in ((ROOT/"schemas/case-0.1.0.json","case-0.1.0.json"),(ROOT/"schemas/case-0.2.0.json","case-0.2.0.json"),(ROOT/"schemas/case-0.3.0.json","case-0.3.0.json"),(ROOT/"schemas/case-0.4.0.json","case-0.4.0.json"),(ROOT/"schemas/case-0.5.0.json","case-0.5.0.json"),(ROOT/"schemas/case.schema.json","case-0.6.0.json")):
        shutil.copyfile(src,output/"schemas"/name)
    if archive:
        archive = Path(archive)
        archive.parent.mkdir(parents=True,exist_ok=True)
        with zipfile.ZipFile(archive,"w",compression=zipfile.ZIP_DEFLATED) as z:
            for name in (".nojekyll","index.html","style.css","catalog.js","catalog-data.js","logo.svg","schemas/case-0.1.0.json","schemas/case-0.2.0.json","schemas/case-0.3.0.json","schemas/case-0.4.0.json","schemas/case-0.5.0.json","schemas/case-0.6.0.json"):
                z.write(output/name,name)
    return len(cases)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output",type=Path,default=Path("dist/catalog"))
    parser.add_argument("--archive",type=Path)
    args=parser.parse_args()
    print(f"Catalog cases: {build_catalog(args.output,args.archive)}")


if __name__=="__main__":
    main()
