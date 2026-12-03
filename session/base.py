from abc import ABC, abstractmethod
from datetime import datetime, timezone
from .exceptions import ValidationError, InvalidStateTransitionError


class GameSessionBase(ABC):
    VALID_STATUSES = ("queued", "running", "paused", "finished")
    ALLOWED_TRANSITIONS = {
        "queued": ("running", "finished"),
        "running": ("paused", "finished"),
        "paused": ("running", "finished"),
        "finished": (),
    }

    # Temel oturum alanlarini dogrulayarak nesneyi ilklendirir.
    def __init__(
        self,
        session_id: str,
        player_id: str,
        game_id: str,
        duration_minutes: int = 0,
        status: str = "queued",
    )-> None:
        self.session_id = session_id
        self.player_id = player_id
        self.game_id = game_id
        self.duration_minutes = duration_minutes
        self._status = "queued"
        self.status = status
        self._created_at = datetime.now(timezone.utc).isoformat()
        self._updated_at = self._created_at

    # Oturum kimligini dondurur.
    @property
    def session_id(self) -> str:
        return self._session_id
    # Oyun kimligini bos olmayacak sekilde dogrular ve atar.
    @game_id.setter
    def game_id(self, value: str) -> None:
        cleaned = self.validate_non_empty_id(value, "game_id")
        self._game_id = cleaned