"""
曲面建模示例
通过 Bridge 执行以下代码到 FreeCAD 中
"""
EXAMPLES = '''
import Part

# === 1. NURBS 曲面 (3x3 控制点网格) ===
poles = [
    App.Vector(-10,-10, 0), App.Vector( 0,-5, 3), App.Vector(10,-10, 0),
    App.Vector(-10,  0, 5), App.Vector( 0, 5,10), App.Vector(10,  0, 5),
    App.Vector(-10, 10, 0), App.Vector( 0, 5, 3), App.Vector(10, 10, 0),
]
nurbs = Part.makeNurbsSurface(3, 3, 2, 2, poles,
    [0,0,0,1,1,1], [0,0,0,1,1,1],
    [1]*9, [1]*9)
Part.show(nurbs, "NurbsSurface")

# === 2. 放样曲面 (多截面) ===
shape1 = Part.makeCircle(10, App.Vector(0,0,0))
shape2 = Part.makeCircle(5,  App.Vector(0,0,8))
shape3 = Part.makeEllipse(8, 5, App.Vector(0,0,16))
shape4 = Part.makeCircle(10, App.Vector(0,0,24))
loft = Part.makeLoft([shape1, shape2, shape3, shape4], solid=True)
Part.show(loft, "LoftedBody")

# === 3. 扫掠曲面 (螺旋管道) ===
helix = Part.makeHelix(2, 30, 6, 0)
profile = Part.makeCircle(1.5, App.Vector(5, 0, 0))
pipe = Part.Wire([profile]).makePipe(helix)
Part.show(pipe, "HelixPipe")

# === 4. 旋转曲面 ===
# 用线段轮廓绕轴旋转
wire = Part.Wire([
    Part.makeLine(App.Vector(3,0,0), App.Vector(5,0,2)),
    Part.makeLine(App.Vector(5,0,2), App.Vector(3,0,4)),
])
revolved = Part.Wire(wire.Edges[:]).makePipe(
    Part.makeCircle(3, App.Vector(0,0,0)))  # 圆形路径
Part.show(revolved, "RevolvedSurface")

# === 5. 偏移曲面 ===
face = Part.makeFace(Part.Wire(Part.makeCircle(10)))
offset = face.makeOffset(2.0)
Part.show(offset, "OffsetSurface")

# === 6. B-样条曲线 ===
pts = [App.Vector(0,0,0), App.Vector(5,12,3), App.Vector(12,8,-2), App.Vector(18,15,0)]
spline = Part.BSplineCurve()
spline.buildFromPoles(pts)
Part.show(spline.toShape(), "BSplineCurve")

print("Created 6 surface/curve objects")
'''
