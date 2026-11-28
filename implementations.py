from typing import Callable, Optional
from .base import GameSessionBase
from .exceptions import (
    ValidationError,
    ConcurrencyLimitExceededError,
    IntegrationRuleError,
    SessionNotFoundError,
)


# Cozunurluk odakli standart bulut oyun oturumu alt sinifidir.
class StandardSession(GameSessionBase):
    ALLOWED_RESOLUTIONS = ("720p", "1080p", "1440p")
    BASE_RATE_PER_MINUTE = 0.05
    RESOLUTION_MULTIPLIERS = {
        "720p": 1.0,
        "1080p": 1.25,
        "1440p": 1.6,
    }

    # Standart oturumu cozunurluk bilgisiyle birlikte olusturur.
    def __init__(
        self,
        session_id: str,
        player_id: str,
        game_id: str,
        resolution: str = "1080p",
        duration_minutes: int = 0,
        status: str = "queued",
    ) -> None:
        super().__init__(session_id, player_id, game_id, duration_minutes, status)
        self.resolution = resolution

    # Secilen goruntu cozunurlugunu dondurur.
    @property
    def resolution(self) -> str:
        return self._resolution

    # Cozunurluk degerinin desteklenen seceneklerden biri olmasini dogrular.
    @resolution.setter
    def resolution(self, value: str) -> None:
        if not isinstance(value, str) or value not in self.ALLOWED_RESOLUTIONS:
            raise ValidationError(
                f"Gecersiz cozunurluk: {value}. Desteklenenler: {self.ALLOWED_RESOLUTIONS}"
            )
        self._resolution = value

    # Cozunurluk katsayisina gore standart oturum maliyetini hesaplar.
    def calculate_server_cost(self) -> float:
        multiplier = self.RESOLUTION_MULTIPLIERS[self.resolution]
        return round(self.duration_minutes * self.BASE_RATE_PER_MINUTE * multiplier, 4)

    # Standart oturumun CPU, GPU ve cozunurluk profilini dondurur.
    def get_resource_profile(self) -> dict:
        return {
            "tier": "standard",
            "resolution": self.resolution,
            "vcpu": 4,
            "gpu_share": 0.5,
            "target_fps": 60,
        }

    # Sozluk verisinden StandardSession ornegi ureten sinif metodudur.
    @classmethod
    def from_dict(cls, payload: dict) -> "StandardSession":
        if not isinstance(payload, dict):
            raise ValidationError("payload bir sozluk (dict) olmalidir.")
        return cls(
            session_id=payload["session_id"],
            player_id=payload["player_id"],
            game_id=payload["game_id"],
            resolution=payload.get("resolution", "1080p"),
            duration_minutes=payload.get("duration_minutes", 0),
            status=payload.get("status", "queued"),
        )

    # Nesneyi cozunurluk alaniyla birlikte sozluge donusturur.
    def to_dict(self) -> dict:
        data = super().to_dict()
        data["resolution"] = self.resolution
        return data


# Yuksek bit hizi sunan yuksek kaliteli bulut oyun oturumu alt sinifidir.
class HighQualitySession(GameSessionBase):
    MIN_BITRATE_MBPS = 15
    MAX_BITRATE_MBPS = 120
    BASE_RATE_PER_MINUTE = 0.09

    # Yuksek kaliteli oturumu bit hizi degeriyle birlikte olusturur.
    def __init__(
        self,
        session_id: str,
        player_id: str,
        game_id: str,
        bitrate_mbps: int = 50,
        duration_minutes: int = 0,
        status: str = "queued",
    ) -> None:
        super().__init__(session_id, player_id, game_id, duration_minutes, status)
        self.bitrate_mbps = bitrate_mbps

    # Akis bit hizini Mbps cinsinden dondurur.
    @property
    def bitrate_mbps(self) -> int:
        return self._bitrate_mbps

    # Bit hizinin izin verilen aralikta tam sayi olmasini dogrular.
    @bitrate_mbps.setter
    def bitrate_mbps(self, value: int) -> None:
        if (
            isinstance(value, bool)
            or not isinstance(value, int)
            or not (self.MIN_BITRATE_MBPS <= value <= self.MAX_BITRATE_MBPS)
        ):
            raise ValidationError(
                f"bitrate_mbps {self.MIN_BITRATE_MBPS}-{self.MAX_BITRATE_MBPS} araliginda tam sayi olmalidir."
            )
        self._bitrate_mbps = value

    # Bit hizi yogunluguna gore yuksek kaliteli oturum maliyetini hesaplar.
    def calculate_server_cost(self) -> float:
        bitrate_factor = 1.0 + (self.bitrate_mbps / 100.0)
        return round(self.duration_minutes * self.BASE_RATE_PER_MINUTE * bitrate_factor, 4)

    # Yuksek kaliteli oturumun donanim ve bant genisligi profilini dondurur.
    def get_resource_profile(self) -> dict:
        return {
            "tier": "high_quality",
            "bitrate_mbps": self.bitrate_mbps,
            "vcpu": 8,
            "gpu_share": 1.0,
            "codec": "AV1-HDR",
        }

    # Sozluk verisinden HighQualitySession ornegi ureten sinif metodudur.
    @classmethod
    def from_dict(cls, payload: dict) -> "HighQualitySession":
        if not isinstance(payload, dict):
            raise ValidationError("payload bir sozluk (dict) olmalidir.")
        return cls(
            session_id=payload["session_id"],
            player_id=payload["player_id"],
            game_id=payload["game_id"],
            bitrate_mbps=payload.get("bitrate_mbps", 50),
            duration_minutes=payload.get("duration_minutes", 0),
            status=payload.get("status", "queued"),
        )

    # Nesneyi bit hizi alaniyla birlikte sozluge donusturur.
    def to_dict(self) -> dict:
        data = super().to_dict()
        data["bitrate_mbps"] = self.bitrate_mbps
        return data


# Rekabetci oyunlar icin dusuk gecikme hedefli oturum alt sinifidir.
class LowLatencySession(GameSessionBase):
    MIN_LATENCY_MS = 5
    MAX_LATENCY_MS = 60
    BASE_RATE_PER_MINUTE = 0.08

    # Dusuk gecikmeli oturumu hedef gecikme suresiyle birlikte olusturur.
    def __init__(
        self,
        session_id: str,
        player_id: str,
        game_id: str,
        target_latency_ms: int = 15,
        duration_minutes: int = 0,
        status: str = "queued",
    ) -> None:
        super().__init__(session_id, player_id, game_id, duration_minutes, status)
        self.target_latency_ms = target_latency_ms

    # Hedef gecikme suresini milisaniye cinsinden dondurur.
    @property
    def target_latency_ms(self) -> int:
        return self._target_latency_ms

    # Hedef gecikme suresinin gecerli aralikta tam sayi olmasini dogrular.
    @target_latency_ms.setter
    def target_latency_ms(self, value: int) -> None:
        if (
            isinstance(value, bool)
            or not isinstance(value, int)
            or not (self.MIN_LATENCY_MS <= value <= self.MAX_LATENCY_MS)
        ):
            raise ValidationError(
                f"target_latency_ms {self.MIN_LATENCY_MS}-{self.MAX_LATENCY_MS} ms araliginda olmalidir."
            )
        self._target_latency_ms = value

    # Gecikme hedefi siki lastikca artan kenar sunucu maliyetini hesaplar.
    def calculate_server_cost(self) -> float:
        latency_premium = 1.0 + ((self.MAX_LATENCY_MS - self.target_latency_ms) / 50.0)
        return round(self.duration_minutes * self.BASE_RATE_PER_MINUTE * latency_premium, 4)

    # Dusuk gecikmeli oturumun kenar sunucu ve ag onceligi profilini dondurur.
    def get_resource_profile(self) -> dict:
        return {
            "tier": "low_latency",
            "target_latency_ms": self.target_latency_ms,
            "vcpu": 6,
            "gpu_share": 0.75,
            "edge_routing": True,
        }

    # Sozluk verisinden LowLatencySession ornegi ureten sinif metodudur.
    @classmethod
    def from_dict(cls, payload: dict) -> "LowLatencySession":
        if not isinstance(payload, dict):
            raise ValidationError("payload bir sozluk (dict) olmalidir.")
        return cls(
            session_id=payload["session_id"],
            player_id=payload["player_id"],
            game_id=payload["game_id"],
            target_latency_ms=payload.get("target_latency_ms", 15),
            duration_minutes=payload.get("duration_minutes", 0),
            status=payload.get("status", "queued"),
        )

    # Nesneyi hedef gecikme alaniyla birlikte sozluge donusturur.
    def to_dict(self) -> dict:
        data = super().to_dict()
        data["target_latency_ms"] = self.target_latency_ms
        return data


# Oturum yasam dongusu, maliyet ve entegrasyon is kurallarini yoneten servistir.
class SessionService:
    DEFAULT_MAX_CONCURRENT_PER_PLAYER = 2
    DEFAULT_MAX_GLOBAL_CONCURRENT = 50

    # Servisi repository, es zamanlilik limitleri ve opsiyonel modul kancalariyla kurar.
    def __init__(
        self,
        repository,
        max_concurrent_per_player: int = DEFAULT_MAX_CONCURRENT_PER_PLAYER,
        max_global_concurrent: int = DEFAULT_MAX_GLOBAL_CONCURRENT,
        is_game_published: Optional[Callable[[str], bool]] = None,
        has_active_subscription: Optional[Callable[[str], bool]] = None,
        on_session_finished: Optional[Callable[[GameSessionBase], None]] = None,
    ) -> None:
        if repository is None:
            raise ValidationError("repository bos olamaz.")
        if max_concurrent_per_player <= 0 or max_global_concurrent <= 0:
            raise ValidationError("Es zamanlilik limitleri pozitif tam sayi olmalidir.")
        self._repository = repository
        self._max_concurrent_per_player = max_concurrent_per_player
        self._max_global_concurrent = max_global_concurrent
        self._is_game_published = is_game_published
        self._has_active_subscription = has_active_subscription
        self._on_session_finished = on_session_finished

    # Oturumu kuyruga alir veya dogrudan baslatir; entegrasyon ve limit kurallarini uygular.
    def start_session(self, session: GameSessionBase) -> GameSessionBase:
        if not isinstance(session, GameSessionBase):
            raise ValidationError("session GameSessionBase turunden olmalidir.")

        if self._is_game_published is not None and not self._is_game_published(session.game_id):
            raise IntegrationRuleError(
                f"'{session.game_id}' oyunu yayinda olmadigi icin oturum baslatilamaz."
            )

        if self._has_active_subscription is not None and not self._has_active_subscription(
            session.player_id
        ):
            raise IntegrationRuleError(
                f"'{session.player_id}' oyuncusunun aktif aboneligi olmadigi icin oturum baslatilamaz."
            )

        if self.count_concurrent_sessions() >= self._max_global_concurrent:
            raise ConcurrencyLimitExceededError("Sistem genelindeki es zamanli oturum limiti doldu.")

        if self.count_concurrent_sessions(session.player_id) >= self._max_concurrent_per_player:
            raise ConcurrencyLimitExceededError(
                f"'{session.player_id}' oyuncusu maksimum es zamanli oturum limitine ulasti."
            )

        existing = self._repository.find_by_id(session.session_id)
        if existing is None:
            if session.status == "queued":
                session.start()
            elif session.status != "running":
                raise ValidationError("Yeni baslatilacak oturum queued veya running olmalidir.")
            self._repository.add(session)
            return session

        if existing.status == "queued":
            existing.start()
            self._repository.update(existing)
        return existing

    # Calisan bir oturumu duraklatir ve depoda gunceller.
    def pause_session(self, session_id: str) -> GameSessionBase:
        session = self._get_existing_session(session_id)
        session.pause()
        self._repository.update(session)
        return session

    # Duraklatilmis bir oturumu surdurur ve es zamanlilik limitini denetler.
    def resume_session(self, session_id: str) -> GameSessionBase:
        session = self._get_existing_session(session_id)
        if self.count_concurrent_sessions() >= self._max_global_concurrent:
            raise ConcurrencyLimitExceededError("Sistem genelindeki es zamanli oturum limiti doldu.")
        if self.count_concurrent_sessions(session.player_id) >= self._max_concurrent_per_player:
            raise ConcurrencyLimitExceededError(
                f"'{session.player_id}' oyuncusu maksimum es zamanli oturum limitine ulasti."
            )
        session.resume()
        self._repository.update(session)
        return session

    # Oturumu sonlandirir, sureyi isler ve entegrasyon geri cagrisini tetikler.
    def finish_session(self, session_id: str, additional_minutes: int = 0) -> GameSessionBase:
        session = self._get_existing_session(session_id)
        session.finish(played_minutes=additional_minutes)
        self._repository.update(session)
        if self._on_session_finished is not None:
            self._on_session_finished(session)
        return session

    # Secilen oturumun kalite profiline gore sunucu maliyetini hesaplar.
    def calculate_session_cost(self, session_id: str) -> float:
        session = self._get_existing_session(session_id)
        return session.calculate_server_cost()

    # Belirli bir oyuncunun tum oturum gecmisini dondurur.
    def list_player_history(self, player_id: str) -> list[GameSessionBase]:
        GameSessionBase.validate_non_empty_id(player_id, "player_id")
        return self._repository.filter_by_player(player_id)

    # Sistemdeki veya belirli bir oyuncudaki aktif (running) oturum sayisini hesaplar.
    def count_concurrent_sessions(self, player_id: Optional[str] = None) -> int:
        running_sessions = self._repository.filter_by_status("running")
        if player_id is None:
            return len(running_sessions)
        GameSessionBase.validate_non_empty_id(player_id, "player_id")
        return sum(1 for item in running_sessions if item.player_id == player_id)

    # Kayitli oturumu getirir; yoksa SessionNotFoundError firlatir.
    def _get_existing_session(self, session_id: str) -> GameSessionBase:
        GameSessionBase.validate_non_empty_id(session_id, "session_id")
        session = self._repository.find_by_id(session_id)
        if session is None:
            raise SessionNotFoundError(f"Oturum bulunamadi: {session_id}")
        return session


# Farkli alt siniflardan olusan oturum listesinin toplam maliyetini cok bicimli hesaplar.
def calculate_batch_cost(sessions: list[GameSessionBase]) -> float:
    total = 0.0
    for session in sessions:
        if not isinstance(session, GameSessionBase):
            raise ValidationError("Liste yalnizca GameSessionBase nesneleri icermelidir.")
        total += session.calculate_server_cost()
    return round(total, 4)


# Farkli oturum nesnelerinin kaynak profillerini ve durumlarini cok bicimli ozetler.
def summarize_sessions(sessions: list[GameSessionBase]) -> list[dict]:
    summaries = []
    for session in sessions:
        if not isinstance(session, GameSessionBase):
            raise ValidationError("Liste yalnizca GameSessionBase nesneleri icermelidir.")
        summaries.append(
            {
                "session_id": session.session_id,
                "type": session.__class__.__name__,
                "status": session.status,
                "duration_text": GameSessionBase.format_duration(session.duration_minutes),
                "cost": session.calculate_server_cost(),
                "resource_profile": session.get_resource_profile(),
            }
        )
    return summaries