"""
参数化设计示例
通过 Bridge 执行以下代码到 FreeCAD 中
"""
EXAMPLES = '''
import PartDesign, Sketcher

# === 参数化法兰盘 ===
App.newDocument("ParametricFlange")
doc = App.activeDocument()

# 创建 Body
body = doc.addObject("PartDesign::Body", "FlangeBody")

# 创建草图 — 法兰截面
sketch = doc.addObject("Sketcher::SketchObject", "FlangeSketch")
body.addObject(sketch)
sketch.Placement = App.Placement(App.Vector(0,0,0), App.Rotation())

# 外圆
sketch.addGeometry(Sketcher.Circle(App.Vector(0,0,0), 30000), False)  # R=30mm
sketch.addGeometry(Sketcher.Circle(App.Vector(0,0,0), 20000), False)  # R=20mm
sketch.addGeometry(Sketcher.Circle(App.Vector(0,0,0), 5000), False)   # R=5mm 中心孔

# 4 个螺栓孔
for angle in [0, 90, 180, 270]:
    import math
    rad = math.radians(angle)
    cx = 25000 * math.cos(rad)
    cy = 25000 * math.sin(rad)
    sketch.addGeometry(Sketcher.Circle(App.Vector(cx, cy, 0), 3000), False)

# 参数约束
sketch.addConstraint(Sketcher.Constraint("Radius", 0, 30000))
sketch.addConstraint(Sketcher.Constraint("Radius", 1, 20000))
sketch.addConstraint(Sketcher.Constraint("Radius", 2, 5000))
for i in range(3, 7):
    sketch.addConstraint(Sketcher.Constraint("Radius", i, 3000))

doc.recompute()

# 凸台
pad = doc.addObject("PartDesign::Pad", "FlangePad")
body.addObject(pad)
pad.Sketch = sketch
pad.Length = 8
doc.recompute()

# 表达式联动 — 修改外径时法兰厚度自动变化
pad.setExpression("Length", "FlangeSketch.Constraints[0].Value / 6")
doc.recompute()

print(f"Flange created: R=30mm, 4x bolt holes, thickness linked to outer radius")
print(f"Change outer radius → thickness auto-updates via expression")
'''
