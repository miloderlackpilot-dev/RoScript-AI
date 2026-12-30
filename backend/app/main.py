from __future__ import annotations

import os
from typing import Any

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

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
