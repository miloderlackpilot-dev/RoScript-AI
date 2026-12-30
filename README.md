# RoScript AI

A local-first Roblox development workspace powered by Ollama.

## Architecture

- **Frontend:** React, TypeScript and Vite.
- **Local API:** Python + FastAPI on 127.0.0.1:8765.
- **Model runtime:** Ollama on 127.0.0.1:11434.
- **Roblox integration:** official Roblox Studio MCP capabilities (not connected yet).
- **Privacy:** prompts are sent to the local Ollama service; no paid AI API is required.

## Current status

- [x] React dashboard and chat interface
- [x] Local FastAPI service foundation
- [x] Ollama health and model discovery endpoints
- [x] Non-streaming local chat endpoint
- [ ] Model picker and streaming responses
- [ ] Roblox Studio MCP bridge
- [ ] Project/file tools with permission gates

## Run locally

Requirements: Windows 10/11, Python 3.10+, Node.js 20+, npm and Ollama.

1. Start Ollama and make sure at least one model is installed.
2. In the repository folder, open a terminal and run:

```bash
npm install
npm run dev
```

3. Start the backend by double-clicking `backend/run.bat`. The first run creates a Python virtual environment and installs the backend dependencies.
4. Open http://127.0.0.1:5173.

The frontend uses the local API at http://127.0.0.1:8765. The backend only binds to localhost.

## Safety

RoScript must explain proposed file or Studio changes before applying them. Publishing, deleting assets, or executing destructive actions should require explicit confirmation.
