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

