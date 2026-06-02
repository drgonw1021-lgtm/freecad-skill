---
name: freecad
description: 通过 TCP JSON-RPC 完全控制 FreeCAD，包括 3D 建模、曲面、草图、装配、FEM、插件开发等全部能力。
---

# FreeCAD 完全控制 Skill

## 通信协议

所有操作通过 TCP JSON-RPC (端口 8765) 发送 Python 代码到 FreeCAD 进程内执行。
可用变量：`FreeCAD`, `App`, `Part`, `Gui`(GUI模式)。

```python
import json, socket
def fc(code):
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(60)
    sock.connect(("127.0.0.1", 8765))
    sock.sendall((json.dumps({"jsonrpc":"2.0","method":"execute","params":{"code":code},"id":1}) + "\n").encode())
    buf = b""
    while b"\n" not in buf: buf += sock.recv(65536)
    sock.close()
    return json.loads(buf.split(b"\n")[0])["result"]
```

## 启动 FreeCAD Bridge

```powershell
# Headless 模式 (无 GUI，纯计算)
Start-Process "D:\FreeCAD 1.1\bin\freecadcmd.exe" -ArgumentList '-c', 'exec(open(r"C:\Users\WanGL\.qclaw\workspace-agent-8ec670ba\freecad-mcp\freecad_bridge.py").read()); start_bridge(8765)'
Start-Sleep 3

# GUI 模式 (有界面，支持截图/交互)
Start-Process "D:\FreeCAD 1.1\bin\freecad.exe"
# 然后在 FreeCAD Python 控制台执行:
# exec(open(r"C:\Users\WanGL\.qclaw\workspace-agent-8ec670ba\freecad-mcp\freecad_bridge.py").read())
# start_bridge(8765)
```

---

# 一、核心对象系统

## 1.1 文档管理
```python
App.newDocument("MyDoc")
doc = App.activeDocument()
doc.recompute()
doc.Name               # 文档名
doc.Label              # 显示名
doc.Objects            # 所有对象列表
App.listDocuments()    # 所有打开的文档
doc.saveAs(r"D:\path\file.FCStd")  # 保存
App.closeDocument("MyDoc")
# 打开文档
App.openDocument(r"D:\path\file.FCStd")
# 切换活动文档
App.setActiveDocument("MyDoc")
```

## 1.2 对象操作
```python
# 获取对象
obj = doc.getObject("Box")
obj.Name, obj.Label, obj.TypeId
obj.ViewObject           # 视图属性（颜色、透明度等）
obj.ViewObject.Visibility = False  # 隐藏

# 遍历文档
for obj in doc.Objects:
    print(f"{obj.Label} ({obj.TypeId})")

# 删除对象
doc.removeObject("BoxName")

# 复制对象
import Draft
Draft.clone(doc.getObject("Original"))

# 分组
grp = doc.addObject("App::DocumentObjectGroup", "Group")
grp.addObject(doc.getObject("Box"))
grp.addObject(doc.getObject("Cylinder"))
```

## 1.3 Placement (位置与旋转)
```python
App.Vector(x, y, z)                      # 向量
App.Placement(App.Vector(0,0,0), App.Rotation(App.Vector(0,0,1), 45))  # 绕Z轴旋转45度

obj.Placement.Base = App.Vector(10, 0, 0)         # 移动
obj.Placement = App.Placement(obj.Placement.Base, App.Rotation(App.Vector(0,1,0), 90))  # 旋转

# 从一个 Placement 解析
p = obj.Placement
p.Base          # 位置向量
p.Rotation      # 旋转
p.Rotation.Axis, p.Rotation.Angle  # 轴和角度(弧度)

# 组合 Placement
obj.Placement = App.Placement(App.Vector(5,5,5)) * App.Placement(App.Rotation(App.Vector(0,0,1), 3.14159/4))
```

## 1.4 表达式系统 (参数化)
```python
# 通过表达式链接参数
obj = doc.getObject("Box")
App.setActiveDocument(doc.Name)
obj.setExpression('Length', '5 * sin(45)')
obj.setExpression('Height', 'Box.Length * 2')
obj.recompute()
obj.getExpression('Length')    # 读取表达式
obj.setExpression('Length', '')  # 清除表达式
```

---

# 二、Part 工作台 — 基础几何

## 2.1 原始体
```python
doc = App.activeDocument()

box = doc.addObject("Part::Box", "Box")
box.Length, box.Width, box.Height = 20, 15, 10

cyl = doc.addObject("Part::Cylinder", "Cylinder")
cyl.Radius, cyl.Height = 5, 20

sph = doc.addObject("Part::Sphere", "Sphere")
sph.Radius = 8

cone = doc.addObject("Part::Cone", "Cone")
cone.Radius1, cone.Radius2, cone.Height = 6, 2, 15

torus = doc.addObject("Part::Torus", "Torus")
torus.MajorRadius, torus.MinorRadius = 12, 3

ellipsoid = doc.addObject("Part::Ellipsoid", "Ellipsoid")
ellipsoid.Radius1, ellipsoid.Radius2, ellipsoid.Radius3 = 10, 6, 4

prism = doc.addObject("Part::RegularPolygon", "Hexagon")
prism.Polygon, prism.Radius, prism.Circumradius = 6, 10, True

doc.recompute()
```

## 2.2 布尔操作
```python
# 合并 (Union)
fuse = doc.addObject("Part::Fuse", "Fuse")
fuse.Base = doc.getObject("Box")
fuse.Tool = doc.getObject("Cylinder")
# 或使用多对象合并
multi_fuse = doc.addObject("Part::MultiFuse", "MultiFuse")
multi_fuse.Shapes = [doc.getObject("Box"), doc.getObject("Cylinder"), doc.getObject("Sphere")]

# 切割 (Subtract)
cut = doc.addObject("Part::Cut", "Cut")
cut.Base = doc.getObject("Box")
cut.Tool = doc.getObject("Sphere")

# 交集
common = doc.addObject("Part::Common", "Common")
common.Base = doc.getObject("Box")
common.Tool = doc.getObject("Cylinder")

# 多对象交集
multi_common = doc.addObject("Part::MultiCommon", "MultiCommon")
multi_common.Shapes = [doc.getObject("A"), doc.getObject("B")]

doc.recompute()
```

## 2.3 变换特征
```python
# 倒角 (Chamfer)
chamfer = doc.addObject("Part::Chamfer", "Chamfer")
chamfer.Base = doc.getObject("Box")
chamfer.Edges = [doc.getObject("Box").Shape.Edges[0]]
chamfer.Size = 1.5

# 圆角 (Fillet)
fillet = doc.addObject("Part::Fillet", "Fillet")
fillet.Base = doc.getObject("Box")
fillet.Radius = 2.0
fillet.Edges = [doc.getObject("Box").Shape.Edges[0], doc.getObject("Box").Shape.Edges[1]]

# 镜像
mirror = doc.addObject("Part::Mirror", "Mirror")
mirror.Shape = doc.getObject("Box").Shape
mirror.Normal = App.Vector(1, 0, 0)
mirror.Base = App.Vector(0, 0, 0)

# 阵列 (线性)
array = doc.addObject("Part::LinearPattern", "Array")
array.Direction = App.Vector(1, 0, 0)
array.NumberOccurrences = 5
array.Original = doc.getObject("Box")

doc.recompute()
```

---

# 三、Sketcher 工作台 — 2D 草图与约束

## 3.1 创建草图
```python
import Sketcher

sketch = doc.addObject("Sketcher::SketchObject", "Sketch")
sketch.Placement = App.Placement(App.Vector(0, 0, 0), App.Rotation())
doc.recompute()
```

## 3.2 几何元素
```python
geo = sketch.Geometry
# 所有坐标使用微米 (mm * 1000)

# 线段: Sketcher.LineSegment(点1, 点2)
sketch.addGeometry(Sketcher.LineSegment(App.Vector(0,0,0), App.Vector(10000,0,0)), False)
sketch.addGeometry(Sketcher.LineSegment(App.Vector(10000,0,0), App.Vector(10000,10000,0)), False)

# 圆: Sketcher.Circle(圆心, 半径)
sketch.addGeometry(Sketcher.Circle(App.Vector(5000, 5000, 0), 3000), False)

# 弧: Sketcher.Arc(圆心, 起点, 终点)
sketch.addGeometry(Sketcher.Arc(App.Vector(0,0,0), App.Vector(5000,0,0), App.Vector(0,5000,0)), False)

# 椭圆
sketch.addGeometry(Sketcher.Ellipse(App.Vector(0,0,0), App.Vector(8000,0,0), App.Vector(0,5000,0)), False)

# B-样条曲线 (关键控制点)
import Part
pts = [App.Vector(0,0,0), App.Vector(5000,10000,0), App.Vector(15000,8000,0), App.Vector(20000,0,0)]
 spline = Part.BSplineCurve()
spline.buildFromPoles(pts)
sketch.addGeometry(Part.BSplineCurve(spline), False)

# 点
sketch.addGeometry(Sketcher.Point(App.Vector(0,0,0)), False)

# 抛物线/双曲线
sketch.addGeometry(Sketcher.Hyperbola(App.Vector(0,0,0), App.Vector(10000,0,0), 5000, 1.5), False)
sketch.addGeometry(Sketcher.Parabola(App.Vector(0,0,0), App.Vector(10000,0,0), 8000), False)
```

## 3.3 约束系统
```python
con = sketch.Constraints

# 水平约束 (约束线段为水平)
sketch.addConstraint(Sketcher.Constraint("Horizontal", 0))  # 第0条几何

# 垂直约束
sketch.addConstraint(Sketcher.Constraint("Vertical", 1))

# 相等约束 (两线段等长)
sketch.addConstraint(Sketcher.Constraint("Equal", 0, 1))

# 平行约束
sketch.addConstraint(Sketcher.Constraint("Parallel", 0, 1))

# 垂直约束 (两线段垂直)
sketch.addConstraint(Sketcher.Constraint("Perpendicular", 0, 1))

# 固定点 (约束到原点)
sketch.addConstraint(Sketcher.Constraint("Coincident", 0, 1, -1, 1))  # 线0的起点 = 原点

# 距离约束
sketch.addConstraint(Sketcher.Constraint("Distance", -1, App.Vector(0,0,0), 0, 1, 15000))  # 15mm

# 切线约束
sketch.addConstraint(Sketcher.Constraint("Tangent", 0, 1))

# 半径/直径约束
sketch.addConstraint(Sketcher.Constraint("Radius", 2, 5000))   # 圆的半径=5mm

doc.recompute()
```

## 3.4 从草图生成实体
```python
# 凸台 (Pad)
pad = doc.addObject("PartDesign::Pad", "Pad")
pad.Sketch = sketch
pad.Length = 10  # mm
pad.Reversed = False
doc.recompute()

# 旋转体 (Revolution)
rev = doc.addObject("PartDesign::Revolution", "Revolution")
rev.Sketch = sketch
rev.ReferenceAxis = (sketch, ["V_Axis"])  # Y轴
rev.Base = 0
rev.Angle = 360
doc.recompute()
```

---

# 四、曲面建模 — NURBS 与高级几何

## 4.1 Part 核心曲面 API
```python
import Part

# 创建 NURBS 曲面 — 从控制点网格
# makeNurbsSurface(u控制点数, v控制点数, u度数, v度数, 控制点列表, u节点, v节点, u权重, v权重)
# 控制点按行排列
poles_u0 = [App.Vector(-10,-10,0), App.Vector(0,-5,2), App.Vector(10,-10,0)]
poles_u1 = [App.Vector(-10,0,5), App.Vector(0,5,8), App.Vector(10,0,5)]
poles_u2 = [App.Vector(-10,10,0), App.Vector(0,5,2), App.Vector(10,10,0)]
poles = poles_u0 + poles_u1 + poles_u2

surf = Part.makeNurbsSurface(3, 3, 2, 2, poles,
    [0, 0, 0, 1, 1, 1],  # u knots
    [0, 0, 0, 1, 1, 1],  # v knots
    [1]*9,                # u weights
    [1]*9)                # v weights
Part.show(surf, "NurbsSurface")
```

## 4.2 拉伸曲面
```python
# 从边/线创建拉伸曲面
edge = Part.makeLine(App.Vector(0,0,0), App.Vector(10,10,0))
face = Part.Face(Part.Wire([edge]))
surf = face.extrude(App.Vector(0, 0, 10))  # 沿Z拉伸
Part.show(surf, "ExtrudedSurface")
```

## 4.3 旋转曲面
```python
wire = Part.Wire([Part.makeLine(App.Vector(5,0,0), App.Vector(10,5,0)), Part.makeLine(App.Vector(10,5,0), App.Vector(5,10,0))])
surf = Part.Surface(wire).revolve(App.Vector(0,0,0), App.Vector(0,0,1), 2*3.14159)
Part.show(surf, "RevolvedSurface")
```

## 4.4 放样曲面 (Loft)
```python
# 多个截面线生成放样曲面
shape1 = Part.makeCircle(10, App.Vector(0, 0, 0))
shape2 = Part.makeCircle(6, App.Vector(0, 0, 5))
shape3 = Part.makeCircle(10, App.Vector(0, 0, 10))
shape4 = Part.makeCircle(15, App.Vector(0, 0, 15))

loft = Part.makeLoft([shape1, shape2, shape3, shape4], solid=True)
Part.show(loft, "LoftedSurface")
```

## 4.5 扫掠曲面 (Sweep)
```python
# 沿路径扫掠截面
path = Part.makeHelix(2, 20, 8, 0)  # pitch, height, turns, start
profile = Part.makeCircle(1, App.Vector(5, 0, 0))  # 截面在偏移位置
pipe = Part.Wire([profile]).makePipe(path)
Part.show(pipe, "SweepPipe")

# 带缩放的扫掠
pipe2 = Part.Wire([profile]).makePipeShell([Part.Wire([path])], False, True)
Part.show(pipe2, "ScaledSweep")
```

## 4.6 偏移曲面
```python
face = Part.makeFace(Part.Wire(Part.makeCircle(10, App.Vector(0,0,0))))
offset_face = face.makeOffset(2.0)  # 向外偏移2mm
Part.show(offset_face, "OffsetSurface")
```

## 4.7 曲面修剪与缝合
```python
# 从曲面创建面
shell = Part.makeShell([face1, face2, face3])  # 缝合多个面为壳
solid = Part.makeSolid(shell)  # 闭合壳→实体

# 曲面相交
intersection = shape1.common(shape2)

# 曲面分割
split = shape1.cut(shape2)
```

## 4.8 线框与曲线
```python
# 样条曲线 (B-样条)
import Part
pts = [App.Vector(0,0,0), App.Vector(5,10,2), App.Vector(10,5,-3), App.Vector(15,15,0)]
spline = Part.BSplineCurve()
spline.buildFromPoles(pts, [1]*4)
spline.setPoleUParameters([0, 0.33, 0.66, 1])
Part.show(spline.toShape(), "Spline")

# 贝塞尔曲线
bezier = Part.BezierCurve()
bezier.setPoles([App.Vector(0,0,0), App.Vector(5,10,0), App.Vector(10,0,5), App.Vector(15,5,10)])
Part.show(bezier.toShape(), "Bezier")

# 组合曲线 (组合多段为一条 Wire)
e1 = Part.makeLine(App.Vector(0,0,0), App.Vector(10,0,0))
e2 = Part.Arc(App.Vector(10,0,0), App.Vector(15,5,0), App.Vector(10,10,0)).toShape()
e3 = Part.makeLine(App.Vector(10,10,0), App.Vector(0,10,0))
e4 = Part.Arc(App.Vector(0,10,0), App.Vector(-5,5,0), App.Vector(0,0,0)).toShape()
wire = Part.Wire([e1, e2, e3, e4])
Part.show(wire, "CompositeWire")
```

---

# 五、Part Design — 参数化特征建模

```python
import PartDesign

# Body
body = doc.addObject("PartDesign::Body", "Body")
doc.recompute()

# 在 Body 内创建 Pad (凸台)
sketch = doc.addObject("Sketcher::SketchObject", "Sketch")
body.addObject(sketch)
sketch.Placement = App.Placement(App.Vector(0,0,0), App.Rotation())
# ... 添加几何和约束 ...

pad = doc.addObject("PartDesign::Pad", "Pad")
body.addObject(pad)
pad.Sketch = sketch
pad.Length = 10
doc.recompute()

# Pocket (挖槽)
pocket = doc.addObject("PartDesign::Pocket", "Pocket")
body.addObject(pocket)
pocket.Sketch = sketch2
pocket.Length = 5
doc.recompute()

# Hole (孔)
hole = doc.addObject("PartDesign::Hole", "Hole")
body.addObject(hole)
hole.Sketch = sketch3
hole.Diameter = 5
hole.Depth = 10
doc.recompute()

# Fillet (圆角)
fillet = doc.addObject("PartDesign::Fillet", "Fillet")
body.addObject(fillet)
fillet.Base = pad
fillet.Edges = pad.Shape.Edges[:2]
fillet.Radius = 1.5
doc.recompute()

# Chamfer (倒角)
chamfer = doc.addObject("PartDesign::Chamfer", "Chamfer")
body.addObject(chamfer)
chamfer.Base = pad
chamfer.Edges = pad.Shape.Edges[:1]
chamfer.Size = 1.0
doc.recompute()

# Draft (拔模)
draft = doc.addObject("PartDesign::Draft", "Draft")
body.addObject(draft)
draft.Base = pad
draft.Face = pad.Shape.Faces[0]
draft.Angle = 5
doc.recompute()

# 模式切换
pad.Profile = [1, 2]  # UpToFace
pad.UpToFace = other_shape.Shape.Faces[0]
doc.recompute()
```

---

# 六、Draft 工作台 — 建筑辅助

```python
import Draft

# 线/矩形/圆/弧
Draft.makeLine(App.Vector(0,0,0), App.Vector(100,0,0))
Draft.makeRectangle(50, 30, start=App.Vector(0,0,0))
Draft.makeCircle(25)
Draft.makeArc(App.Vector(0,0,0), App.Vector(50,25,0), App.Vector(0,50,0))
Draft.makeEllipse(30, 15)
Draft.makePolygon(6, radius=20)  # 六边形
Draft.makeBSpline([App.Vector(0,0,0), App.Vector(30,40,0), App.Vector(60,10,0)])
Draft.makeBezier([App.Vector(0,0,0), App.Vector(20,50,0), App.Vector(50,30,0)])

# 文字
Draft.makeText("Hello FreeCAD", App.Vector(0,0,0))

# 变换
Draft.move(obj, App.Vector(10, 0, 0))
Draft.rotate(obj, 45, App.Vector(0,0,1))
Draft.scale(obj, App.Vector(2, 2, 1))
Draft.mirror(obj, App.Vector(1,0,0))
Draft.offset(obj, 3)

# 阵列
Draft.makeArray(obj, App.Vector(20,0,0), App.Vector(0,20,0), 3, 3)
Draft.makeCircularArray(obj, 6, 360, App.Vector(0,0,0), App.Vector(0,0,1))
Draft.makePathArray(obj, path_wire)

# 面/形状
Draft.makeFace([wire1, wire2])
Draft.makeWire([edge1, edge2, edge3])
```

---

# 七、FEM 工作台 — 有限元分析

```python
import Fem

# 创建分析容器
analysis = Fem.createAnalysis(doc, "Analysis")
doc.recompute()

# 添加材料
mat = Fem.makeMaterial(analysis, "Material")
mat.Material = ["Steel", "StructuralSteel"]
# 或自定义: mat.Material["YoungsModulus"] = "210000 MPa"

# 创建网格
mesh_obj = Fem.createMesh(analysis, "Mesh")
mesh_obj.FemMesh = Fem.readAbaqus("mesh.inp")  # 或从几何生成
# 自动网格划分
import meshutils
Fem FemMesh = meshutils.create_mesh_from_shape(shape_obj, max_size=1.0)

# 添加约束 (固定)
fem_constraint = Fem.createConstraintFixed(analysis, "Fixed")
fem_constraint.References = [(obj, "Face1")]

# 添加力载荷
fem_force = Fem.createConstraintForce(analysis, "Force")
fem_force.References = [(obj, "Face2")]
fem_force.Force = 1000  # N
fem_force.Direction = App.Vector(0, 0, -1)

# 添加压力
fem_pressure = Fem.createConstraintPressure(analysis, "Pressure")
fem_pressure.References = [(obj, "Face3")]
fem_pressure.Pressure = 0.1  # MPa

# 添加 Solver (CalculiX)
solver = Fem.createSolverCalculiX(analysis, "Solver")
solver.AnalysisType = "Static"

# 运行分析
Fem.runAnalysis(analysis)

# 查看结果
result = Fem.findAnalysisResult(analysis)
# 位移、应力等在后处理中查看
```

---

# 八、Path 工作台 — CNC 数控

```python
import Path

# 创建 Job
job = Path.create("Job", doc)

# 设置工件
stock = Path.createStock("Stock", doc)
stock.Shape = doc.getObject("Workpiece").Shape

# 创建操作
op = Path.create("Profile", "ProfileOp", doc)
op.Base = doc.getObject("Sketch")
op.ToolController = tool_controller
op.OpToolDiameter = 6.0
op.OpToolRadius = 3.0
op.StartDepth = 0.0
op.FinalDepth = -5.0
op.StepDown = 2.0

# 设置加工策略
op.HorizontalFeeds = {"rapid": 1000, "feed": 500}
op.VerticalFeeds = {"rapid": 800, "feed": 300}
op.SpindleSpeed = 5000

# 生成 G-code
Path.export(job, r"D:\output\toolpath.nc")
```

---

# 九、装配与运动

## 9.1 Assembly 工作台
```python
import Assembly

# 创建装配体
assembly = doc.addObject("Assembly::AssemblyObject", "Assembly")

# 添加零件到装配
assembly.addObject(doc.getObject("Part1"))
assembly.addObject(doc.getObject("Part2"))

# 配合约束
import Assembly as Asm
constraint = doc.addObject("Assembly::Constraint", "AlignX")
constraint.Type = "Fixed"          # 固定
# constraint.Type = "Align"         # 对齐
# constraint.Type = "Coincident"   # 重合
# constraint.Type = "Distance"      # 距离
# constraint.Type = "Angle"        # 角度
# constraint.Type = "Axial"        # 轴对齐
constraint.Object1 = doc.getObject("Part1")
constraint.SubElement1 = "Face1"
constraint.Object2 = doc.getObject("Part2")
constraint.SubElement2 = "Face3"
constraint.Value = 0  # 配合值(距离/角度)

doc.recompute()
```

---

# 十、导入导出

```python
import Part, Mesh, ImportGui

# 导出
Part.export([obj], r"D:\out\model.step")         # STEP
Part.export([obj], r"D:\out\model.iges")           # IGES
Part.export([obj], r"D:\out\model.brep")           # OpenCascade BREP
Mesh.export([obj], r"D:\out\model.stl")            # STL
Mesh.export([obj], r"D:\out\model.obj")            # OBJ
Part.export([obj], r"D:\out\model.svg")           # SVG (2D投影)

# 导入
ImportGui.insert(r"D:\in\model.step", doc.Name)   # STEP
ImportGui.insert(r"D:\in\model.stl", doc.Name)    # STL
ImportGui.insert(r"D:\in\model.iges", doc.Name)   # IGES

# 导入 IGES/STEP 并获取形状
shape = Part.read(r"D:\in\model.step")
Part.show(shape, "Imported")

# 导出为 OpenSCAD
import OpenSCAD
OpenSCAD.export([obj], r"D:\out\model.scad")

# 导入 DWG/DXF
import ImportDXF
ImportDXF.insert(r"D:\in\drawing.dxf", doc.Name)
```

---

# 十一、视图控制 (仅 GUI 模式)

```python
import FreeCADGui as Gui

# 视图方向
Gui.activeDocument().activeView().viewFront()
Gui.activeDocument().activeView().viewRear()
Gui.activeDocument().activeView().viewLeft()
Gui.activeDocument().activeView().viewRight()
Gui.activeDocument().activeView().viewTop()
Gui.activeDocument().activeView().viewBottom()
Gui.activeDocument().activeView().viewIsometric()

# 相机
Gui.activeDocument().activeView().setCameraDistance(100)
Gui.SendMsgToActiveView("ViewFit")  # 自适应缩放

# 截图
Gui.activeDocument().activeView().saveImage(r"D:\screenshot.png", 1920, 1080)

# 切换工作台
Gui.activateWorkbench("PartWorkbench")
Gui.activateWorkbench("SketcherWorkbench")
Gui.activateWorkbench("PartDesignWorkbench")
Gui.activateWorkbench("DraftWorkbench")
Gui.activateWorkbench("FEMWorkbench")
Gui.activateWorkbench("PathWorkbench")
Gui.activateWorkbench("AssemblyWorkbench")
Gui.activateWorkbench("TechDrawWorkbench")

# 对象显示属性
obj.ViewObject.ShapeColor = (1.0, 0.5, 0.0)    # RGB 0~1
obj.ViewObject.Transparency = 50                 # 0~100
obj.ViewObject.LineColor = (0.0, 0.0, 0.0)
obj.ViewObject.LineWidth = 2.0
obj.ViewObject.DisplayMode = "Flat Lines"        # Wireframe/Shaded/Flat Lines
obj.ViewObject.ShowInTree = True
obj.ViewObject.Visibility = True
```

---

# 十二、插件/模块/工作台开发

## 12.1 安装 Addon 插件
```python
# 通过 FreeCAD 内置插件管理器安装
import AddonManager
am = AddonManager.Installation()

# 安装工作台
am.install("FEM")              # FEM 工作台
am.install("Cfd")              # CFD 流体
am.install("SheetMetal")        # 钣金
am.install("Fastener")         # 紧固件
am.install("Assembly")         # 装配
am.install("Flamingo")         # 渲染
am.install("WebTools")         # Web 工具
am.install("Cables")           # 电缆布线

# 列出可用插件
print(am.getAvailableAddons())
```

## 12.2 查看已安装模块
```python
App.listModules()     # 所有已安装的 Python 模块
Gui.listWorkbenches()  # 所有工作台 (GUI模式)
```

## 12.3 创建自定义工作台
```python
# 工作台本质是一个 Python 模块，放在 Mod/ 目录下
# 在 FreeCAD 内创建并注册工作台：

import FreeCAD, FreeCADGui

class MyWorkbench(FreeCADGui.Workbench):
    MenuText = "My Custom Workbench"
    ToolTip = "Custom tools"
    Icon = """
        /* XPM 图标数据 */
        static char * my_xpm[] = {
        "16 16 2 1",
        ". c None",
        "# c #000000",
        "................",
        ".##############.",
        ...
        "................"};
    """
    toolbarName = "MyTools"
    cmds = []

    def Initialize(self):
        import my_commands
        self.appendToolbar("My Commands", [my_commands.cmdCreate])
        self.appendMenu("My Tools", [my_commands.cmdCreate])
        FreeCADGui.addCommand("my_create", my_commands.cmdCreate)

    def Activated(self):
        pass

    def Deactivated(self):
        pass

    def GetClassName(self):
        return "Gui::PythonWorkbench"

FreeCADGui.addWorkbench(MyWorkbench)
```

## 12.4 创建自定义命令
```python
import FreeCAD, FreeCADGui

class MyCreateCommand:
    def Activated(self):
        doc = FreeCAD.activeDocument()
        box = doc.addObject("Part::Box", "MyCustomBox")
        box.Length = 20
        box.recompute()

    def GetResources(self):
        return {"MenuText": "Create Custom Box", "ToolTip": "Creates a custom box"}

FreeCADGui.addCommand("my_create", MyCreateCommand())
```

## 12.5 运行时加载模块
```python
import sys, importlib
sys.path.append(r"D:\my_freecad_modules")
import my_module  # 自定义模块
```

---

# 十三、形状分析与测量

```python
shape = obj.Shape

# 属性
shape.ShapeType          # Solid, Shell, Face, Wire, Edge, Vertex, Compound
shape.Volume              # 体积 mm³
shape.Area                # 表面积 mm²
shape.Mass                # 质量 (需设置密度)
shape.CenterOfMass        # 重心

# 包围盒
bb = shape.BoundBox
bb.XMin, bb.XMax, bb.YMin, bb.YMax, bb.ZMin, bb.ZMax
bb.DiagonalLength        # 对角线长度

# 拓扑结构
len(shape.Vertexes)      # 顶点数
len(shape.Edges)         # 边数
len(shape.Faces)         # 面数
len(shape.Wires)         # 线框数
len(shape.Shells)        # 壳数
len(shape.Solids)         # 实体数

# 边信息
for edge in shape.Edges:
    print(f"Type: {edge.Curve.TypeId}")
    print(f"Length: {edge.Length}")

# 面信息
for face in shape.Faces:
    print(f"Area: {face.Area}")
    print(f"Normal: {face.normalAt(0,0)}")

# 两点距离
v1 = App.Vector(0,0,0)
v2 = App.Vector(10,10,10)
print(v1.distanceTo(v2))

# 曲线长度
total_length = sum(e.Length for e in shape.Edges)

# 惯性矩
moments = shape.MatrixOfInertia
moments.A11, moments.A22, moments.A33  # 主惯量
```

---

# 十四、TechDraw — 工程图纸

```python
import TechDraw

# 创建图纸页面
page = doc.addObject("TechDraw::DrawPage", "Page")
page.Template = App.getResourceDir() + "Mod/TechDraw/Templates/A3_Landscape.svg"

# 创建视图
base = doc.addObject("TechDraw::DrawView", "View1")
base.Source = [doc.getObject("Body")]
base.Direction = App.Vector(0, -1, 0)  # 主视图
page.addView(base)

# 投影视图
top = doc.addObject("TechDraw::DrawView", "TopView")
top.Source = [doc.getObject("Body")]
top.Direction = App.Vector(0, 0, 1)
top.X = 200
page.addView(top)

# 剖视图
section = doc.addObject("TechDraw::DrawViewSection", "Section")
section.Source = [doc.getObject("Body")]
section.Direction = App.Vector(0, -1, 0)
section.SectionDirection = App.Vector(1, 0, 0)
page.addView(section)

# 尺寸标注
dim = doc.addObject("TechDraw::DrawViewDimension", "Dimension")
dim.Type = "Distance"
dim.References = [(base, "Edge1")]
dim.Direction = "H"
base.addView(dim)

doc.recompute()
```

---

# 十五、自动化与宏

```python
# 录制的宏可直接在 Bridge 中执行
# 宏保存路径通常在: C:\Users\<用户>\AppData\Roaming\FreeCAD\Mod\

# 执行宏
FreeCAD.open(r"C:\path\to\macro.FCMacro")
exec(open(r"C:\path\to\macro.py").read())

# 批量操作模式
for i in range(10):
    box = doc.addObject("Part::Box", f"Box_{i}")
    box.Placement.Base = App.Vector(i * 15, 0, 0)
doc.recompute()
App.activeDocument().saveAs(rf"D:\output\batch_{i}.FCStd")
```

---

# 十六、SheetMetal 工作台 (需安装插件)

```python
import SheetMetal

# 折弯
bend = SheetMetal.makeBend(length=50, radius=2, angle=90, kfactor=0.5)

# 法兰
flange = SheetMetal.makeFlange(length=20, height=15, angle=90, radius=1)

# 切口
relief = SheetMetal.makeReliefCut()
```

---

# 注意事项

1. **Bridge 必须在 FreeCAD 进程中运行**，代码在 FreeCAD 的 Python 解释器中执行
2. Headless 模式 (`freecadcmd.exe`) 不支持 GUI 操作，但支持所有几何计算和导出
3. 长时间操作建议 headless 模式，避免 GUI 卡顿
4. 所有长度单位默认 mm
5. 草图坐标使用微米 (mm × 1000)
6. 大型模型操作时注意 `doc.recompute()` 的性能开销
7. 如果 FreeCAD 崩溃，需重新启动 Bridge
