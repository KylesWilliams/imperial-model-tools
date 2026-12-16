"""Read-only SMD skeleton audit. Does not rig, repair or compile models."""
import re
from pathlib import Path

NODE = re.compile(r'^\s*(\d+)\s+"([^"]+)"\s+(-?\d+)\s*$')


def read_skeleton(path):
    """Read the SMD nodes section and validate its hierarchy."""
    nodes = {}
    names = set()
    active = False
    found = False
    closed = False
    with Path(path).open(encoding="utf-8-sig") as stream:
        for line in stream:
            line = line.strip()
            if not active:
                if line == "nodes":
                    active = found = True
                continue
            if line == "end":
                closed = True
                break
            if not line or line.startswith("//"):
                continue
            match = NODE.fullmatch(line)
            if not match:
                raise ValueError(f"Invalid node declaration: {line!r}")
            index, name, parent = match.groups()
            index, parent = int(index), int(parent)
            if index in nodes or name in names:
                raise ValueError("Duplicate bone ID or name")
            if parent < -1:
                raise ValueError("Invalid parent ID")
            nodes[index] = (name, parent)
            names.add(name)
            if len(nodes) > 4096:
                raise ValueError("Skeleton exceeds audit limit")
    if not found or not closed or not nodes:
        raise ValueError("Missing, empty or unterminated nodes section")
    for index, (_, parent) in nodes.items():
        if parent != -1 and parent not in nodes:
            raise ValueError(f"Bone {index} references missing parent {parent}")
    # Iterative cycle detection; avoid recursion on deeply nested hierarchies.
    done = set()
    for index in nodes:
        chain = set()
        current = index
        while current != -1 and current not in done:
            if current in chain:
                raise ValueError("Bone hierarchy contains a cycle")
            chain.add(current)
            current = nodes[current][1]
        done.update(chain)
    return {name: None if parent == -1 else nodes[parent][0]
            for name, parent in nodes.values()}


def compare_skeletons(reference, animation):
    """Compare by case-sensitive bone names and parent names, not numeric IDs."""
    a, b = read_skeleton(reference), read_skeleton(animation)
    common = a.keys() & b.keys()
    missing = sorted(a.keys() - b.keys())
    extra = sorted(b.keys() - a.keys())
    mismatch = [{"bone": name, "reference_parent": a[name], "animation_parent": b[name]}
                for name in sorted(common) if a[name] != b[name]]
    return {"reference_bones": len(a), "animation_bones": len(b),
            "missing_bones": missing, "extra_bones": extra,
            "parent_mismatches": mismatch,
            "hierarchy_matches": not (missing or extra or mismatch)}
