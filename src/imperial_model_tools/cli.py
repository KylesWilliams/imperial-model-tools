import argparse
import json
import sys
from pathlib import Path
from .compiler import compile_qc
from .skeleton import compare_skeletons
from .core import load_manifest, build_qc, validate, inspect_tree, analyze_log


def main(argv=None):
    parser = argparse.ArgumentParser(prog="imperial-model", description="Source model preparation tools")
    sub = parser.add_subparsers(dest="command", required=True)
    qc = sub.add_parser("qc", help="Generate QC from a JSON manifest")
    qc.add_argument("manifest", type=Path)
    qc.add_argument("-o", "--output", type=Path, required=True)
    qc.add_argument("--force", action="store_true", help="Allow overwriting an existing QC")
    check = sub.add_parser("validate", help="Check manifest syntax and referenced meshes")
    check.add_argument("manifest", type=Path)
    inspect = sub.add_parser("inspect", help="List model and texture files as JSON")
    inspect.add_argument("directory", type=Path)
    log = sub.add_parser("log", help="Analyze a StudioMDL log using heuristics")
    log.add_argument("file", type=Path)
    bones = sub.add_parser("skeleton", help="Compare two SMD bone hierarchies")
    bones.add_argument("reference", type=Path)
    bones.add_argument("animation", type=Path)
    compile_parser = sub.add_parser("compile", help="Run a trusted local StudioMDL executable")
    compile_parser.add_argument("qc", type=Path)
    compile_parser.add_argument("--compiler", type=Path, required=True)
    compile_parser.add_argument("--game", type=Path, required=True)
    compile_parser.add_argument("--timeout", type=int, default=180)
    compile_parser.add_argument("--execute", action="store_true", help="Allow compiler to write into the game directory; use staging only")
    args = parser.parse_args(argv)
    try:
        if args.command in {"qc", "validate"}:
            config = load_manifest(args.manifest)
            if args.command == "validate":
                problems = validate(config, args.manifest.parent)
                for problem in problems:
                    print(problem, file=sys.stderr)
                if not problems:
                    print("Manifest and referenced mesh files passed basic checks.")
                return int(bool(problems))
            content, _ = build_qc(config)
            if args.output.resolve().parent != args.manifest.resolve().parent:
                raise ValueError("QC output must be beside the manifest")
            if args.output.suffix.lower() != ".qc":
                raise ValueError("Output must have .qc extension")
            with args.output.open("w" if args.force else "x", encoding="utf-8") as f:
                f.write(content)
            print(f"Wrote {args.output}")
        elif args.command == "compile":
            report = compile_qc(args.qc, args.compiler, args.game,
                                timeout=args.timeout, dry_run=not args.execute)
            print(json.dumps(report, indent=2))
            return int(report["executed"] and (report["timed_out"] or report["returncode"] != 0))
        elif args.command == "skeleton":
            report = compare_skeletons(args.reference, args.animation)
            print(json.dumps(report, indent=2))
            return int(not report["hierarchy_matches"])
        elif args.command == "inspect":
            print(json.dumps(inspect_tree(args.directory), indent=2))
        else:
            print(json.dumps(analyze_log(args.file.read_text(encoding="utf-8", errors="replace")), indent=2))
        return 0
    except (OSError, ValueError, TypeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
