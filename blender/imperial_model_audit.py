"""Optional Blender add-on: inspect the active mesh without changing geometry."""
import json
import math

bl_info = {
    "name": "Imperial Model Audit",
    "author": "Imperial Open Source",
    "version": (0, 3, 0),
    "blender": (3, 6, 0),
    "location": "View3D > Sidebar > Imperial",
    "description": "Read-only mesh and armature preflight audit",
    "category": "Object",
}


def audit_mesh(obj, influence_limit=4):
    if obj is None or obj.type != "MESH":
        raise ValueError("Select a mesh object")
    if getattr(obj, "mode", "OBJECT") != "OBJECT":
        raise ValueError("Switch to Object Mode before auditing")
    if not isinstance(influence_limit, int) or not 1 <= influence_limit <= 32:
        raise ValueError("Influence limit must be between 1 and 32")
    armature = obj.find_armature()
    bones = list(armature.data.bones) if armature is not None else []
    deform_names = {bone.name for bone in bones if bone.use_deform}
    groups = {group.index: group.name for group in obj.vertex_groups}
    unweighted = excessive = non_normalized = max_influences = invalid = 0
    for vertex in obj.data.vertices:
        weights = []
        for assignment in vertex.groups:
            if groups.get(assignment.group) not in deform_names:
                continue
            weight = assignment.weight
            if not math.isfinite(weight) or not 0 <= weight <= 1:
                invalid += 1
                continue
            if weight > 1e-6:
                weights.append(weight)
        count = len(weights)
        max_influences = max(max_influences, count)
        if not count:
            unweighted += 1
        elif abs(sum(weights) - 1.0) > 0.01:
            non_normalized += 1
        if count > influence_limit:
            excessive += 1
    return {
        "object": obj.name,
        "vertices": len(obj.data.vertices),
        "polygons": len(obj.data.polygons),
        "material_slots": len(obj.material_slots),
        "empty_material_slots": sum(slot.material is None for slot in obj.material_slots),
        "armature": armature.name if armature is not None else None,
        "bone_count": len(bones),
        "deform_bones": len(deform_names),
        "root_bones": sorted(b.name for b in bones if b.parent is None),
        "vertex_groups_without_deform_bone": sorted(set(groups.values()) - deform_names),
        "unweighted_vertices": unweighted if armature is not None else None,
        "non_normalized_vertices": non_normalized if armature is not None else None,
        "vertices_over_influence_limit": excessive if armature is not None else None,
        "max_influences": max_influences if armature is not None else None,
        "invalid_weight_assignments": invalid if armature is not None else None,
        "advisory_influence_limit": influence_limit,
    }


try:
    import bpy
except ImportError:
    bpy = None


if bpy is not None:
    class IMPERIAL_OT_audit_mesh(bpy.types.Operator):
        bl_idname = "imperial.audit_mesh"
        bl_label = "Audit Active Mesh"
        bl_description = "Inspect the active mesh and print a local JSON report"

        influence_limit: bpy.props.IntProperty(
            name="Advisory influence limit", default=4, min=1, max=32)

        @classmethod
        def poll(cls, context):
            obj = context.active_object
            return obj is not None and obj.type == "MESH" and obj.mode == "OBJECT"

        def execute(self, context):
            try:
                report = audit_mesh(context.active_object, self.influence_limit)
            except ValueError as exc:
                self.report({"ERROR"}, str(exc))
                return {"CANCELLED"}
            print("[Imperial Model Audit]\n" + json.dumps(report, indent=2, ensure_ascii=False))
            if report["armature"] is None:
                self.report({"WARNING"}, "No armature found; see system console for mesh report")
            else:
                self.report({"INFO"}, f'{report["vertices"]} vertices, {report["bone_count"]} bones; see system console')
            return {"FINISHED"}


    class IMPERIAL_PT_model_audit(bpy.types.Panel):
        bl_label = "Imperial Model Audit"
        bl_idname = "IMPERIAL_PT_model_audit"
        bl_space_type = "VIEW_3D"
        bl_region_type = "UI"
        bl_category = "Imperial"

        def draw(self, context):
            self.layout.label(text="Select a mesh in Object Mode")
            self.layout.operator("imperial.audit_mesh")
            self.layout.label(text="JSON report: system console")


    _CLASSES = (IMPERIAL_OT_audit_mesh, IMPERIAL_PT_model_audit)


    def register():
        for cls in _CLASSES:
            bpy.utils.register_class(cls)


    def unregister():
        for cls in reversed(_CLASSES):
            bpy.utils.unregister_class(cls)
