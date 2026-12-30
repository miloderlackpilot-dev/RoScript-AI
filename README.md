# RoScript AI

A local-first Roblox development workspace powered by Ollama.

## Architecture

- **Frontend:** React, TypeScript and Vite.
- **Local service:** Python + FastAPI (planned).
- **Model runtime:** Ollama on the developer's machine.
- **Roblox integration:** official Roblox Studio MCP capabilities (planned).
- **Privacy:** prompts and project data are intended to stay local by default.

## Current status

The first frontend shell is in place. The status cards and chat UI are prepared for the local API, but the backend and Studio bridge are not implemented yet.

## Development

Requirements: Node.js 20+ and npm.

```bash
npm install
npm run dev
```

The Vite development server binds to 127.0.0.1:5173.

## Safety

RoScript must explain proposed file or Studio changes before applying them. Publishing, deleting assets, or executing destructive actions should require explicit confirmation.
