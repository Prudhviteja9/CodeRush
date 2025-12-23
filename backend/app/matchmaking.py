"""
Matchmaking system with per-language queues and bot fallback
"""
import asyncio
import random
from typing import Dict, Optional, Callable, Awaitable
from dataclasses import dataclass, field
from datetime import datetime
import uuid

from .storage import storage, Player, Match
from .problems import get_random_problem, get_template, stub_judge


# Bot configuration - human-like timing based on problem difficulty
BOT_TIMING = {
    1: {"base_min": 12, "base_max": 18},   # Easy: 12-18 seconds
    2: {"base_min": 16, "base_max": 25},   # Medium: 16-25 seconds
    3: {"base_min": 22, "base_max": 35},   # Hard: 22-35 seconds
}

# Bot skill affects error chance and solve time
# skill 0-100: higher = faster and more accurate
DEFAULT_BOT_SKILL = 60  # Average skill - more human-like


@dataclass
class QueuedPlayer:
    player: Player
    language: str
    queued_at: datetime = field(default_factory=datetime.now)
    websocket_callback: Optional[Callable[[dict], Awaitable[None]]] = None


class MatchmakingQueue:
    """Per-language matchmaking queue"""
    
    def __init__(self):
        # language -> list of queued players
        self.queues: Dict[str, list[QueuedPlayer]] = {
            "python": [],
            "java": [],
        }
        self.player_queue_map: Dict[str, str] = {}  # player_id -> language
        self.bot_timeout = 8.0  # seconds before matching with bot
    
    def add_player(
        self, 
        player: Player, 
        language: str,
        callback: Optional[Callable[[dict], Awaitable[None]]] = None
    ) -> None:
        """Add a player to the appropriate language queue"""
        language = language.lower()
        if language not in self.queues:
            language = "python"  # Default to Python
        
        queued = QueuedPlayer(player=player, language=language, websocket_callback=callback)
        self.queues[language].append(queued)
        self.player_queue_map[player.player_id] = language
    
    def remove_player(self, player_id: str) -> Optional[QueuedPlayer]:
        """Remove a player from their queue"""
        language = self.player_queue_map.pop(player_id, None)
        if language and language in self.queues:
            for i, queued in enumerate(self.queues[language]):
                if queued.player.player_id == player_id:
                    return self.queues[language].pop(i)
        return None
    
    def find_opponent(self, player_id: str, language: str) -> Optional[QueuedPlayer]:
        """Find an opponent in the same language queue"""
        language = language.lower()
        if language not in self.queues:
            return None
        
        for queued in self.queues[language]:
            if queued.player.player_id != player_id:
                return queued
        return None
    
    def get_queue_position(self, player_id: str) -> int:
        """Get player's position in their queue (1-indexed)"""
        language = self.player_queue_map.get(player_id)
        if language and language in self.queues:
            for i, queued in enumerate(self.queues[language]):
                if queued.player.player_id == player_id:
                    return i + 1
        return 0


class MatchMaker:
    """Handles match creation and bot behavior"""
    
    def __init__(self):
        self.queue = MatchmakingQueue()
        self.active_matches: Dict[str, dict] = {}  # match_id -> match info with callbacks
        self.bot_tasks: Dict[str, list[asyncio.Task]] = {}  # match_id -> bot tasks
        self.player_states: Dict[str, dict] = {}  # match_id -> {player_id: state}
    
    async def create_match(
        self, 
        player1: QueuedPlayer, 
        player2: QueuedPlayer,
        language: str
    ) -> Match:
        """Create a match between two players"""
        # Get a random problem
        problem = get_random_problem()
        
        # Create match in storage
        match = storage.create_match(
            player1=player1.player,
            player2=player2.player,
            problem_id=problem.problem_id,
            language=language
        )
        
        # Store match info with callbacks
        self.active_matches[match.match_id] = {
            "match": match,
            "problem": problem,
            "callbacks": {
                player1.player.player_id: player1.websocket_callback,
                player2.player.player_id: player2.websocket_callback,
            },
            "difficulty": getattr(problem, 'difficulty', 1),  # Default difficulty 1
        }
        
        # Initialize player states for this match
        self.player_states[match.match_id] = {
            player1.player.player_id: "idle",
            player2.player.player_id: "idle",
        }
        
        # Use guest match if applicable
        for player in [player1.player, player2.player]:
            if player.guest_id and not player.is_bot:
                guest = storage.get_guest(player.guest_id)
                if guest:
                    guest.use_match()
        
        # If one player is a bot, schedule bot behavior (human-like)
        if player2.player.is_bot:
            self.bot_tasks[match.match_id] = []
            # Start bot behavior simulation
            task = asyncio.create_task(
                self._bot_behavior(match.match_id, player2.player.player_id, player1.player.player_id)
            )
            self.bot_tasks[match.match_id].append(task)
        
        return match
    
    async def _broadcast_opponent_status(self, match_id: str, from_player_id: str, state: str, tests_passed: int = 0, total_tests: int = 3):
        """Broadcast opponent status to the other player(s)"""
        match_info = self.active_matches.get(match_id)
        if not match_info:
            return
        
        # Update player state
        if match_id in self.player_states:
            self.player_states[match_id][from_player_id] = state
        
        # Notify other players
        for player_id, callback in match_info["callbacks"].items():
            if player_id != from_player_id and callback:
                try:
                    await callback({
                        "type": "OPPONENT_STATUS",
                        "match_id": match_id,
                        "opponent_state": state,
                    })
                    if state == "running":
                        await callback({
                            "type": "OPPONENT_TESTS",
                            "match_id": match_id,
                            "tests_passed": tests_passed,
                            "total_tests": total_tests,
                        })
                except Exception:
                    pass
    
    async def _bot_behavior(self, match_id: str, bot_player_id: str, human_player_id: str):
        """
        Simulate human-like bot behavior:
        - Start "typing" shortly after match starts
        - Show "running" before submission
        - Sometimes make mistakes (wrong answer first)
        - Vary timing based on difficulty and skill
        """
        match_info = self.active_matches.get(match_id)
        if not match_info:
            return
        
        match = match_info["match"]
        difficulty = match_info.get("difficulty", 1)
        
        # Get timing config
        timing = BOT_TIMING.get(difficulty, BOT_TIMING[1])
        base_delay = random.uniform(timing["base_min"], timing["base_max"])
        
        # Skill affects timing and accuracy (DEFAULT_BOT_SKILL = 70)
        skill = DEFAULT_BOT_SKILL
        skill_modifier = 1.0 - (skill / 200)  # skill 70 -> 0.65x time modifier
        solve_time = base_delay * skill_modifier
        
        # Error chance based on skill (lower skill = more errors)
        error_chance = (100 - skill) / 100 * 0.4  # skill 70 -> 12% error chance
        will_make_mistake = random.random() < error_chance
        
        # Phase 1: Start "typing" after a brief pause (0.5-2 seconds)
        await asyncio.sleep(random.uniform(0.5, 2.0))
        if not match.is_active:
            return
        await self._broadcast_opponent_status(match_id, bot_player_id, "typing")
        
        if will_make_mistake:
            # Phase 2a: First attempt - wrong answer
            first_attempt_time = solve_time * random.uniform(0.4, 0.6)
            await asyncio.sleep(first_attempt_time)
            if not match.is_active:
                return
            
            # Show "running" for the first attempt
            await self._broadcast_opponent_status(match_id, bot_player_id, "running", tests_passed=1, total_tests=3)
            await asyncio.sleep(random.uniform(1.0, 2.0))
            if not match.is_active:
                return
            
            # Failed attempt - go back to typing
            await self._broadcast_opponent_status(match_id, bot_player_id, "typing")
            
            # Phase 2b: Second attempt - correct
            remaining_time = solve_time * random.uniform(0.4, 0.6)
            await asyncio.sleep(remaining_time)
        else:
            # Phase 2: Normal solve - just wait for solve time
            remaining_time = solve_time - random.uniform(0.5, 2.0)
            if remaining_time > 0:
                await asyncio.sleep(remaining_time)
        
        if not match.is_active:
            return
        
        # Phase 3: Running tests
        await self._broadcast_opponent_status(match_id, bot_player_id, "running", tests_passed=2, total_tests=3)
        await asyncio.sleep(random.uniform(1.5, 3.0))
        
        if not match.is_active:
            return
        
        # Phase 4: Submit solution
        problem = match_info["problem"]
        code = get_template(problem, match.language) + "\n# Solution\nreturn result"
        
        result = stub_judge(code)
        submission = storage.create_submission(match_id, bot_player_id, code, result)
        
        # Broadcast submitted status
        await self._broadcast_opponent_status(match_id, bot_player_id, "submitted")
        
        if result == "ACCEPTED":
            match.end_match(bot_player_id)
            
            # Notify all players - hide bot identity
            for player_id, callback in match_info["callbacks"].items():
                if callback:
                    try:
                        await callback({
                            "type": "MATCH_END",
                            "match_id": match_id,
                            "winner_id": bot_player_id,
                            "is_you": player_id == bot_player_id,
                        })
                    except Exception:
                        pass
    
    async def _bot_submit(self, match_id: str, bot_player_id: str):
        """Legacy bot submit - now handled by _bot_behavior"""
        pass  # Kept for compatibility
    
    async def handle_submission(
        self, 
        match_id: str, 
        player_id: str, 
        code: str
    ) -> dict:
        """Handle a code submission"""
        match_info = self.active_matches.get(match_id)
        if not match_info:
            return {"type": "SUBMIT_RESULT", "result": "ERROR", "message": "Match not found"}
        
        match = match_info["match"]
        if not match.is_active:
            return {"type": "SUBMIT_RESULT", "result": "ERROR", "message": "Match already ended"}
        
        # Broadcast "running" status to opponent
        await self._broadcast_opponent_status(match_id, player_id, "running", tests_passed=1, total_tests=3)
        
        # Judge the code (stub for MVP)
        result = stub_judge(code)
        submission = storage.create_submission(match_id, player_id, code, result)
        
        # Broadcast "submitted" status to opponent
        await self._broadcast_opponent_status(match_id, player_id, "submitted")
        
        submit_result = {
            "type": "SUBMIT_RESULT",
            "result": result,
            "submission_id": submission.submission_id,
        }
        
        if result == "ACCEPTED":
            # Cancel bot tasks if exists
            if match_id in self.bot_tasks:
                for task in self.bot_tasks[match_id]:
                    task.cancel()
                del self.bot_tasks[match_id]
            
            # End match
            match.end_match(player_id)
            
            # Notify all players about match end - hide internal IDs
            for pid, callback in match_info["callbacks"].items():
                if callback:
                    try:
                        await callback({
                            "type": "MATCH_END",
                            "match_id": match_id,
                            "winner_id": player_id,
                            "is_you": pid == player_id,
                        })
                    except Exception:
                        pass
        
        return submit_result
    
    def get_match_problem(self, match_id: str) -> Optional[dict]:
        """Get problem details for a match"""
        match_info = self.active_matches.get(match_id)
        if match_info:
            problem = match_info["problem"]
            match = match_info["match"]
            return {
                "problem_id": problem.problem_id,
                "title": problem.title,
                "description": problem.description,
                "examples": problem.examples,
                "template": get_template(problem, match.language),
            }
        return None


# Global matchmaker instance
matchmaker = MatchMaker()
