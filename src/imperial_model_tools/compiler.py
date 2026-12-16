"""Run a trusted, locally installed Source compiler on an explicit QC file."""
from pathlib import Path
import subprocess

from .core import analyze_log


def compile_qc(qc, compiler, game, *, timeout=180, dry_run=False):
    qc, compiler, game = (Path(p).resolve() for p in (qc, compiler, game))
    if qc.suffix.lower() != ".qc" or not qc.is_file():
        raise ValueError("Provide an existing QC file")
    if not compiler.is_file() or compiler.suffix.lower() in {".bat", ".cmd", ".ps1"}:
        raise ValueError("Provide a trusted local compiler executable, not a shell script")
    if not game.is_dir() or not (game / "gameinfo.txt").is_file():
        raise ValueError("Game directory must contain gameinfo.txt")
    if not isinstance(timeout, int) or not 1 <= timeout <= 1800:
        raise ValueError("Timeout must be 1-1800 seconds")
    args = [str(compiler), "-game", str(game), str(qc)]
    if dry_run:
        return {"command": args, "executed": False}
    # No shell, downloads, privilege escalation or automatic retries.
    try:
        result = subprocess.run(args, cwd=qc.parent, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, timeout=timeout, check=False)
    except subprocess.TimeoutExpired as exc:
        output = (exc.output or b"").decode("utf-8", errors="replace")
        return {"executed": True, "timed_out": True, "returncode": None,
                "output": output, "diagnostics": analyze_log(output)}
    output = result.stdout.decode("utf-8", errors="replace")
    return {"executed": True, "timed_out": False, "returncode": result.returncode,
            "output": output, "diagnostics": analyze_log(output)}
