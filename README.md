# Coding Duel 🎮⚔️

A 1v1 real-time coding duel game where players compete to solve micro-problems. First to submit an accepted solution wins!

## Features

- **Lightning Duel Mode**: Quick micro-problems, first accepted solution wins
- **Guest Play**: 2 free matches without signup
- **Language Support**: Python and Java
- **Instant Matching**: Real players prioritized, bot fallback after 10 seconds
- **Real-time**: WebSocket-based live updates with opponent status

## Quick Start (Local Development)

### Prerequisites
- Python 3.10+
- Node.js 18+

### Backend
```bash
cd backend
python -m venv venv
.\venv\Scripts\activate  # Windows
source venv/bin/activate  # Mac/Linux
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:3000

---

## 🚀 Deployment Guide

### Architecture
- **Frontend** → Vercel (free)
- **Backend** → Render (free, supports WebSockets)

### Step 1: Deploy Backend to Render

1. **Push code to GitHub** (if not already):
   ```bash
   git init
   git add .
   git commit -m "Initial commit"
   git remote add origin https://github.com/YOUR_USERNAME/coding-duel.git
   git push -u origin main
   ```

2. **Go to [render.com](https://render.com)** and sign up (free)

3. **Create New Web Service**:
   - Connect your GitHub repo
   - **Root Directory**: `backend`
   - **Runtime**: Python 3
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`

4. **Add Environment Variable**:
   - `FRONTEND_URL` = `https://your-app.vercel.app` (add after Vercel deploy)

5. **Deploy** - Note your backend URL: `https://coding-duel-api.onrender.com`

### Step 2: Deploy Frontend to Vercel

1. **Go to [vercel.com](https://vercel.com)** and sign up (free)

2. **Import your GitHub repo**

3. **Configure**:
   - **Root Directory**: `frontend`
   - **Framework Preset**: Next.js

4. **Add Environment Variables**:
   - `NEXT_PUBLIC_API_URL` = `https://coding-duel-api.onrender.com`
   - `NEXT_PUBLIC_WS_URL` = `wss://coding-duel-api.onrender.com/ws`

5. **Deploy!**

### Step 3: Update Backend CORS

Go back to Render dashboard and add:
- `FRONTEND_URL` = `https://your-app.vercel.app`

Redeploy the backend.

---

## Environment Variables

### Frontend (.env.local)
```env
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_WS_URL=ws://localhost:8000/ws
```

### Backend
```env
FRONTEND_URL=http://localhost:3000
```

---

## Project Structure

```
coding-duel/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py          # FastAPI app with REST & WebSocket
│   │   ├── matchmaking.py   # Matchmaking queue and match creation
│   │   ├── storage.py       # In-memory storage
│   │   └── problems.py      # Problem definitions
│   └── requirements.txt
└── frontend/
    ├── src/
    │   └── app/
    │       ├── layout.tsx   # Root layout
    │       ├── page.tsx     # Landing page
    │       ├── globals.css  # Global styles
    │       ├── duel/
    │       │   └── page.tsx # Duel game page
    │       └── signup/
    │           └── page.tsx # Signup wall
    ├── package.json
    ├── tailwind.config.js
    └── tsconfig.json
```

## Running the Application

### Prerequisites

- Python 3.10+
- Node.js 18+
- npm or yarn

### Backend Setup

```bash
# Navigate to backend directory
cd coding-duel/backend

# Create virtual environment (recommended)
python -m venv venv

# Activate virtual environment
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Run the server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

The backend will be available at:
- REST API: http://localhost:8000
- WebSocket: ws://localhost:8000/ws
- API Docs: http://localhost:8000/docs

### Frontend Setup

```bash
# Navigate to frontend directory
cd coding-duel/frontend

# Install dependencies
npm install

# Run development server
npm run dev
```

The frontend will be available at http://localhost:3000

## API Endpoints

### REST Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Health check |
| POST | `/guest/start` | Create guest session (returns guest_id) |
| GET | `/guest/status/{guest_id}` | Get guest match status |

### WebSocket Protocol

Connect to `ws://localhost:8000/ws`

#### Client Messages

```json
// Join matchmaking queue
{"type": "HELLO", "lang": "python", "guest_id": "guest_xxx"}

// Submit solution
{"type": "SUBMIT", "match_id": "match_xxx", "code": "def solution(): ..."}
```

#### Server Messages

```json
// Joined queue
{"type": "QUEUE_JOINED", "language": "python", "position": 1}

// Match found
{"type": "MATCH_FOUND", "match_id": "...", "opponent": {...}, "problem": {...}}

// Submission result
{"type": "SUBMIT_RESULT", "result": "ACCEPTED"}

// Match ended
{"type": "MATCH_END", "winner_id": "...", "winner_name": "...", "is_you": true}

// Need to sign up
{"type": "NEED_SIGNUP", "message": "..."}
```

## Game Flow

1. **Landing Page**: Select language (Python/Java), click "Play Now"
2. **Matchmaking**: Wait for opponent (8 sec timeout → bot match)
3. **Duel**: Both players see same problem, write code, submit
4. **Result**: First ACCEPTED submission wins

## MVP Limitations

- **Stub Judge**: Currently accepts any non-empty code (>10 chars)
- **In-Memory Storage**: Data resets on server restart
- **No Auth**: Signup form is a placeholder
- **No Persistence**: Match history not saved

## Future Enhancements

- [ ] Docker-based code judge with actual test cases
- [ ] Database storage (PostgreSQL)
- [ ] User authentication (OAuth)
- [ ] Ranked matchmaking (ELO system)
- [ ] More languages (JavaScript, Go, Rust)
- [ ] Match replay/history
- [ ] Leaderboards

## Tech Stack

- **Backend**: FastAPI, WebSocket, Python 3.10+
- **Frontend**: Next.js 14 (App Router), TypeScript, Tailwind CSS
- **Storage**: In-memory (MVP)

## License

MIT
