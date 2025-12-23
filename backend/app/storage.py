"""
In-memory storage for MVP - will be replaced with database later
"""
from typing import Dict, Optional, List
from dataclasses import dataclass, field
from datetime import datetime
import uuid


@dataclass
class Guest:
    guest_id: str
    matches_played: int = 0
    free_matches: int = 2
    created_at: datetime = field(default_factory=datetime.now)
    
    @property
    def remaining_matches(self) -> int:
        return max(0, self.free_matches - self.matches_played)
    
    def can_play(self) -> bool:
        return self.remaining_matches > 0
    
    def use_match(self):
        self.matches_played += 1


@dataclass
class Player:
    player_id: str
    guest_id: Optional[str] = None
    is_bot: bool = False
    language: str = "python"
    
    @classmethod
    def create_bot(cls, language: str) -> "Player":
        return cls(
            player_id=f"bot_{uuid.uuid4().hex[:8]}",
            is_bot=True,
            language=language
        )


@dataclass
class Match:
    match_id: str
    player1: Player
    player2: Player
    problem_id: str
    language: str
    started_at: datetime = field(default_factory=datetime.now)
    ended_at: Optional[datetime] = None
    winner_id: Optional[str] = None
    is_active: bool = True
    
    def end_match(self, winner_id: str):
        self.ended_at = datetime.now()
        self.winner_id = winner_id
        self.is_active = False


@dataclass
class Submission:
    submission_id: str
    match_id: str
    player_id: str
    code: str
    result: str  # "ACCEPTED" or "REJECTED"
    submitted_at: datetime = field(default_factory=datetime.now)


class Storage:
    """In-memory storage singleton"""
    
    def __init__(self):
        self.guests: Dict[str, Guest] = {}
        self.matches: Dict[str, Match] = {}
        self.submissions: Dict[str, Submission] = {}
        self.player_to_match: Dict[str, str] = {}  # player_id -> match_id
    
    def create_guest(self) -> Guest:
        guest_id = f"guest_{uuid.uuid4().hex[:12]}"
        guest = Guest(guest_id=guest_id)
        self.guests[guest_id] = guest
        return guest
    
    def get_guest(self, guest_id: str) -> Optional[Guest]:
        return self.guests.get(guest_id)
    
    def create_match(self, player1: Player, player2: Player, problem_id: str, language: str) -> Match:
        match_id = f"match_{uuid.uuid4().hex[:12]}"
        match = Match(
            match_id=match_id,
            player1=player1,
            player2=player2,
            problem_id=problem_id,
            language=language
        )
        self.matches[match_id] = match
        self.player_to_match[player1.player_id] = match_id
        self.player_to_match[player2.player_id] = match_id
        return match
    
    def get_match(self, match_id: str) -> Optional[Match]:
        return self.matches.get(match_id)
    
    def get_match_by_player(self, player_id: str) -> Optional[Match]:
        match_id = self.player_to_match.get(player_id)
        if match_id:
            return self.matches.get(match_id)
        return None
    
    def create_submission(self, match_id: str, player_id: str, code: str, result: str) -> Submission:
        submission_id = f"sub_{uuid.uuid4().hex[:12]}"
        submission = Submission(
            submission_id=submission_id,
            match_id=match_id,
            player_id=player_id,
            code=code,
            result=result
        )
        self.submissions[submission_id] = submission
        return submission


# Global storage instance
storage = Storage()
