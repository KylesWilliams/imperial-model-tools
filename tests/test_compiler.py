import tempfile
import unittest
from pathlib import Path
from subprocess import CompletedProcess, TimeoutExpired
from unittest.mock import patch
from imperial_model_tools.compiler import compile_qc


class CompilerTests(unittest.TestCase):
    def test_preview_and_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            qc, compiler = root / "model.qc", root / "studiomdl.exe"
            game = root / "game"
            game.mkdir()
            (game / "gameinfo.txt").touch()
            qc.touch()
            compiler.touch()
            with patch("imperial_model_tools.compiler.subprocess.run") as run:
                preview = compile_qc(qc, compiler, game, dry_run=True)
                self.assertFalse(preview["executed"])
                run.assert_not_called()
                run.return_value = CompletedProcess([], 1, b"ERROR: cannot open mesh.smd\n")
                report = compile_qc(qc, compiler, game)
                self.assertEqual(report["returncode"], 1)
                self.assertEqual(len(report["diagnostics"]), 1)
                self.assertEqual(run.call_args.args[0], preview["command"])
                self.assertEqual(run.call_args.kwargs["cwd"], qc.parent)
                run.side_effect = TimeoutExpired([], 1, output=b"WARNING: slow")
                self.assertTrue(compile_qc(qc, compiler, game, timeout=1)["timed_out"])
            with self.assertRaises(ValueError):
                compile_qc(qc, compiler, root)
