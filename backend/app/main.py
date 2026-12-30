from __future__ import annotations

import os
import platform
from typing import Any

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

OLLAMA_URL = os.getenv("ROSCRIPT_OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")
DEFAULT_MODEL = os.getenv("ROSCRIPT_MODEL", "")

app = FastAPI(title="RoScript AI Local API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5173", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=20000)
    model: str | None = None


class StudioToolRequest(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    arguments: dict[str, Any] = Field(default_factory=dict)
    confirm: bool = False


async def ollama_get(path: str) -> dict[str, Any]:
    async with httpx.AsyncClient(timeout=5.0) as client:
        response = await client.get(f"{OLLAMA_URL}{path}")
        response.raise_for_status()
        return response.json()


@app.get("/api/health")
async def health() -> dict[str, Any]:
    try:
        data = await ollama_get("/api/tags")
        models = data.get("models", [])
        selected = DEFAULT_MODEL or (models[0].get("name") if models else None)
        return {"ok": True, "ollama": True, "model": selected, "studio": False}
    except (httpx.HTTPError, ValueError):
        return {"ok": True, "ollama": False, "model": None, "studio": False}



@app.get("/api/studio/status")
async def studio_status() -> dict[str, Any]:
    """Verify the configured local Roblox Studio MCP server."""
    if platform.system() != "Windows":
        return {"connected": False, "error": "The Roblox Studio MCP launcher requires Windows."}

    server = StdioServerParameters(
        command="cmd.exe",
        args=["/c", "cd /d %LOCALAPPDATA%\\Roblox && .\\mcp.bat"],
        env=dict(os.environ),
    )
    try:
        async with stdio_client(server) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()
                result = await session.list_tools()
                return {
                    "connected": True,
                    "server": "Roblox_Studio",
                    "tools": [
                        {"name": tool.name, "description": tool.description}
                        for tool in result.tools
                    ],
                }
    except Exception as exc:
        return {"connected": False, "server": "Roblox_Studio", "error": str(exc)}



def studio_server() -> StdioServerParameters:
    return StdioServerParameters(
        command="cmd.exe",
        args=["/c", "cd /d %LOCALAPPDATA%\\Roblox && .\\mcp.bat"],
        env=dict(os.environ),
    )


def is_read_only_tool(name: str) -> bool:
    # Default-deny: only known inspection operations are callable without confirmation.
    normalized = name.lower()
    safe_exact = {
        "list_roblox_studios",
        "search_game_tree",
        "inspect_instance",
        "script_search",
        "script_read",
        "script_grep",
        "get_console_output",
        "screen_capture",
    }
    return normalized in safe_exact


@app.get("/api/studio/tools")
async def studio_tools() -> dict[str, Any]:
    """Return live tool names and input schemas from the local Roblox MCP server."""
    if platform.system() != "Windows":
        raise HTTPException(status_code=501, detail="Roblox Studio MCP is supported here on Windows.")
    try:
        async with stdio_client(studio_server()) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()
                result = await session.list_tools()
                return {
                    "connected": True,
                    "tools": [
                        {
                            "name": tool.name,
                            "description": tool.description,
                            "inputSchema": tool.inputSchema,
                            "readOnly": is_read_only_tool(tool.name),
                        }
                        for tool in result.tools
                    ],
                }
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Roblox Studio MCP unavailable: {exc}") from exc


@app.post("/api/studio/tool")
async def call_studio_tool(request: StudioToolRequest) -> dict[str, Any]:
    """Call one live Studio MCP tool; mutating tools require explicit confirmation."""
    if platform.system() != "Windows":
        raise HTTPException(status_code=501, detail="Roblox Studio MCP is supported here on Windows.")
    try:
        async with stdio_client(studio_server()) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()
                available = await session.list_tools()
                selected = next((tool for tool in available.tools if tool.name == request.name), None)
                if selected is None:
                    raise HTTPException(status_code=404, detail="Unknown Roblox Studio MCP tool.")
                read_only = is_read_only_tool(selected.name)
                if not read_only and not request.confirm:
                    raise HTTPException(
                        status_code=409,
                        detail="This tool may modify the Studio project. Retry with confirm=true after user approval.",
                    )
                result = await session.call_tool(selected.name, arguments=request.arguments)
                return {
                    "ok": not bool(result.isError),
                    "tool": selected.name,
                    "readOnly": read_only,
                    "content": [
                        {"type": item.type, "text": getattr(item, "text", None)}
                        for item in result.content
                    ],
                    "structuredContent": getattr(result, "structuredContent", None),
                    "isError": result.isError,
                }
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Roblox Studio tool call failed: {exc}") from exc


@app.get("/api/models")
async def models() -> dict[str, Any]:
    try:
        data = await ollama_get("/api/tags")
        return {"models": data.get("models", [])}
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=503, detail="Ollama is not reachable at 127.0.0.1:11434") from exc


@app.post("/api/chat")
async def chat(request: ChatRequest) -> dict[str, str]:
    try:
        tags = await ollama_get("/api/tags")
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=503, detail="Start Ollama and make sure a model is installed.") from exc

    available = [item.get("name", "") for item in tags.get("models", [])]
    model = request.model or DEFAULT_MODEL or (available[0] if available else "")
    if not model:
        raise HTTPException(status_code=400, detail="No Ollama model found. Install a model first.")

    payload = {
        "model": model,
        "stream": False,
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are RoScript AI, a precise Roblox development assistant. "
                    "Help with Luau, Roblox Studio workflows, architecture, debugging, "
                    "and documentation. Never claim to have changed a Studio project "
                    "unless a connected and approved tool actually did so. Explain "
                    "potentially destructive actions and request confirmation first."
                ),
            },
            {"role": "user", "content": request.message},
        ],
        "options": {"temperature": 0.35},
    }

    try:
        async with httpx.AsyncClient(timeout=180.0) as client:
            response = await client.post(f"{OLLAMA_URL}/api/chat", json=payload)
            response.raise_for_status()
            data = response.json()
            return {"reply": data.get("message", {}).get("content", ""), "model": model}
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail="Ollama failed to generate a response.") from exc
