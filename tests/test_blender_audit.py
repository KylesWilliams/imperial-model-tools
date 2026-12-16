import importlib.util
from pathlib import Path
from types import SimpleNamespace as S
import unittest

path = Path(__file__).resolve().parents[1] / "blender" / "imperial_model_audit.py"
spec = importlib.util.spec_from_file_location("imperial_blender_audit", path)
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


def fixture():
    root = S(name="root", parent=None, use_deform=True)
    hand = S(name="hand", parent=root, use_deform=True)
    arm = S(name="Rig", data=S(bones=[root, hand]))
    obj = S(type="MESH", mode="OBJECT", name="Mesh", find_armature=lambda: arm,
            vertex_groups=[S(index=0, name="root"), S(index=1, name="hand"),
                           S(index=2, name="selection")],
            material_slots=[S(material=None)],
            data=S(polygons=[object()], vertices=[
                S(groups=[S(group=0, weight=1.0)]),
                S(groups=[S(group=0, weight=0.4), S(group=1, weight=0.4)]),
                S(groups=[S(group=2, weight=1.0)]),
                S(groups=[S(group=0, weight=float("nan"))])]))
    return obj


class BlenderAuditTests(unittest.TestCase):
    def test_weights(self):
        obj = fixture()
        report = audit.audit_mesh(obj, 1)
        self.assertEqual(report["vertices"], 4)
        self.assertEqual(report["bone_count"], 2)
        self.assertEqual(report["root_bones"], ["root"])
        self.assertEqual(report["unweighted_vertices"], 2)
        self.assertEqual(report["non_normalized_vertices"], 1)
        self.assertEqual(report["vertices_over_influence_limit"], 1)
        self.assertEqual(report["invalid_weight_assignments"], 1)
        self.assertEqual(report["empty_material_slots"], 1)
        self.assertEqual(report["vertex_groups_without_deform_bone"], ["selection"])
        self.assertEqual(obj.data.vertices[1].groups[0].weight, 0.4)

    def test_static_and_invalid(self):
        obj = fixture()
        obj.find_armature = lambda: None
        result = audit.audit_mesh(obj)
        self.assertIsNone(result["armature"])
        self.assertIsNone(result["unweighted_vertices"])
        obj.mode = "EDIT"
        with self.assertRaises(ValueError):
            audit.audit_mesh(obj)
        with self.assertRaises(ValueError):
            audit.audit_mesh(None)
