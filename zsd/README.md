# AI Chat Mini

A multi-turn AI chat web app with streaming output, session management, and multi-model switching.

## Features

- Multi-turn conversation with context memory
- Streaming output (typewriter effect)
- Session management (create, switch, delete, export)
- Multi-model support (any OpenAI-compatible API)
- Model switching + temperature adjustment
- Markdown rendering + code syntax highlighting
- Dark / Light theme toggle
- Responsive design (desktop + mobile)
- Docker one-click deployment

## Tech Stack

- **Backend:** Python, FastAPI, SQLite (aiosqlite), openai SDK
- **Frontend:** Vue3, TypeScript, Vite, TailwindCSS, Pinia
- **Deploy:** Docker Compose, Nginx

## Quick Start

### Prerequisites

- Python 3.11+ and Node.js 20+ (for local dev)
- OR Docker + Docker Compose (for container deploy)

### 1. Configure Models

Edit `backend/config.yaml`:

```yaml
models:
  - name: "DeepSeek Chat"
    id: "deepseek-chat"
    base_url: "https://api.deepseek.com/v1"
    api_key: "sk-your-key-here"
```

Or set env vars: `DEEPSEEK_CHAT_API_KEY=sk-xxx`

### 2a. Local Development

```bash
# Backend
cd backend
pip install -r requirements.txt
python main.py

# Frontend (new terminal)
cd frontend
npm install
npm run dev
```

Open http://localhost:5173

### 2b. Docker Deployment

```bash
docker compose up -d
```

Open http://localhost

## Project Structure

```
├── backend/         # FastAPI backend
├── frontend/        # Vue3 frontend
├── nginx/           # Nginx config
├── docker-compose.yml
└── README.md
```

## License

MIT
