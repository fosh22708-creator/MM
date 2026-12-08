# BMW M4 Generator — إضافة بلندر بأزرار (لوحة جانبية)
# مبنية وفق مهارة blender-addon-development (Claude Agent Skills)
bl_info = {
    "name": "BMW M4 Generator",
    "author": "MM Project",
    "version": (1, 0, 0),
    "blender": (4, 2, 0),
    "location": "View3D > Sidebar > BMW M4",
    "description": "Build a BMW M4 G82 with buttons: build, paint, doors, export, render",
    "category": "Scene",
}

import bpy, math, os
from mathutils import Matrix
from bpy.props import FloatVectorProperty, FloatProperty, StringProperty, PointerProperty
from bpy.types import Operator, Panel, PropertyGroup

try:
    from . import builder
except ImportError:  # تشغيل مباشر للاختبار
    import builder

_WHEEL_MATS = {}

def _paint_materials():
    return [m for m in bpy.data.materials if m.name.startswith("Paint") and m.use_nodes]

def _apply_paint(color):
    for m in _paint_materials():
        bs = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if bs:
            bs.inputs["Base Color"].default_value = (color[0], color[1], color[2], 1.0)

def _doors():
    return [o for o in bpy.data.objects if o.name.startswith("Door_R") or o.name.startswith("Door_L")]

def _set_doors(angle_rad):
    for o in _doors():
        side = -1.0 if o.name.startswith("Door_R") else 1.0
        o.rotation_euler = (0, 0, side * angle_rad)

def _on_color(self, context):
    _apply_paint(self.paint_color)

def _on_doors(self, context):
    _set_doors(self.doors_open)

class BMW_PG_props(PropertyGroup):
    paint_color: FloatVectorProperty(
        name="لون الطلاء", subtype='COLOR', size=3, min=0.0, max=1.0,
        default=(0.845, 0.878, 0.129), update=_on_color)
    doors_open: FloatProperty(
        name="فتح الأبواب", min=0.0, max=1.2, default=0.0, subtype='ANGLE', update=_on_doors)
    export_path: StringProperty(name="ملف GLB", subtype='FILE_PATH', default="//bmw_m4.glb")
    render_path: StringProperty(name="صورة الرندر", subtype='FILE_PATH', default="//bmw_render.png")

class BMW_OT_build(Operator):
    bl_idname = "bmw.build_car"; bl_label = "🚗 بناء سيارة BMW M4"
    bl_options = {'REGISTER', 'UNDO'}
    def execute(self, context):
        names = builder.build_bmw()
        _WHEEL_MATS.clear()
        for o in bpy.data.objects:
            if o.name.startswith("Wheel_"):
                _WHEEL_MATS[o.name] = o.matrix_world.copy()
        _apply_paint(context.scene.bmw_props.paint_color)
        _set_doors(context.scene.bmw_props.doors_open)
        self.report({'INFO'}, f"تم بناء BMW M4 — {len(names)} كائن")
        return {'FINISHED'}

class BMW_OT_paint(Operator):
    bl_idname = "bmw.apply_paint"; bl_label = "🎨 تطبيق اللون"
    bl_options = {'REGISTER', 'UNDO'}
    def execute(self, context):
        if not _paint_materials():
            self.report({'WARNING'}, "ابنِ السيارة أولاً"); return {'CANCELLED'}
        _apply_paint(context.scene.bmw_props.paint_color)
        return {'FINISHED'}

class BMW_OT_doors(Operator):
    bl_idname = "bmw.toggle_doors"; bl_label = "🚪 فتح / إغلاق الأبواب"
    bl_options = {'REGISTER', 'UNDO'}
    def execute(self, context):
        p = context.scene.bmw_props
        p.doors_open = 0.0 if p.doors_open > 0.1 else 1.05
        return {'FINISHED'}

class BMW_OT_spin(Operator):
    bl_idname = "bmw.spin_wheels"; bl_label = "🔄 تدوير العجلات 45°"
    bl_options = {'REGISTER', 'UNDO'}
    angle: FloatProperty(default=45.0)
    def execute(self, context):
        if not _WHEEL_MATS:
            self.report({'WARNING'}, "ابنِ السيارة أولاً"); return {'CANCELLED'}
        for name, m0 in _WHEEL_MATS.items():
            o = bpy.data.objects.get(name)
            if not o: continue
            loc = m0.to_translation()
            t = Matrix.Translation(loc)
            o.matrix_world = t @ Matrix.Rotation(math.radians(self.angle), 4, 'Y') @ t.inverted() @ o.matrix_world
        return {'FINISHED'}

class BMW_OT_export(Operator):
    bl_idname = "bmw.export_glb"; bl_label = "📦 تصدير GLB"
    bl_options = {'REGISTER'}
    def execute(self, context):
        # إغلاق الأبواب قبل التصدير حتى لا تُحفظ مفتوحة في الملف
        context.scene.bmw_props.doors_open = 0.0
        _set_doors(0.0)
        path = bpy.path.abspath(context.scene.bmw_props.export_path)
        bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', export_apply=True, export_yup=True)
        self.report({'INFO'}, f"تم التصدير: {path}")
        return {'FINISHED'}

class BMW_OT_render(Operator):
    bl_idname = "bmw.render_studio"; bl_label = "📸 رندر ستوديو (Cycles)"
    bl_options = {'REGISTER'}
    def execute(self, context):
        scene = context.scene
        # شمس + عالم
        if not bpy.data.objects.get("BMW_Sun"):
            ld = bpy.data.lights.new("BMW_Sun", 'SUN'); ld.energy = 4
            lo = bpy.data.objects.new("BMW_Sun", ld); scene.collection.objects.link(lo)
            lo.rotation_euler = (0.7, 0.2, 0.4)
        if scene.world is None:
            scene.world = bpy.data.worlds.new("BMW_World")
        scene.world.use_nodes = True
        bg = scene.world.node_tree.nodes["Background"]
        bg.inputs[0].default_value = (0.03, 0.03, 0.04, 1); bg.inputs[1].default_value = 0.6
        # كاميرا أمامية ¾
        cam = bpy.data.objects.get("BMW_Camera")
        if cam is None:
            cd = bpy.data.cameras.new("BMW_Camera"); cam = bpy.data.objects.new("BMW_Camera", cd)
            scene.collection.objects.link(cam)
        cam.location = (6.6, -6.2, 2.0)
        from mathutils import Vector
        direction = Vector((0, 0, 0.55)) - cam.location
        cam.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
        scene.camera = cam
        scene.render.engine = 'CYCLES'
        scene.cycles.samples = 48
        scene.render.resolution_x = 1280; scene.render.resolution_y = 720
        scene.render.filepath = bpy.path.abspath(context.scene.bmw_props.render_path)
        bpy.ops.render.render(write_still=True)
        self.report({'INFO'}, "تم الرندر")
        return {'FINISHED'}

class BMW_PT_panel(Panel):
    bl_idname = "BMW_PT_panel"; bl_label = "BMW M4 Generator"
    bl_space_type = 'VIEW_3D'; bl_region_type = 'UI'; bl_category = "BMW M4"
    def draw(self, context):
        layout = self.layout
        p = context.scene.bmw_props
        layout.use_property_split = True
        layout.operator("bmw.build_car", icon='AUTO')
        layout.separator()
        layout.prop(p, "paint_color")
        layout.operator("bmw.apply_paint", icon='BRUSH_DATA')
        layout.prop(p, "doors_open", slider=True)
        layout.operator("bmw.toggle_doors", icon='DOOR')
        layout.operator("bmw.spin_wheels", icon='DRIVER_ROTATIONAL_DIFFERENCE')
        layout.separator()
        layout.prop(p, "export_path")
        layout.operator("bmw.export_glb", icon='EXPORT')
        layout.prop(p, "render_path")
        layout.operator("bmw.render_studio", icon='RENDER_STILL')

classes = (BMW_PG_props, BMW_OT_build, BMW_OT_paint, BMW_OT_doors, BMW_OT_spin, BMW_OT_export, BMW_OT_render, BMW_PT_panel)

def register():
    for c in classes: bpy.utils.register_class(c)
    bpy.types.Scene.bmw_props = PointerProperty(type=BMW_PG_props)

def unregister():
    del bpy.types.Scene.bmw_props
    for c in reversed(classes): bpy.utils.unregister_class(c)

if __name__ == "__main__":
    register()
