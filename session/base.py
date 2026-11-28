from abc import ABC, abstractmethod
from datetime import datetime, timezone
from .exceptions import ValidationError, InvalidStateTransitionError


# Tum oyun oturumu turleri icin ortak soyut temel siniftir.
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
    ) -> None:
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

    # Oturum kimligini bos olmayacak sekilde dogrular ve atar.
    @session_id.setter
    def session_id(self, value: str) -> None:
        cleaned = self.validate_non_empty_id(value, "session_id")
        self._session_id = cleaned

    # Oyuncu kimligini dondurur.
    @property
    def player_id(self) -> str:
        return self._player_id

    # Oyuncu kimligini bos olmayacak sekilde dogrular ve atar.
    @player_id.setter
    def player_id(self, value: str) -> None:
        cleaned = self.validate_non_empty_id(value, "player_id")
        self._player_id = cleaned

    # Oyun kimligini dondurur.
    @property
    def game_id(self) -> str:
        return self._game_id

    # Oyun kimligini bos olmayacak sekilde dogrular ve atar.
    @game_id.setter
    def game_id(self, value: str) -> None:
        cleaned = self.validate_non_empty_id(value, "game_id")
        self._game_id = cleaned

    # Oynanan toplam sureyi dakika cinsinden dondurur.
    @property
    def duration_minutes(self) -> int:
        return self._duration_minutes

    # Oynanan surenin negatif olmayan tam sayi olmasini dogrular.
    @duration_minutes.setter
    def duration_minutes(self, value: int) -> None:
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise ValidationError("duration_minutes negatif olmayan bir tam sayi olmalidir.")
        self._duration_minutes = value

    # Oturumun guncel durumunu dondurur.
    @property
    def status(self) -> str:
        return self._status

    # Gecerli durum degerlerini ve durum gecis kurallarini denetler.
    @status.setter
    def status(self, new_status: str) -> None:
        if not isinstance(new_status, str) or new_status not in self.VALID_STATUSES:
            raise ValidationError(
                f"Gecersiz durum: {new_status}. Beklenenler: {self.VALID_STATUSES}"
            )
        if new_status != self._status:
            allowed = self.ALLOWED_TRANSITIONS.get(self._status, ())
            if new_status not in allowed:
                raise InvalidStateTransitionError(
                    f"'{self._status}' durumundan '{new_status}' durumuna gecilemez."
                )
            self._status = new_status
            self._updated_at = datetime.now(timezone.utc).isoformat()

    # Oturumun olusturulma zaman damgasini dondurur.
    @property
    def created_at(self) -> str:
        return self._created_at

    # Oturumun son guncellenme zaman damgasini dondurur.
    @property
    def updated_at(self) -> str:
        return self._updated_at

    # Oturumu baslatarak durumunu running konumuna getirir.
    def start(self) -> None:
        self.status = "running"

    # Calisan oturumu duraklatarak paused konumuna alir.
    def pause(self) -> None:
        self.status = "paused"

    # Duraklatilmis oturumu yeniden running konumuna dondurur.
    def resume(self) -> None:
        if self._status != "paused":
            raise InvalidStateTransitionError("Yalnizca 'paused' durumundaki oturum surdurulebilir.")
        self.status = "running"

    # Oturumu sonlandirir ve varsa eklenen oynama suresini isler.
    def finish(self, played_minutes: int = 0) -> None:
        if isinstance(played_minutes, bool) or not isinstance(played_minutes, int) or played_minutes < 0:
            raise ValidationError("played_minutes negatif olmayan tam sayi olmalidir.")
        if self._status == "finished":
            raise InvalidStateTransitionError("Zaten sonlanmis bir oturum tekrar sonlandirilamaz.")
        self.duration_minutes += played_minutes
        self.status = "finished"

    # Calisan oturuma gecen oynama suresini ekler.
    def add_play_time(self, minutes: int) -> None:
        if self._status != "running":
            raise InvalidStateTransitionError("Yalnizca 'running' durumundaki oturuma sure eklenebilir.")
        if isinstance(minutes, bool) or not isinstance(minutes, int) or minutes <= 0:
            raise ValidationError("Eklenecek sure pozitif bir tam sayi olmalidir.")
        self.duration_minutes += minutes
        self._updated_at = datetime.now(timezone.utc).isoformat()

    # Kimlik alanlarinin bos olmayan metin oldugunu dogrulayan statik metottur.
    @staticmethod
    def validate_non_empty_id(value: str, field_name: str) -> str:
        if not isinstance(value, str) or not value.strip():
            raise ValidationError(f"{field_name} bos olmayan bir metin olmalidir.")
        return value.strip()

    # Dakikayi saat ve dakika biciminde okunabilir metne ceviren statik metottur.
    @staticmethod
    def format_duration(minutes: int) -> str:
        if isinstance(minutes, bool) or not isinstance(minutes, int) or minutes < 0:
            raise ValidationError("minutes negatif olmayan bir tam sayi olmalidir.")
        hours, rem = divmod(minutes, 60)
        return f"{hours} sa {rem} dk"

    # Sozluk verisinden ilgili alt sinif ornegini ureten sinif metodudur.
    @classmethod
    def from_dict(cls, payload: dict) -> "GameSessionBase":
        if not isinstance(payload, dict):
            raise ValidationError("payload bir sozluk (dict) olmalidir.")
        required = ("session_id", "player_id", "game_id")
        for key in required:
            if key not in payload:
                raise ValidationError(f"Eksik zorunlu alan: {key}")
        return cls(
            session_id=payload["session_id"],
            player_id=payload["player_id"],
            game_id=payload["game_id"],
            duration_minutes=payload.get("duration_minutes", 0),
            status=payload.get("status", "queued"),
        )

    # Yeni bir queued oturumu standart baslangic degerleriyle ureten sinif metodudur.
    @classmethod
    def create_queued(cls, session_id: str, player_id: str, game_id: str) -> "GameSessionBase":
        return cls(
            session_id=session_id,
            player_id=player_id,
            game_id=game_id,
            duration_minutes=0,
            status="queued",
        )

    # Oturumun kalite profiline gore sunucu maliyetini hesaplayan soyut metottur.
    @abstractmethod
    def calculate_server_cost(self) -> float:
        pass

    # Sunucu kaynak tahsis profilini donduren soyut metottur.
    @abstractmethod
    def get_resource_profile(self) -> dict:
        pass

    # Oturum nesnesini kalici depolama icin sozluge donusturur.
    def to_dict(self) -> dict:
        return {
            "session_type": self.__class__.__name__,
            "session_id": self.session_id,
            "player_id": self.player_id,
            "game_id": self.game_id,
            "duration_minutes": self.duration_minutes,
            "status": self.status,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }

    # Oturum ozetini okunabilir metin olarak dondurur.
    def __str__(self) -> str:
        return (
            f"[{self.__class__.__name__}] id={self.session_id} "
            f"player={self.player_id} game={self.game_id} "
            f"status={self.status} duration={self.duration_minutes}dk"
        )