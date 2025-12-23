"""
Main FastAPI application with REST endpoints and WebSocket
"""
import asyncio
import json
import uuid
import os
from typing import Optional
from datetime import datetime

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from .storage import storage, Player
from .matchmaking import matchmaker, QueuedPlayer
from .problems import get_template


app = FastAPI(title="Coding Duel API", version="1.0.0")

# CORS for frontend - allow configured origins or defaults
FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:3000")
allowed_origins = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    FRONTEND_URL,
]
# Also allow any Vercel preview URLs
if "vercel.app" in FRONTEND_URL:
    allowed_origins.append("https://*.vercel.app")

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_origin_regex=r"https://.*\.vercel\.app",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============== REST Endpoints ==============

class GuestResponse(BaseModel):
    guest_id: str
    free_matches: int
    matches_played: int
    remaining: int


class GuestStatusResponse(BaseModel):
    guest_id: str
    matches_played: int
    remaining: int
    can_play: bool


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}


@app.post("/guest/start", response_model=GuestResponse)
async def start_guest():
    """Create a new guest session with 2 free matches"""
    guest = storage.create_guest()
    return GuestResponse(
        guest_id=guest.guest_id,
        free_matches=guest.free_matches,
        matches_played=guest.matches_played,
        remaining=guest.remaining_matches,
    )


@app.get("/guest/status/{guest_id}", response_model=GuestStatusResponse)
async def get_guest_status(guest_id: str):
    """Get current guest status and remaining matches"""
    guest = storage.get_guest(guest_id)
    if not guest:
        raise HTTPException(status_code=404, detail="Guest not found")
    
    return GuestStatusResponse(
        guest_id=guest.guest_id,
        matches_played=guest.matches_played,
        remaining=guest.remaining_matches,
        can_play=guest.can_play(),
    )


# ============== WebSocket Handling ==============

class ConnectionManager:
    """Manages WebSocket connections"""
    
    def __init__(self):
        self.active_connections: dict[str, WebSocket] = {}
        self.player_info: dict[str, dict] = {}  # player_id -> {guest_id, language, match_id}
    
    async def connect(self, websocket: WebSocket, player_id: str):
        await websocket.accept()
        self.active_connections[player_id] = websocket
    
    def disconnect(self, player_id: str):
        self.active_connections.pop(player_id, None)
        self.player_info.pop(player_id, None)
        # Remove from queue if still there
        matchmaker.queue.remove_player(player_id)
    
    async def send_message(self, player_id: str, message: dict):
        websocket = self.active_connections.get(player_id)
        if websocket:
            await websocket.send_json(message)
    
    def store_player_info(self, player_id: str, guest_id: Optional[str], language: str):
        self.player_info[player_id] = {
            "guest_id": guest_id,
            "language": language,
            "match_id": None,
        }


manager = ConnectionManager()


async def create_callback(player_id: str):
    """Create a callback function for sending messages to a player"""
    async def callback(message: dict):
        await manager.send_message(player_id, message)
    return callback


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """
    WebSocket endpoint for real-time game events
    
    Expected messages:
    - HELLO: {type: "HELLO", lang: "python"|"java", guest_id?: string}
    - SUBMIT: {type: "SUBMIT", match_id: string, code: string}
    """
    player_id = f"player_{uuid.uuid4().hex[:12]}"
    await manager.connect(websocket, player_id)
    
    try:
        while True:
            data = await websocket.receive_text()
            message = json.loads(data)
            msg_type = message.get("type", "").upper()
            
            if msg_type == "HELLO":
                await handle_hello(websocket, player_id, message)
            
            elif msg_type == "SUBMIT":
                await handle_submit(websocket, player_id, message)
            
            else:
                await websocket.send_json({
                    "type": "ERROR",
                    "message": f"Unknown message type: {msg_type}"
                })
    
    except WebSocketDisconnect:
        manager.disconnect(player_id)
    except Exception as e:
        manager.disconnect(player_id)
        print(f"WebSocket error: {e}")


async def handle_hello(websocket: WebSocket, player_id: str, message: dict):
    """Handle HELLO message - join queue and start matchmaking"""
    language = message.get("lang", "python").lower()
    guest_id = message.get("guest_id")
    
    # Validate guest if provided
    if guest_id:
        guest = storage.get_guest(guest_id)
        if not guest:
            await websocket.send_json({
                "type": "ERROR",
                "message": "Invalid guest ID"
            })
            return
        
        if not guest.can_play():
            await websocket.send_json({
                "type": "NEED_SIGNUP",
                "message": "You have used all your free matches. Please sign up to continue playing!",
                "matches_played": guest.matches_played,
            })
            return
    
    # Store player info
    manager.store_player_info(player_id, guest_id, language)
    
    # Create player object
    player = Player(
        player_id=player_id,
        guest_id=guest_id,
        language=language,
    )
    
    # Create callback for this player
    callback = await create_callback(player_id)
    
    # Check if there's an opponent waiting
    opponent = matchmaker.queue.find_opponent(player_id, language)
    
    if opponent:
        # Remove opponent from queue
        matchmaker.queue.remove_player(opponent.player.player_id)
        
        # Create match
        player_queued = QueuedPlayer(player=player, language=language, websocket_callback=callback)
        match = await matchmaker.create_match(player_queued, opponent, language)
        problem_info = matchmaker.get_match_problem(match.match_id)
        
        # Notify both players - always show opponent as "Player 2", hide bot identity
        match_found_msg = {
            "type": "MATCH_FOUND",
            "match_id": match.match_id,
            "opponent": {
                "name": "Player 2",
            },
            "problem": problem_info,
            "language": language,
        }
        
        await websocket.send_json(match_found_msg)
        
        # Notify opponent (they see current player as "Player 2")
        opponent_match_msg = {
            "type": "MATCH_FOUND",
            "match_id": match.match_id,
            "opponent": {
                "name": "Player 2",
            },
            "problem": problem_info,
            "language": language,
        }
        if opponent.websocket_callback:
            await opponent.websocket_callback(opponent_match_msg)
    
    else:
        # Add to queue
        matchmaker.queue.add_player(player, language, callback)
        
        # Send queue joined
        await websocket.send_json({
            "type": "QUEUE_JOINED",
            "language": language,
            "position": matchmaker.queue.get_queue_position(player_id),
            "message": "Looking for an opponent...",
        })
        
        # Start bot timeout task
        asyncio.create_task(bot_timeout_task(player_id, language))


async def bot_timeout_task(player_id: str, language: str):
    """Match player with bot if no opponent found within timeout"""
    # Wait in intervals, checking for real players periodically
    total_wait = 0
    check_interval = 2.0  # Check every 2 seconds
    max_wait = 10.0  # Total wait before bot fallback
    
    while total_wait < max_wait:
        await asyncio.sleep(check_interval)
        total_wait += check_interval
        
        # Check if player is still in queue (might have matched with real player)
        if player_id not in matchmaker.queue.player_queue_map:
            return  # Player already matched with real player or disconnected
        
        # Check if a real opponent joined during this time
        opponent = matchmaker.queue.find_opponent(player_id, language)
        if opponent and not opponent.player.is_bot:
            # Found a real player! Match them
            queued_player = matchmaker.queue.remove_player(player_id)
            if not queued_player:
                return
            
            matchmaker.queue.remove_player(opponent.player.player_id)
            
            # Create match with real player
            match = await matchmaker.create_match(queued_player, opponent, language)
            problem_info = matchmaker.get_match_problem(match.match_id)
            
            match_found_msg = {
                "type": "MATCH_FOUND",
                "match_id": match.match_id,
                "opponent": {"name": "Player 2"},
                "problem": problem_info,
                "language": language,
            }
            
            if queued_player.websocket_callback:
                await queued_player.websocket_callback(match_found_msg)
            if opponent.websocket_callback:
                await opponent.websocket_callback(match_found_msg)
            return
    
    # No real opponent found after max_wait - match with bot
    queued_player = matchmaker.queue.remove_player(player_id)
    if not queued_player:
        return  # Player already matched or disconnected
    
    # Create bot opponent (hidden from client)
    bot_player = Player.create_bot(language)
    bot_queued = QueuedPlayer(player=bot_player, language=language, websocket_callback=None)
    
    # Create match with bot
    match = await matchmaker.create_match(queued_player, bot_queued, language)
    problem_info = matchmaker.get_match_problem(match.match_id)
    
    # Notify player - hide bot identity, show as "Player 2"
    match_found_msg = {
        "type": "MATCH_FOUND",
        "match_id": match.match_id,
        "opponent": {
            "name": "Player 2",
        },
        "problem": problem_info,
        "language": language,
    }
    
    if queued_player.websocket_callback:
        await queued_player.websocket_callback(match_found_msg)


async def handle_submit(websocket: WebSocket, player_id: str, message: dict):
    """Handle SUBMIT message - submit code for judging"""
    match_id = message.get("match_id")
    code = message.get("code", "")
    
    if not match_id:
        await websocket.send_json({
            "type": "ERROR",
            "message": "match_id is required"
        })
        return
    
    result = await matchmaker.handle_submission(match_id, player_id, code)
    await websocket.send_json(result)


# ============== Init ==============

@app.on_event("startup")
async def startup_event():
    print("🎮 Coding Duel API started!")
    print("📡 WebSocket available at ws://localhost:8000/ws")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
