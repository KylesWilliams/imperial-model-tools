import tempfile
import unittest
from pathlib import Path
from imperial_model_tools.skeleton import read_skeleton, compare_skeletons


class SkeletonTests(unittest.TestCase):
    def test_compare(self):
        with tempfile.TemporaryDirectory() as tmp:
            a, b = Path(tmp) / "a.smd", Path(tmp) / "b.smd"
            a.write_text('version 1\nnodes\n0 "root" -1\n1 "hand" 0\nend\n')
            b.write_text('version 1\nnodes\n9 "root" -1\n7 "hand" 9\nend\n')
            self.assertTrue(compare_skeletons(a, b)["hierarchy_matches"])
            b.write_text('nodes\n0 "root" -1\n1 "hand" -1\n2 "extra" 0\nend\n')
            result = compare_skeletons(a, b)
            self.assertFalse(result["hierarchy_matches"])
            self.assertEqual(result["extra_bones"], ["extra"])
            self.assertEqual(result["parent_mismatches"][0]["bone"], "hand")

    def test_invalid_hierarchies(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "invalid.smd"
            for body in ('0 "root" 4', '0 "a" 1\n1 "b" 0',
                         '0 "a" -1\n0 "b" -1', '0 "a" -1\n1 "a" 0'):
                with self.subTest(body=body), self.assertRaises(ValueError):
                    path.write_text("nodes\n" + body + "\nend\n")
                    read_skeleton(path)
