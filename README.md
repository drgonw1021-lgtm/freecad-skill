# FreeCAD AI Agent Skill

🤖 让 AI 智能体完全控制 FreeCAD 的技能包。通过 TCP JSON-RPC 协议，AI 可以在 FreeCAD 的 Python 环境中执行任意代码，覆盖 FreeCAD 所有工作台的完整能力。

## 架构

```
AI Agent → MCP Server (freecad_server.py) → TCP JSON-RPC :8765 → FreeCAD Bridge → FreeCAD Python
```

- **freecad_bridge.py** — 在 FreeCAD 进程内运行的 TCP JSON-RPC 服务端
- **freecad_server.py** — 标准 MCP Server，暴露 13 个工具给 AI
- **SKILL.md** — 完整 API 参考文档，覆盖 16 个模块

## 功能覆盖

| 模块 | 能力 |
|------|------|
| 核心系统 | 文档管理、对象操作、Placement、参数表达式 |
| Part | 原始体、布尔操作、倒角圆角、镜像阵列 |
| Sketcher | 2D 草图、几何元素、完整约束系统 |
| **曲面建模** | NURBS 曲面、拉伸/旋转/放样/扫掠/偏移/缝合 |
| Part Design | 参数化特征链 (Pad/Pocket/Hole/Fillet/Chamfer) |
| Draft | 建筑辅助、线/矩形/阵列/路径阵列/文本 |
| FEM | 有限元分析、材料/网格/约束/求解 |
| Path | CNC 刀具路径、G-code 生成 |
| Assembly | 装配体、配合约束 |
| 导入导出 | STEP/STL/IGES/BREP/OBJ/DXF/SVG/OpenSCAD |
| GUI 视图 | 方向控制、截图、工作台切换、显示属性 |
| 插件开发 | 安装 Addon、自定义工作台、自定义命令 |
| 形状分析 | 体积/面积/包围盒/拓扑/惯性矩 |
| TechDraw | 工程图纸、投影视图、剖视图、尺寸标注 |
| 自动化 | 宏录制、批量操作 |
| SheetMetal | 钣金折弯/法兰 (需插件) |

## 快速开始

### 1. 启动 FreeCAD Bridge

**Headless 模式（推荐）：**
```powershell
Start-Process "D:\FreeCAD 1.1\bin\freecadcmd.exe" -ArgumentList '-c', 'exec(open(r"C:\path\to\freecad_bridge.py").read()); start_bridge(8765)'
Start-Sleep 3
```

**GUI 模式：**
在 FreeCAD Python 控制台执行：
```python
exec(open(r"C:\path\to\freecad_bridge.py").read())
start_bridge(8765)
```

### 2. 启动 MCP Server
```bash
pip install mcp
python freecad_server.py
```

### 3. 作为 Skill 使用

将 `src/SKILL.md` 复制到 agent 的 skills 目录即可，agent 会根据文档中的 API 参考组合代码通过 TCP 控制 FreeCAD。

## 安装

### OpenClaw / SkillHub
```bash
skillhub install freecad
```

### 手动安装
```bash
# 复制到全局 skills 目录
cp -r src/ ~/.openclaw/skills/freecad/
```

## 项目结构

```
freecad-skill/
├── src/                    # Skill 核心文件
│   └── SKILL.md            # 完整 API 参考 (22KB, 16 个模块)
├── bridge/                 # FreeCAD Bridge 服务端
│   └── freecad_bridge.py   # TCP JSON-RPC 服务端 (运行在 FreeCAD 内)
├── server/                 # MCP Server
│   └── freecad_server.py   # 标准 MCP Server (13 个工具)
├── examples/               # 使用示例
│   ├── basic_shapes.py     # 基础几何体
│   ├── surface_modeling.py # 曲面建模示例
│   ├── parametric.py       # 参数化设计
│   └── fem_analysis.py     # 有限元分析
├── scripts/
│   └── start.bat           # Windows 一键启动
├── LICENSE
└── README.md
```

## 依赖

- **FreeCAD** ≥ 0.21 (推荐 1.0+)
- **Python** ≥ 3.8
- **MCP SDK** (`pip install mcp`，仅 MCP Server 需要)

## 兼容性

- ✅ Windows / macOS / Linux
- ✅ FreeCAD headless (`freecadcmd`) 和 GUI 模式
- ✅ 任何支持 MCP 协议的 AI 客户端
- ✅ OpenClaw / Claude Desktop / Cursor 等

## License

MIT
