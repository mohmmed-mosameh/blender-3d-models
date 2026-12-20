"""
سكربت بناء مشهد "طاولة سفرة + طقم أدوات طعام" - Blender Python (bpy)
النشاط الأول - مساق تصميم ثلاثي الأبعاد عملي

طريقة الاستخدام:
1) افتح Blender بمشروع جديد (فايل جديد فاضي).
2) اذهب لتبويب Scripting أعلى الشاشة.
3) اضغط New لفتح ملف نصي جديد، وألصق فيه محتوى هذا السكربت كاملاً.
4) اضغط زر Run Script (أو Alt+P).
5) ارجع لتبويب Layout لترى المشهد المبني، وتابع من هناك يدويًا
   (تعديل المواد، توجيه الكاميرا، الإضاءة، ثم Render وحفظ الملف).
"""

import bpy
import math

# ============================================================
# 1) تنظيف المشهد من عناصر الفايل الافتراضي (المكعب/الإضاءة/الكاميرا)
# ============================================================
def clear_scene():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)

clear_scene()

# ============================================================
# 2) دالة مساعدة لإنشاء مادة (Material) بسرعة عبر Principled BSDF
# ============================================================
def new_material(name, base_color, roughness=0.5, metallic=0.0, transmission=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = base_color
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    # اسم مدخل الشفافية يختلف بين إصدارات Blender (قبل/بعد 4.0)
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = transmission
    elif "Transmission" in bsdf.inputs:
        bsdf.inputs["Transmission"].default_value = transmission
    return mat

def apply_mat(obj, mat):
    obj.data.materials.append(mat)

wood_mat    = new_material("Wood",    (0.22, 0.12, 0.05, 1), roughness=0.35)
ceramic_mat = new_material("Ceramic", (0.95, 0.95, 0.92, 1), roughness=0.15)
metal_mat   = new_material("Metal",   (0.8, 0.8, 0.82, 1),   roughness=0.2, metallic=1.0)
glass_mat   = new_material("Glass",   (0.9, 0.95, 1.0, 1),   roughness=0.02, transmission=1.0)
floor_mat   = new_material("Floor",   (0.5, 0.37, 0.26, 1),  roughness=0.6)

# ============================================================
# 3) الطاولة (سطح + 4 أرجل)
# ============================================================
TABLE_L, TABLE_W, TABLE_H = 1.5, 0.9, 0.75   # الطول / العرض / الارتفاع بالمتر
TOP_THICK = 0.04
LEG_SIZE = 0.06

def make_table():
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, TABLE_H - TOP_THICK / 2))
    top = bpy.context.object
    top.name = "Table_Top"
    top.scale = (TABLE_L, TABLE_W, TOP_THICK)
    bpy.ops.object.transform_apply(scale=True)
    bpy.ops.object.modifier_add(type='BEVEL')
    top.modifiers[-1].width = 0.006
    apply_mat(top, wood_mat)

    leg_h = TABLE_H - TOP_THICK
    offsets = [
        ( TABLE_L / 2 - 0.08,  TABLE_W / 2 - 0.08),
        (-TABLE_L / 2 + 0.08,  TABLE_W / 2 - 0.08),
        ( TABLE_L / 2 - 0.08, -TABLE_W / 2 + 0.08),
        (-TABLE_L / 2 + 0.08, -TABLE_W / 2 + 0.08),
    ]
    for i, (x, y) in enumerate(offsets):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, leg_h / 2))
        leg = bpy.context.object
        leg.name = f"Table_Leg_{i+1}"
        leg.scale = (LEG_SIZE, LEG_SIZE, leg_h)
        bpy.ops.object.transform_apply(scale=True)
        apply_mat(leg, wood_mat)

make_table()

TABLE_TOP_Z = TABLE_H + TOP_THICK / 2  # ارتفاع السطح الفعلي الذي توضع عليه الأدوات

# ============================================================
# 4) أدوات الطعام (تُبنى عند نقطة مرجعية محلية ثم تُنسخ/تُدار حول الطاولة)
# ============================================================
def make_plate(location):
    x, y, z = location
    bpy.ops.mesh.primitive_cylinder_add(radius=0.13, depth=0.015, location=(x, y, z + 0.0075))
    plate = bpy.context.object
    plate.name = "Plate"
    bpy.ops.object.modifier_add(type='BEVEL')
    plate.modifiers[-1].width = 0.008
    apply_mat(plate, ceramic_mat)
    return plate

def make_cup(location):
    x, y, z = location
    bpy.ops.mesh.primitive_cylinder_add(radius=0.035, depth=0.12, location=(x, y, z + 0.06))
    cup = bpy.context.object
    cup.name = "Cup"
    bpy.ops.object.modifier_add(type='BEVEL')
    cup.modifiers[-1].width = 0.003
    apply_mat(cup, glass_mat)
    return cup

def make_fork(location):
    x, y, z = location
    # المقبض
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y - 0.04, z))
    handle = bpy.context.object
    handle.scale = (0.009, 0.10, 0.003)
    bpy.ops.object.transform_apply(scale=True)
    # رأس الشوكة قبل قص الأسنان
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y + 0.075, z))
    head = bpy.context.object
    head.scale = (0.014, 0.055, 0.003)
    bpy.ops.object.transform_apply(scale=True)
    # قص فراغين ضمن الرأس لعمل 3 أسنان
    for dx in (-0.0055, 0.0055):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x + dx, y + 0.09, z))
        cutter = bpy.context.object
        cutter.scale = (0.0015, 0.05, 0.01)
        bpy.ops.object.transform_apply(scale=True)
        mod = head.modifiers.new(name="Boolean", type='BOOLEAN')
        mod.operation = 'DIFFERENCE'
        mod.object = cutter
        bpy.context.view_layer.objects.active = head
        bpy.ops.object.modifier_apply(modifier=mod.name)
        bpy.data.objects.remove(cutter, do_unlink=True)
    # دمج المقبض مع الرأس بقطعة واحدة
    bpy.ops.object.select_all(action='DESELECT')
    handle.select_set(True)
    head.select_set(True)
    bpy.context.view_layer.objects.active = head
    bpy.ops.object.join()
    fork = bpy.context.object
    fork.name = "Fork"
    apply_mat(fork, metal_mat)
    return fork

def make_knife(location):
    x, y, z = location
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y - 0.03, z))
    handle = bpy.context.object
    handle.scale = (0.011, 0.11, 0.004)
    bpy.ops.object.transform_apply(scale=True)

    bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y + 0.08, z))
    blade = bpy.context.object
    blade.scale = (0.018, 0.09, 0.002)
    bpy.ops.object.transform_apply(scale=True)
    bpy.ops.object.modifier_add(type='BEVEL')
    blade.modifiers[-1].segments = 2

    bpy.ops.object.select_all(action='DESELECT')
    handle.select_set(True)
    blade.select_set(True)
    bpy.context.view_layer.objects.active = blade
    bpy.ops.object.join()
    knife = bpy.context.object
    knife.name = "Knife"
    apply_mat(knife, metal_mat)
    return knife

def make_spoon(location):
    x, y, z = location
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y - 0.02, z))
    handle = bpy.context.object
    handle.scale = (0.009, 0.11, 0.003)
    bpy.ops.object.transform_apply(scale=True)

    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=(x, y + 0.09, z + 0.002))
    bowl = bpy.context.object
    bowl.scale = (0.018, 0.032, 0.006)
    bpy.ops.object.transform_apply(scale=True)

    bpy.ops.object.select_all(action='DESELECT')
    handle.select_set(True)
    bowl.select_set(True)
    bpy.context.view_layer.objects.active = bowl
    bpy.ops.object.join()
    spoon = bpy.context.object
    spoon.name = "Spoon"
    apply_mat(spoon, metal_mat)
    return spoon

# ============================================================
# 5) بناء طقم واحد كامل عند الأصل، ثم نسخه ودورانه لأربع جهات حول الطاولة
# ============================================================
def build_place_setting_template():
    plate = make_plate((0, 0.15, TABLE_TOP_Z))
    cup   = make_cup((0.16, 0.22, TABLE_TOP_Z))
    fork  = make_fork((-0.19, 0.15, TABLE_TOP_Z + 0.002))
    knife = make_knife((0.19, 0.15, TABLE_TOP_Z + 0.002))
    spoon = make_spoon((0.25, 0.15, TABLE_TOP_Z + 0.002))

    bpy.ops.object.empty_add(type='PLAIN_AXES', location=(0, 0, 0), radius=0.05)
    empty = bpy.context.object
    empty.name = "PlaceSetting_Template"
    for obj in (plate, cup, fork, knife, spoon):
        obj.parent = empty
    return empty

def duplicate_place_setting(template, location, rotation_z):
    bpy.ops.object.select_all(action='DESELECT')
    template.select_set(True)
    for child in template.children:
        child.select_set(True)
    bpy.context.view_layer.objects.active = template
    bpy.ops.object.duplicate()
    new_empty = bpy.context.object
    new_empty.location = location
    new_empty.rotation_euler[2] = rotation_z
    return new_empty

template = build_place_setting_template()

positions = [
    ((-0.35, -TABLE_W / 2, 0), 0),
    (( 0.35, -TABLE_W / 2, 0), 0),
    ((-0.35,  TABLE_W / 2, 0), math.pi),
    (( 0.35,  TABLE_W / 2, 0), math.pi),
]
for loc, rot in positions:
    duplicate_place_setting(template, loc, rot)

# حذف القالب الأصلي (كان في منتصف الطاولة، لا حاجة له بعد النسخ)
bpy.ops.object.select_all(action='DESELECT')
template.select_set(True)
for child in list(template.children):
    child.select_set(True)
bpy.ops.object.delete()

# ============================================================
# 6) الأرضية
# ============================================================
bpy.ops.mesh.primitive_plane_add(size=6, location=(0, 0, 0))
floor = bpy.context.object
floor.name = "Floor"
apply_mat(floor, floor_mat)

# ============================================================
# 7) الإضاءة (رئيسية + تعبئة + إضاءة عامة من الخلفية)
# ============================================================
bpy.ops.object.light_add(type='AREA', location=(1.0, -1.2, 2.2))
key = bpy.context.object
key.name = "Key_Light"
key.data.energy = 300
key.data.size = 1.5
key.rotation_euler = (math.radians(45), 0, math.radians(30))

bpy.ops.object.light_add(type='AREA', location=(-1.5, 1.0, 1.8))
fill = bpy.context.object
fill.name = "Fill_Light"
fill.data.energy = 120
fill.data.size = 2.0
fill.rotation_euler = (math.radians(60), 0, math.radians(-60))

world = bpy.data.worlds.get("World") or bpy.data.worlds.new("World")
bpy.context.scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
if bg:
    bg.inputs[0].default_value = (0.05, 0.05, 0.06, 1)
    bg.inputs[1].default_value = 0.6

# ============================================================
# 8) الكاميرا
# ============================================================
bpy.ops.object.camera_add(location=(0, -2.4, 1.9), rotation=(math.radians(63), 0, 0))
cam = bpy.context.object
cam.name = "MainCamera"
bpy.context.scene.camera = cam

# ============================================================
# 9) إعدادات الرندر
# ============================================================
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.samples = 128
scene.render.resolution_x = 1920
scene.render.resolution_y = 1080

print("=== تم بناء المشهد بنجاح: الطاولة + 4 أطقم أدوات طعام ===")
