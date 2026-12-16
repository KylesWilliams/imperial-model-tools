"""Small, dependency-free helpers for Source model preparation."""
import json
import math
import re
from pathlib import Path, PurePosixPath

NAME = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_.-]*$")
PATH = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_./ -]*$")
MESH_EXTS = {".smd", ".dmx"}


def safe_path(value, suffixes=None):
    if not isinstance(value, str) or not PATH.fullmatch(value):
        raise ValueError(f"Invalid relative path: {value!r}")
    if any(p in ("", ".", "..") for p in value.split("/")):
        raise ValueError(f"Unsafe path: {value!r}")
    path = PurePosixPath(value)
    if suffixes and path.suffix.lower() not in suffixes:
        raise ValueError(f"Unexpected extension: {value!r}")
    return value


def safe_name(value):
    if not isinstance(value, str) or not NAME.fullmatch(value):
        raise ValueError(f"Invalid identifier: {value!r}")
    return value


def resolve_local(base, relative):
    path = (base / relative).resolve()
    if not path.is_relative_to(base.resolve()):
        raise ValueError(f"Path escapes project directory: {relative}")
    return path


def load_manifest(path):
    with Path(path).open(encoding="utf-8") as f:
        config = json.load(f)
    if not isinstance(config, dict):
        raise ValueError("Manifest must be an object")
    return config


def build_qc(config):
    """Return generated QC text and referenced mesh paths; no compilation."""
    model = safe_path(config.get("model"), {".mdl"})
    mesh = safe_path(config.get("mesh"), MESH_EXTS)
    materials = safe_path(config.get("materials"))
    surface = safe_name(config.get("surfaceprop", "default"))
    sequence = safe_path(config.get("idle", mesh), MESH_EXTS)
    static = config.get("static_prop", False)
    if not isinstance(static, bool):
        raise ValueError("static_prop must be a boolean")
    lines = [f'$modelname "{model}"', f'$body "body" "{mesh}"',
             f'$cdmaterials "{materials}/"', f'$surfaceprop "{surface}"']
    if static:
        lines.append("$staticprop")
    lines.append(f'$sequence "idle" "{sequence}" fps 30')
    refs = {mesh, sequence}
    sequences = config.get("sequences", {})
    includes = config.get("include_models", [])
    if not isinstance(sequences, dict) or len(sequences) > 128:
        raise ValueError("sequences must be an object with at most 128 entries")
    if not isinstance(includes, list) or len(includes) > 32:
        raise ValueError("include_models must be a list with at most 32 entries")
    if static and (sequences or includes):
        raise ValueError("additional animation sequences/includes are not supported for static props")
    names = {"idle"}
    for name, options in sequences.items():
        safe_name(name)
        if name.lower() in names:
            raise ValueError(f"Duplicate sequence name: {name}")
        names.add(name.lower())
        if not isinstance(options, dict) or set(options) - {"mesh", "fps", "loop"}:
            raise ValueError("invalid sequence options")
        path = safe_path(options.get("mesh"), MESH_EXTS)
        fps = options.get("fps", 30)
        loop = options.get("loop", False)
        if type(fps) not in (int, float) or not math.isfinite(fps) or not 1 <= fps <= 240:
            raise ValueError("fps must be between 1 and 240")
        if not isinstance(loop, bool):
            raise ValueError("loop must be a boolean")
        refs.add(path)
        lines.append(f'$sequence "{name}" "{path}" fps {fps:g}' + (" loop" if loop else ""))
    for included in includes:
        path = safe_path(included, {".mdl"})
        lines.append(f'$includemodel "{path}"')
    groups = config.get("bodygroups", {})
    if not isinstance(groups, dict):
        raise ValueError("bodygroups must be an object")
    for name, options in groups.items():
        safe_name(name)
        if not isinstance(options, list) or not options:
            raise ValueError(f"Bodygroup {name} must have options")
        lines += [f'$bodygroup "{name}"', '{']
        for option in options:
            if option is None:
                lines.append('    blank')
            else:
                path = safe_path(option, MESH_EXTS)
                refs.add(path)
                lines.append(f'    studio "{path}"')
        lines.append('}')
    collision = config.get("collision")
    if collision is not None:
        collision = safe_path(collision, MESH_EXTS)
        refs.add(collision)
        lines.append(f'$collisionmodel "{collision}"')
    return '\n'.join(lines) + '\n', sorted(refs)


def validate(config, base):
    _, refs = build_qc(config)
    return [f"Missing or empty mesh: {ref}" for ref in refs
            if not (p := resolve_local(Path(base), ref)).is_file() or p.stat().st_size == 0]


def inspect_tree(base):
    base = Path(base)
    if not base.is_dir():
        raise ValueError("Input directory does not exist")
    groups = {"source_meshes": [], "textures": [], "compiled_models": [], "qc": [], "other": []}
    for path in sorted(base.rglob('*')):
        if not path.is_file() or path.is_symlink():
            continue
        ext = path.suffix.lower()
        if ext in MESH_EXTS: group = "source_meshes"
        elif ext in {".vtf", ".vmt", ".png", ".tga", ".jpg", ".dds"}: group = "textures"
        elif ext in {".mdl", ".vvd", ".vtx", ".phy"}: group = "compiled_models"
        elif ext == ".qc": group = "qc"
        else: group = "other"
        groups[group].append({"path": path.relative_to(base).as_posix(), "bytes": path.stat().st_size})
    return groups


def analyze_log(text):
    rules = [
        (r"too many (?:vertices|verts|bones|materials)", "Check engine branch limits and reduce model complexity."),
        (r"(?:could not|cannot|can't|unable to) (?:load|open|find)", "Check referenced files, relative paths and export settings."),
        (r"(?:unknown|bad|invalid) (?:command|option|token)", "Review QC syntax and compiler branch support."),
        (r"(?:degenerate|concave|convex)", "Review mesh topology and collision geometry."),
        (r"(?:error|fatal)", "Review the original compiler output; this heuristic cannot diagnose every error."),
        (r"\bwarning\b", "Review this compiler warning before distributing the model."),
    ]
    results = []
    for number, line in enumerate(text.splitlines(), 1):
        for pattern, hint in rules:
            if re.search(pattern, line, re.I):
                results.append({"line": number, "message": line.strip(), "hint": hint})
                break
    return results
