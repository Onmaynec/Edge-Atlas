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
    for name in ("select","run"):
        sub=commands.add_parser(name)
        sub.add_argument("--category")
        sub.add_argument("--operation")
        sub.add_argument("--introduced-in")
        sub.add_argument("--scope",choices=("policy","normative"))
        sub.add_argument("--profile")
        sub.add_argument("--reference")
        sub.add_argument("--tag")
        if name=="select":
            sub.add_argument("--output",type=Path)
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
        elif args.command in ("select","run"):
            from .adapters import select_cases
            from .model import canonical
            cases=select_cases(category=args.category,operation=args.operation,version=args.introduced_in,scope=args.scope,profile=args.profile,reference=args.reference,tag=args.tag)
            if not cases:
                raise ValueError("no matching cases")
            if args.command=="run":
                errors=validate_cases(cases)
                if errors:
                    print("\n".join(errors),file=sys.stderr)
                    return 1
                print(f"Verified: {len(cases)}")
            else:
                content="".join(canonical(c)+"\n" for c in cases)
                if args.output:
                    args.output.write_text(content,encoding="ascii",newline="\n")
                else:
                    sys.stdout.write(content)
        elif args.command=="verify":
            from .export import verify
            print(f"Round-trip verified: {verify(args.output)}")
    except (OSError,ValueError) as error:
        print(str(error),file=sys.stderr)
        return 1
    return 0


if __name__=="__main__":
    raise SystemExit(main())
