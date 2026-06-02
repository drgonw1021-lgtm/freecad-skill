#!/usr/bin/env python3
"""
FreeCAD Bridge - 在 FreeCAD 内部运行的 TCP JSON-RPC 服务端。

用法：
  在 FreeCAD Python 控制台中执行：
    exec(open(r'<workspace>/freecad-mcp/freecad_bridge.py').read())
    start_bridge(port=8765)

或者启动 FreeCAD 时自动加载：
  freecadcmd.exe --console -c "exec(open(r'...freecad_bridge.py').read()); start_bridge(8765)"
"""

import FreeCAD
import FreeCAD as App
import Part
import json
import socket
import threading
import traceback
import sys

_bridge_server = None

def _execute_code(code: str) -> dict:
    """在 FreeCAD 的 Python 环境中执行代码，返回结果。"""
    import io
    import contextlib

    local_vars = {"FreeCAD": FreeCAD, "App": App, "Part": Part, "Gui": None}
    try:
        import FreeCADGui
        local_vars["Gui"] = FreeCADGui
    except ImportError:
        pass

    # 如果是表达式，直接 eval
    try:
        result = eval(code, local_vars)
        return {"success": True, "result": _serialize(result), "type": "eval"}
    except SyntaxError:
        pass

    # 否则 exec
    stdout_capture = io.StringIO()
    stderr_capture = io.StringIO()
    try:
        with contextlib.redirect_stdout(stdout_capture), contextlib.redirect_stderr(stderr_capture):
            exec(code, local_vars)
        out = stdout_capture.getvalue()
        err = stderr_capture.getvalue()
        return {"success": True, "stdout": out, "stderr": err}
    except Exception as e:
        return {"success": False, "error": str(e), "traceback": traceback.format_exc()}


def _serialize(obj):
    """将 FreeCAD 对象序列化为可 JSON 化的结构。"""
    if obj is None:
        return None
    if isinstance(obj, (bool, int, float, str)):
        return obj
    if isinstance(obj, (list, tuple)):
        return [_serialize(i) for i in obj]
    if isinstance(obj, dict):
        return {k: _serialize(v) for k, v in obj.items()}
    if isinstance(obj, FreeCAD.Vector):
        return {"__type__": "Vector", "x": obj.x, "y": obj.y, "z": obj.z}
    if isinstance(obj, FreeCAD.Placement):
        return {
            "__type__": "Placement",
            "Base": _serialize(obj.Base),
            "Rotation": _serialize(obj.Rotation),
        }
    if isinstance(obj, FreeCAD.Rotation):
        return {
            "__type__": "Rotation",
            "Axis": _serialize(obj.Axis),
            "Angle": obj.Angle,
        }
    if hasattr(obj, "Shape"):
        shape = obj.Shape
        return {
            "__type__": "Feature",
            "Name": obj.Name,
            "Label": obj.Label,
            "TypeId": obj.TypeId,
            "ShapeType": shape.ShapeType if hasattr(shape, "ShapeType") else None,
            "Volume": shape.Volume if hasattr(shape, "Volume") else None,
        }
    if hasattr(obj, "ShapeType"):
        return {
            "__type__": "Shape",
            "ShapeType": obj.ShapeType,
            "Volume": obj.Volume if hasattr(obj, "Volume") else None,
            "Area": obj.Area if hasattr(obj, "Area") else None,
        }
    # Document 对象
    if hasattr(obj, "Name") and hasattr(obj, "Label"):
        return {"__type__": "AppObject", "Name": obj.Name, "Label": obj.Label}
    if hasattr(obj, "FileName"):
        return {"__type__": "Document", "Name": obj.Name, "FileName": obj.FileName}
    return str(obj)


def _handle_request(data: str) -> str:
    """处理 JSON-RPC 请求。"""
    try:
        req = json.loads(data)
    except json.JSONDecodeError as e:
        return json.dumps({"jsonrpc": "2.0", "error": {"code": -32700, "message": str(e)}, "id": None})

    method = req.get("method", "")
    params = req.get("params", {})
    req_id = req.get("id")

    if method == "execute":
        code = params.get("code", "")
        result = _execute_code(code)
        return json.dumps({"jsonrpc": "2.0", "result": result, "id": req_id})
    elif method == "ping":
        return json.dumps({"jsonrpc": "2.0", "result": "pong", "id": req_id})
    else:
        return json.dumps({"jsonrpc": "2.0", "error": {"code": -32601, "message": f"Unknown method: {method}"}, "id": req_id})


def _client_handler(conn: socket.socket, addr):
    """处理单个客户端连接。"""
    buf = b""
    try:
        while True:
            data = conn.recv(65536)
            if not data:
                break
            buf += data
            # 按换行分割处理每条消息
            while b"\n" in buf:
                line, buf = buf.split(b"\n", 1)
                line = line.strip()
                if line:
                    response = _handle_request(line.decode("utf-8"))
                    conn.sendall((response + "\n").encode("utf-8"))
    except Exception:
        pass
    finally:
        conn.close()


def start_bridge(port: int = 8765, host: str = "127.0.0.1"):
    """启动 TCP JSON-RPC 服务端。"""
    global _bridge_server
    if _bridge_server is not None:
        FreeCAD.Console.PrintWarning(f"Bridge already running on {_bridge_server.getsockname()}\n")
        return

    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((host, port))
    server.listen(5)
    server.settimeout(1.0)
    _bridge_server = server

    FreeCAD.Console.PrintMessage(f"FreeCAD Bridge started on {host}:{port}\n")

    def _accept_loop():
        while _bridge_server is not None:
            try:
                conn, addr = _bridge_server.accept()
                FreeCAD.Console.PrintMessage(f"FreeCAD Bridge: client connected from {addr}\n")
                t = threading.Thread(target=_client_handler, args=(conn, addr), daemon=True)
                t.start()
            except socket.timeout:
                continue
            except OSError:
                break

    t = threading.Thread(target=_accept_loop, daemon=True)
    t.start()


def stop_bridge():
    """停止 TCP 服务端。"""
    global _bridge_server
    if _bridge_server is not None:
        _bridge_server.close()
        _bridge_server = None
        FreeCAD.Console.PrintMessage("FreeCAD Bridge stopped.\n")
