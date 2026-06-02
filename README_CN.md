# FreeCAD AI Agent Skill

🤖 AI Agent skill for full control of FreeCAD via TCP JSON-RPC. Covers all workbenches: Part, Sketcher, Surface Modeling, Part Design, FEM, Path, Assembly, TechDraw, and more.

[中文文档](README_CN.md)

## Architecture

```
AI Agent → MCP Server → TCP JSON-RPC :8765 → FreeCAD Bridge → FreeCAD Python
```

## Features

- **16 modules** covering all FreeCAD workbenches
- **NURBS surface modeling** — create, extrude, revolve, loft, sweep, offset, stitch
- **Sketcher** — full constraint system with all geometry types
- **Parametric design** — expressions linking parameters
- **FEM analysis** — stress, thermal, fluid
- **CNC toolpath** — G-code generation
- **Plugin development** — custom workbenches and commands
- **MCP Server** — 13 tools for any MCP-compatible client

## Quick Start

### 1. Start FreeCAD Bridge

```powershell
# Headless mode
Start-Process "freecadcmd.exe" -ArgumentList '-c', 'exec(open(r"path/to/freecad_bridge.py").read()); start_bridge(8765)'
```

### 2. Use as Skill

Copy `src/SKILL.md` to your agent's skills directory. The AI will compose Python code based on the API reference and send it to FreeCAD via TCP.

## Installation

### SkillHub / OpenClaw
```bash
skillhub install freecad
```

### Manual
```bash
cp -r src/ ~/.openclaw/skills/freecad/
```

## Project Structure

```
├── src/SKILL.md              # Full API reference (16 modules, 22KB)
├── bridge/freecad_bridge.py  # TCP JSON-RPC server (runs inside FreeCAD)
├── server/freecad_server.py  # MCP Server (13 tools)
├── examples/                 # Usage examples
│   ├── basic_shapes.py       # Primitives & booleans
│   ├── surface_modeling.py   # NURBS, loft, sweep
│   ├── parametric.py         # Expressions & constraints
│   └── fem_analysis.py       # FEA setup
├── scripts/start.bat         # One-click launcher (Windows)
├── LICENSE
└── README.md
```

## Requirements

- FreeCAD ≥ 0.21 (1.0+ recommended)
- Python ≥ 3.8
- MCP SDK (`pip install mcp`, for MCP Server only)

## License

MIT
