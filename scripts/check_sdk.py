"""Build and smoke-test both SDK distribution files outside the checkout."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile
import tarfile

ROOT=Path(__file__).resolve().parents[1]
VERSION=(ROOT/"VERSION").read_text(encoding="ascii").strip()


def run(args,cwd=None):
    subprocess.run([str(x) for x in args],cwd=cwd,check=True,timeout=180)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--output",type=Path,default=ROOT/"dist")
    args=parser.parse_args()
    dist=args.output.resolve()
    npm=shutil.which("npm")
    if not npm:
        raise RuntimeError("npm not available")
    if json.loads((ROOT/"sdk/javascript/package.json").read_text())["version"]!=VERSION:
        raise ValueError("SDK version mismatch")
    wheel=dist/f"edgeatlas_sdk-{VERSION}-py3-none-any.whl"
    tgz=dist/f"edgeatlas-sdk-{VERSION}.tgz"
    dist.mkdir(parents=True,exist_ok=True)
    for artifact in (wheel,tgz):
        artifact.unlink(missing_ok=True)
    run([sys.executable,"-m","pip","wheel","--no-deps","--no-build-isolation",ROOT/"sdk/python","--wheel-dir",dist])
    run([npm,"pack",ROOT/"sdk/javascript","--pack-destination",dist,"--ignore-scripts"])
    if not wheel.is_file() or not tgz.is_file():
        raise ValueError("SDK artifact or version mismatch")
    with zipfile.ZipFile(wheel) as z:
        if z.testzip() is not None or not any(name.endswith(".dist-info/licenses/LICENSE") or name.endswith(".dist-info/LICENSE") for name in z.namelist()):
            raise ValueError("invalid or unlicensed wheel")
    with tarfile.open(tgz) as tf:
        if not {"package/LICENSE","package/index.mjs","package/index.d.ts","package/package.json"}.issubset(tf.getnames()):
            raise ValueError("invalid or unlicensed npm archive")
    with tempfile.TemporaryDirectory() as temp:
        path=Path(temp)
        py_target=path/"py"
        run([sys.executable,"-m","pip","install","--no-deps","--target",py_target,wheel],cwd=path)
        shutil.copyfile(ROOT/"tests/sdk_python_smoke.py",path/"sdk_python_smoke.py")
        shutil.copyfile(ROOT/"tests/sdk_node_smoke.mjs",path/"sdk_node_smoke.mjs")
        (path/"package.json").write_text('{"private":true}',encoding="ascii")
        run([npm,"install","--offline","--ignore-scripts","--no-audit","--no-fund","--no-package-lock",tgz],cwd=path)
        run([sys.executable,"-I","-c","import runpy,sys; sys.path.insert(0,sys.argv.pop(1)); runpy.run_path('sdk_python_smoke.py',run_name='__main__')",py_target,dist,path/"python.json"],cwd=path)
        run(["node",path/"sdk_node_smoke.mjs",dist,path/"node.json"],cwd=path)
        a=json.loads((path/"python.json").read_text(encoding="ascii"))
        b=json.loads((path/"node.json").read_text(encoding="ascii"))
        if a!=b:
            raise ValueError("SDK selections differ")
        print(f"SDKs agree: {a}")
    return 0


if __name__=="__main__":
    raise SystemExit(main())
