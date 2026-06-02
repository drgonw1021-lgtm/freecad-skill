@echo off
chcp 65001 >nul 2>&1
title FreeCAD MCP Bridge Launcher
echo ============================================================
echo   FreeCAD MCP Bridge
echo   Bridge Port: 8765
echo ============================================================
echo.

:: 启动 FreeCAD (headless) 并加载 bridge
echo [1/2] Starting FreeCAD with Bridge...
start "" "D:\FreeCAD 1.1\bin\freecadcmd.exe" -c "exec(open(r'C:\Users\WanGL\.qclaw\workspace-agent-8ec670ba\freecad-mcp\freecad_bridge.py').read()); start_bridge(8765)"
timeout /t 3 /nobreak >nul

:: 启动 MCP Server
echo [2/2] Starting MCP Server...
python "C:\Users\WanGL\.qclaw\workspace-agent-8ec670ba\freecad-mcp\freecad_server.py"

pause
