#!/usr/bin/env python3
"""
FreeCAD MCP Server - 让 AI 智能体通过 MCP 协议控制 FreeCAD。

架构：
  AI → MCP Server (本文件) → TCP JSON-RPC → FreeCAD Bridge (运行在 FreeCAD 内部)

工具列表：
  freecad_execute    - 在 FreeCAD 中执行任意 Python 代码
  freecad_create_doc - 创建新文档
  freecad_get_objects - 列出文档中的对象
  freecad_create_box - 创建立方体
  freecad_create_cylinder - 创建圆柱体
  freecad_create_sphere - 创建球体
  freecad_create_cone - 创建圆锥体
  freecad_fuse       - 布尔合并
  freecad_cut        - 布尔切割
  freecad_export     - 导出模型 (STEP/STL/OBJ)
  freecad_screenshot - 截图当前视图
  freecad_set_view   - 设置视图方向
  freecad_get_object_info - 获取对象详细信息

安装 & 运行：
  pip install mcp
  python freecad_server.py

启动 FreeCAD Bridge：
  在 FreeCAD Python 控制台执行：
    exec(open(r'<workspace>\\freecad-mcp\\freecad_bridge.py').read())
    start_bridge(8765)

  或命令行：
    freecadcmd.exe -c "exec(open(r'<workspace>\\freecad-mcp\\freecad_bridge.py').read()); start_bridge(8765)"
"""

import json
import socket
import os
from typing import Optional, List
from pydantic import BaseModel, Field, ConfigDict
from mcp.server.fastmcp import FastMCP

# ── 初始化 ──────────────────────────────────────────────────────────

mcp = FastMCP("freecad_mcp")

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8765

# ── 连接管理 ────────────────────────────────────────────────────────

def _send_rpc(code: str, host: str = DEFAULT_HOST, port: int = DEFAULT_PORT, timeout: float = 30.0) -> dict:
    """通过 TCP 发送 JSON-RPC 请求到 FreeCAD Bridge。"""
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(timeout)
    try:
        sock.connect((host, port))
        request = json.dumps({
            "jsonrpc": "2.0",
            "method": "execute",
            "params": {"code": code},
            "id": 1,
        })
        sock.sendall((request + "\n").encode("utf-8"))

        # 读取响应（以换行分隔）
        buf = b""
        while b"\n" not in buf:
            chunk = sock.recv(65536)
            if not chunk:
                raise ConnectionError("FreeCAD Bridge closed connection unexpectedly")
            buf += chunk

        response = json.loads(buf.split(b"\n")[0].decode("utf-8"))
        return response.get("result", response)
    except ConnectionRefusedError:
        return {"success": False, "error": f"Cannot connect to FreeCAD Bridge at {host}:{port}. Is FreeCAD running with bridge.py loaded?"}
    except socket.timeout:
        return {"success": False, "error": "Request timed out. The Python code may be taking too long."}
    finally:
        sock.close()


def _safe_exec(code: str) -> dict:
    """封装 RPC 调用，处理通用错误。"""
    result = _send_rpc(code)
    if not result.get("success"):
        error_msg = result.get("error", "Unknown error")
        trace = result.get("traceback", "")
        return f"Error: {error_msg}\n{trace}" if trace else f"Error: {error_msg}"
    if "result" in result and "stdout" not in result:
        return json.dumps(_result_or_str(result["result"]), ensure_ascii=False, indent=2)
    if "stdout" in result:
        out = result["stdout"]
        err = result.get("stderr", "")
        if out and err:
            return f"{out}\n[stderr] {err}"
        return out or err or "OK"
    return "OK"


def _result_or_str(val):
    """处理 FreeCAD 对象的序列化结果。"""
    if isinstance(val, dict) and val.get("__type__") == "Vector":
        return f"Vector({val['x']}, {val['y']}, {val['z']})"
    if isinstance(val, dict) and val.get("__type__") == "Placement":
        return f"Placement(Base={_result_or_str(val['Base'])}, Rotation={_result_or_str(val['Rotation'])})"
    return val


# ── 输入模型 ────────────────────────────────────────────────────────

class ExecuteInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    code: str = Field(..., description="要在 FreeCAD Python 环境中执行的代码")
    description: Optional[str] = Field(default=None, description="代码意图描述（仅用于日志，不影响执行）")

class CreateDocInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    name: str = Field(default="Unnamed", description="文档名称")

class CreateBoxInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    name: str = Field(default="Box", description="对象名称")
    length: float = Field(default=10.0, description="长度 (X)")
    width: float = Field(default=10.0, description="宽度 (Y)")
    height: float = Field(default=10.0, description="高度 (Z)")
    position: Optional[List[float]] = Field(default=None, description="位置 [x, y, z]")

class CreateCylinderInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    name: str = Field(default="Cylinder", description="对象名称")
    radius: float = Field(default=5.0, description="半径")
    height: float = Field(default=10.0, description="高度")
    position: Optional[List[float]] = Field(default=None, description="位置 [x, y, z]")

class CreateSphereInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    name: str = Field(default="Sphere", description="对象名称")
    radius: float = Field(default=5.0, description="半径")
    position: Optional[List[float]] = Field(default=None, description="位置 [x, y, z]")

class CreateConeInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    name: str = Field(default="Cone", description="对象名称")
    radius1: float = Field(default=5.0, description="底面半径")
    radius2: float = Field(default=0.0, description="顶面半径 (0=锥体)")
    height: float = Field(default=10.0, description="高度")
    position: Optional[List[float]] = Field(default=None, description="位置 [x, y, z]")

class BooleanInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    name: str = Field(..., description="新对象名称")
    base: str = Field(..., description="基础对象名称")
    tool: str = Field(..., description="工具对象名称")
    op: str = Field(default="fuse", description="布尔操作: fuse(合并), cut(切割), common(交集)")

class ExportInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    filepath: str = Field(..., description="导出文件路径（含扩展名）")
    objects: Optional[List[str]] = Field(default=None, description="要导出的对象名称列表（默认全部）")

class ScreenshotInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    filepath: str = Field(..., description="截图保存路径 (.png)")

class SetViewInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    direction: str = Field(default="front", description="视图方向: front/back/left/right/top/bottom/iso")
    camera_distance: Optional[float] = Field(default=None, description="相机距离")

class GetObjectInfoInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    name: str = Field(..., description="对象名称")


# ── 工具定义 ────────────────────────────────────────────────────────

@mcp.tool(
    name="freecad_execute",
    annotations={"title": "Execute Python in FreeCAD", "readOnlyHint": False, "destructiveHint": False, "idempotentHint": False, "openWorldHint": False}
)
async def freecad_execute(params: ExecuteInput) -> str:
    """在 FreeCAD 的 Python 环境中执行任意代码。

    可用变量：FreeCAD, App, Part, Gui（如果 GUI 模式）
    代码在 FreeCAD 进程内执行，可以直接访问和修改文档。

    Args:
        params: 包含 code(要执行的代码) 和 description(可选的意图描述)

    Returns:
        str: 执行结果或错误信息
    """
    return _safe_exec(params.code)


@mcp.tool(
    name="freecad_create_doc",
    annotations={"title": "Create FreeCAD Document", "readOnlyHint": False, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False}
)
async def freecad_create_doc(params: CreateDocInput) -> str:
    """创建一个新的 FreeCAD 文档并激活。

    Args:
        params: 包含 name(文档名称，默认 "Unnamed")

    Returns:
        str: 操作结果
    """
    code = f'App.newDocument("{params.name}"); App.activeDocument().recompute()'
    return _safe_exec(code)


@mcp.tool(
    name="freecad_get_objects",
    annotations={"title": "List Document Objects", "readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False}
)
async def freecad_get_objects(params: ExecuteInput) -> str:
    """列出当前活动文档中的所有对象及其类型、体积等信息。

    Args:
        params: ExecuteInput（code 字段可留空）

    Returns:
        str: JSON 格式的对象列表
    """
    code = """
import json, FreeCAD as App

doc = App.activeDocument()
if doc is None:
    {"objects": [], "document": None}

objs = []
for o in doc.Objects:
    info = {"name": o.Name, "label": o.Label, "type": o.TypeId}
    try:
        info["volume"] = o.Shape.Volume
        info["area"] = o.Shape.Area
        info["shape_type"] = o.Shape.ShapeType
    except Exception:
        pass
    try:
        info["placement"] = {"x": o.Placement.Base.x, "y": o.Placement.Base.y, "z": o.Placement.Base.z}
    except Exception:
        pass
    objs.append(info)
result = {"document": doc.Name, "objects": objs}
json.dumps(result, indent=2)
"""
    return _safe_exec(code)


@mcp.tool(
    name="freecad_create_box",
    annotations={"title": "Create Box", "readOnlyHint": False, "destructiveHint": False, "idempotentHint": False, "openWorldHint": False}
)
async def freecad_create_box(params: CreateBoxInput) -> str:
    """创建一个立方体（长方体）。

    Args:
        params: CreateBoxInput (name, length, width, height, position)

    Returns:
        str: 创建结果
    """
    pos = params.position or [0, 0, 0]
    code = f"""
doc = App.activeDocument()
if doc is None:
    App.newDocument("Unnamed")
    doc = App.activeDocument()
box = doc.addObject("Part::Box", "{params.name}")
box.Length = {params.length}
box.Width = {params.width}
box.Height = {params.height}
box.Placement.Base = App.Vector({pos[0]}, {pos[1]}, {pos[2]})
doc.recompute()
f"Created box '{params.name}': {params.length} x {params.width} x {params.height} at ({pos[0]}, {pos[1]}, {pos[2]})"
"""
    return _safe_exec(code)


@mcp.tool(
    name="freecad_create_cylinder",
    annotations={"title": "Create Cylinder", "readOnlyHint": False, "destructiveHint": False, "idempotentHint": False, "openWorldHint": False}
)
async def freecad_create_cylinder(params: CreateCylinderInput) -> str:
    """创建一个圆柱体。

    Args:
        params: CreateCylinderInput (name, radius, height, position)

    Returns:
        str: 创建结果
    """
    pos = params.position or [0, 0, 0]
    code = f"""
doc = App.activeDocument()
if doc is None:
    App.newDocument("Unnamed")
    doc = App.activeDocument()
cyl = doc.addObject("Part::Cylinder", "{params.name}")
cyl.Radius = {params.radius}
cyl.Height = {params.height}
cyl.Placement.Base = App.Vector({pos[0]}, {pos[1]}, {pos[2]})
doc.recompute()
f"Created cylinder '{params.name}': radius={params.radius}, height={params.height}"
"""
    return _safe_exec(code)


@mcp.tool(
    name="freecad_create_sphere",
    annotations={"title": "Create Sphere", "readOnlyHint": False, "destructiveHint": False, "idempotentHint": False, "openWorldHint": False}
)
async def freecad_create_sphere(params: CreateSphereInput) -> str:
    """创建一个球体。

    Args:
        params: CreateSphereInput (name, radius, position)

    Returns:
        str: 创建结果
    """
    pos = params.position or [0, 0, 0]
    code = f"""
doc = App.activeDocument()
if doc is None:
    App.newDocument("Unnamed")
    doc = App.activeDocument()
sph = doc.addObject("Part::Sphere", "{params.name}")
sph.Radius = {params.radius}
sph.Placement.Base = App.Vector({pos[0]}, {pos[1]}, {pos[2]})
doc.recompute()
f"Created sphere '{params.name}': radius={params.radius}"
"""
    return _safe_exec(code)


@mcp.tool(
    name="freecad_create_cone",
    annotations={"title": "Create Cone", "readOnlyHint": False, "destructiveHint": False, "idempotentHint": False, "openWorldHint": False}
)
async def freecad_create_cone(params: CreateConeInput) -> str:
    """创建一个圆锥体。

    Args:
        params: CreateConeInput (name, radius1, radius2, height, position)

    Returns:
        str: 创建结果
    """
    pos = params.position or [0, 0, 0]
    code = f"""
doc = App.activeDocument()
if doc is None:
    App.newDocument("Unnamed")
    doc = App.activeDocument()
cone = doc.addObject("Part::Cone", "{params.name}")
cone.Radius1 = {params.radius1}
cone.Radius2 = {params.radius2}
cone.Height = {params.height}
cone.Placement.Base = App.Vector({pos[0]}, {pos[1]}, {pos[2]})
doc.recompute()
f"Created cone '{params.name}': radius1={params.radius1}, radius2={params.radius2}, height={params.height}"
"""
    return _safe_exec(code)


@mcp.tool(
    name="freecad_fuse",
    annotations={"title": "Boolean Fuse", "readOnlyHint": False, "destructiveHint": False, "idempotentHint": False, "openWorldHint": False}
)
async def freecad_fuse(params: BooleanInput) -> str:
    """布尔合并两个对象。

    Args:
        params: BooleanInput (name, base, tool, op="fuse")

    Returns:
        str: 操作结果
    """
    op_map = {"fuse": "App.activeDocument().addObject('Part::Fuse'", "cut": "App.activeDocument().addObject('Part::Cut'", "common": "App.activeDocument().addObject('Part::Common')"}
    creator = op_map.get(params.op, op_map["fuse"])
    code = f"""
doc = App.activeDocument()
obj = {creator}, "{params.name}")
obj.Base = doc.getObject("{params.base}")
obj.Tool = doc.getObject("{params.tool}")
doc.recompute()
f"{params.op} '{params.name}' created from '{params.base}' + '{params.tool}'"
"""
    return _safe_exec(code)


@mcp.tool(
    name="freecad_cut",
    annotations={"title": "Boolean Cut", "readOnlyHint": False, "destructiveHint": True, "idempotentHint": False, "openWorldHint": False}
)
async def freecad_cut(params: BooleanInput) -> str:
    """布尔切割：从基础对象中减去工具对象。

    Args:
        params: BooleanInput (name, base, tool)

    Returns:
        str: 操作结果
    """
    params_copy = params.model_copy(update={"op": "cut"})
    return await freecad_fuse(params_copy)


@mcp.tool(
    name="freecad_export",
    annotations={"title": "Export Model", "readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False}
)
async def freecad_export(params: ExportInput) -> str:
    """导出当前文档中的对象到文件。

    Args:
        params: ExportInput (filepath, objects 可选)

    Returns:
        str: 导出结果
    """
    path = params.filepath.replace("\\", "/")
    ext = os.path.splitext(path)[1].upper()

    if params.objects:
        obj_names = ", ".join(f'doc.getObject("{n}")' for n in params.objects)
        shape_code = f"shapes = [{obj_names}]"
    else:
        shape_code = "shapes = doc.Objects"

    import_map = {
        ".STEP": "import Step", ".STP": "import Step",
        ".STL": "import Mesh", ".OBJ": "import Mesh",
    }

    if ext in (".STEP", ".STP"):
        code = f"""
import Part
doc = App.activeDocument()
{shape_code}
Part.export(shapes, r"{path}")
f"Exported to {path}"
"""
    elif ext in (".STL", ".OBJ"):
        code = f"""
import Mesh
doc = App.activeDocument()
{shape_code}
Mesh.export(shapes, r"{path}")
f"Exported to {path}"
"""
    else:
        code = f"""
import Part
doc = App.activeDocument()
{shape_code}
Part.export(shapes, r"{path}")
f"Exported to {path}"
"""
    return _safe_exec(code)


@mcp.tool(
    name="freecad_screenshot",
    annotations={"title": "Take Screenshot", "readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False}
)
async def freecad_screenshot(params: ScreenshotInput) -> str:
    """截取当前 FreeCAD 视图的截图。需要 GUI 模式。

    Args:
        params: ScreenshotInput (filepath)

    Returns:
        str: 截图结果
    """
    code = f"""
import FreeCADGui as Gui
Gui.activeDocument().activeView().saveImage(r"{params.filepath}", 800, 600)
f"Screenshot saved to {params.filepath}"
"""
    return _safe_exec(code)


@mcp.tool(
    name="freecad_set_view",
    annotations={"title": "Set View Direction", "readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False}
)
async def freecad_set_view(params: SetViewInput) -> str:
    """设置 FreeCAD 3D 视图的观察方向。

    Args:
        params: SetViewInput (direction, camera_distance 可选)

    Returns:
        str: 操作结果
    """
    directions = {
        "front": "Front", "back": "Rear", "left": "Left",
        "right": "Right", "top": "Top", "bottom": "Bottom", "iso": "Iso",
    }
    d = directions.get(params.direction.lower(), "Front")
    dist_code = f'Gui.activeDocument().activeView().setCameraDistance({params.camera_distance})' if params.camera_distance else ""
    code = f"""
import FreeCADGui as Gui
Gui.activeDocument().activeView().viewOrientation("{d}")
Gui.activeDocument().activeView().viewIsometric() if "{d}" == "Iso" else None
{dist_code}
Gui.SendMsgToActiveView("ViewFit")
f"View set to {d}"
"""
    return _safe_exec(code)


@mcp.tool(
    name="freecad_get_object_info",
    annotations={"title": "Get Object Info", "readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False}
)
async def freecad_get_object_info(params: GetObjectInfoInput) -> str:
    """获取指定对象的详细信息，包括形状、体积、面积、包围盒等。

    Args:
        params: GetObjectInfoInput (name)

    Returns:
        str: JSON 格式的对象信息
    """
    code = f"""
import json, FreeCAD as App

doc = App.activeDocument()
obj = doc.getObject("{params.name}")
if obj is None:
    json.dumps({{"error": "Object '{params.name}' not found"}})

info = {{
    "name": obj.Name,
    "label": obj.Label,
    "type": obj.TypeId,
    "placement": {{
        "x": obj.Placement.Base.x,
        "y": obj.Placement.Base.y,
        "z": obj.Placement.Base.z,
    }}
}}

try:
    bb = obj.Shape.BoundBox
    info["bound_box"] = {{"x_min": bb.XMin, "y_min": bb.YMin, "z_min": bb.ZMin, "x_max": bb.XMax, "y_max": bb.YMax, "z_max": bb.ZMax}}
    info["volume"] = obj.Shape.Volume
    info["area"] = obj.Shape.Area
    info["shape_type"] = obj.Shape.ShapeType
    info["vertex_count"] = len(obj.Shape.Vertexes)
    info["edge_count"] = len(obj.Shape.Edges)
    info["face_count"] = len(obj.Shape.Faces)
except Exception as e:
    info["shape_error"] = str(e)

json.dumps(info, indent=2)
"""
    return _safe_exec(code)


# ── 资源定义 ────────────────────────────────────────────────────────

@mcp.resource("freecad://status")
async def freecad_status() -> str:
    """检查 FreeCAD Bridge 连接状态。"""
    result = _send_rpc("App.activeDocument().Name if App.activeDocument() else 'No document'")
    return json.dumps(result, indent=2)


# ── 入口 ────────────────────────────────────────────────────────────

if __name__ == "__main__":
    mcp.run()
