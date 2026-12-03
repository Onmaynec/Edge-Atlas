import argparse
import json
import sys
from pathlib import Path

from .model import load_cases, validate_cases, VERSION


def main():
    parser = argparse.ArgumentParser(prog="python -m edgeatlas")
    parser.add_argument("--version",action="version",version=VERSION)
    commands = parser.add_subparsers(dest="command",required=True)
    commands.add_parser("validate")
    build_parser=commands.add_parser("build")
    build_parser.add_argument("--output",type=Path,default=Path("dist"))
    build_parser.add_argument("--commit")
    verify_parser=commands.add_parser("verify")
    verify_parser.add_argument("--output",type=Path,default=Path("dist"))
    args=parser.parse_args()
    try:
        if args.command=="validate":
            cases=load_cases()
            errors=validate_cases(cases)
            if errors:
                print("\n".join(errors),file=sys.stderr)
                return 1
            print(f"Verified: {len(cases)}")
        elif args.command=="build":
            from .export import build
            manifest=build(args.output,args.commit)
            print(json.dumps(manifest,ensure_ascii=False,indent=2))
        elif args.command=="verify":
            from .export import verify
            print(f"Round-trip verified: {verify(args.output)}")
    except (OSError,ValueError) as error:
        print(str(error),file=sys.stderr)
        return 1
    return 0


if __name__=="__main__":
    raise SystemExit(main())
