"""
FreeCAD 基础几何体示例
通过 Bridge 执行以下代码到 FreeCAD 中
"""
EXAMPLES = '''
# === 创建文档 ===
App.newDocument("BasicShapes")
doc = App.activeDocument()

# === 长方体 ===
box = doc.addObject("Part::Box", "Box")
box.Length, box.Width, box.Height = 20, 15, 10
box.Placement.Base = App.Vector(0, 0, 0)

# === 圆柱体 ===
cyl = doc.addObject("Part::Cylinder", "Cylinder")
cyl.Radius, cyl.Height = 5, 20
cyl.Placement.Base = App.Vector(30, 0, 0)

# === 球体 ===
sph = doc.addObject("Part::Sphere", "Sphere")
sph.Radius = 8
sph.Placement.Base = App.Vector(60, 0, 0)

# === 圆锥体 ===
cone = doc.addObject("Part::Cone", "Cone")
cone.Radius1, cone.Radius2, cone.Height = 6, 2, 15
cone.Placement.Base = App.Vector(0, 30, 0)

# === 圆环体 ===
torus = doc.addObject("Part::Torus", "Torus")
torus.MajorRadius, torus.MinorRadius = 12, 3
torus.Placement.Base = App.Vector(30, 30, 0)

# === 布尔合并 ===
fuse = doc.addObject("Part::Fuse", "Union")
fuse.Base = box
fuse.Tool = cyl

# === 布尔切割 ===
cut = doc.addObject("Part::Cut", "HollowedBox")
cut.Base = box
cut.Tool = sph

doc.recompute()
print("Created 7 objects in BasicShapes document")
'''
