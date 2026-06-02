"""
有限元分析示例
通过 Bridge 执行以下代码到 FreeCAD 中
"""
EXAMPLES = '''
import Fem

# === 简支梁应力分析 ===
App.newDocument("FEM_Beam")
doc = App.activeDocument()

# 创建梁几何
beam = doc.addObject("Part::Box", "Beam")
beam.Length = 100  # 100mm 长
beam.Width = 10    # 10mm 宽
beam.Height = 20   # 20mm 高
doc.recompute()

# 创建分析容器
analysis = Fem.createAnalysis(doc, "Analysis")
doc.recompute()

# 材料 — 钢
mat = Fem.makeMaterial(analysis, "Steel")
mat.Material = ["Steel", "StructuralSteel"]
# YoungsModulus: 210000 MPa, PoissonRatio: 0.3, Density: 7800 kg/m³

# 固定约束 — 左端面
fixed = Fem.createConstraintFixed(analysis, "FixedEnd")
fixed.References = [(beam, "Face6")]  # X=0 面

# 力载荷 — 右端面
force = Fem.createConstraintForce(analysis, "LoadForce")
force.References = [(beam, "Face5")]  # X=100 面
force.Force = 1000  # 1000 N
force.Direction = App.Vector(0, 0, -1)  # 向下

# 求解器
solver = Fem.createSolverCalculiX(analysis, "SolverCCX")
solver.AnalysisType = "Static"

doc.recompute()
print("FEM analysis setup complete: 100mm beam, fixed left, 1000N downward force on right")
print("Run: Fem.runAnalysis(analysis) to solve")
'''
