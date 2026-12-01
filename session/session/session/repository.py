import json
from pathlib import Path
from typing import Optional
from .base import GameSessionBase
from .implementations import StandardSession, HighQualitySession, LowLatencySession
from .exceptions import (
    ValidationError,
    DuplicateSessionError,
    SessionNotFoundError,
)


# Oturum kayitlarini bellekte sozluk yapisiyla yoneten repository sinifidir.
class InMemorySessionRepository:
    # Bos bir bellek ici oturum deposu olusturur.
    def __init__(self) -> None:
        self._storage: dict[str, GameSessionBase] = {}

    # Depoya yeni bir oturum kaydi ekler; ayni ID varsa hata firlatir.
    def add(self, session: GameSessionBase) -> GameSessionBase:
        if not isinstance(session, GameSessionBase):
            raise ValidationError("Yalnizca GameSessionBase nesneleri eklenebilir.")
        if session.session_id in self._storage:
            raise DuplicateSessionError(f"Bu session_id zaten kayitli: {session.session_id}")
        self._storage[session.session_id] = session
        return session

    # Mevcut oturum kaydini gunceller; kayit yoksa hata firlatir.
    def update(self, session: GameSessionBase) -> GameSessionBase:
        if not isinstance(session, GameSessionBase):
            raise ValidationError("Yalnizca GameSessionBase nesneleri guncellenebilir.")
        if session.session_id not in self._storage:
            raise SessionNotFoundError(f"Guncellenecek oturum bulunamadi: {session.session_id}")
        self._storage[session.session_id] = session
        return session

    # Verilen oturum kimligine ait kaydi depodan siler.
    def delete(self, session_id: str) -> bool:
        GameSessionBase.validate_non_empty_id(session_id, "session_id")
        if session_id not in self._storage:
            raise SessionNotFoundError(f"Silinecek oturum bulunamadi: {session_id}")
        del self._storage[session_id]
        return True

    # Oturum kimligine gore kaydi bulur; bulunamazsa None dondurur.
    def find_by_id(self, session_id: str) -> Optional[GameSessionBase]:
        GameSessionBase.validate_non_empty_id(session_id, "session_id")
        return self._storage.get(session_id)

    # Belirtilen oyuncuya ait tum oturumlari listeler.
    def filter_by_player(self, player_id: str) -> list[GameSessionBase]:
        GameSessionBase.validate_non_empty_id(player_id, "player_id")
        return [s for s in self._storage.values() if s.player_id == player_id]

    # Belirtilen duruma sahip tum oturumlari listeler.
    def filter_by_status(self, status: str) -> list[GameSessionBase]:
        if status not in GameSessionBase.VALID_STATUSES:
            raise ValidationError(f"Gecersiz durum filtresi: {status}")
        return [s for s in self._storage.values() if s.status == status]

    # Depodaki tum oturum kayitlarinin listesini dondurur.
    def list_all(self) -> list[GameSessionBase]:
        return list(self._storage.values())


# Oturum kayitlarini JSON dosyasinda kalici saklayan repository sinifidir.
class JsonSessionRepository:
    CLASS_MAP = {
        "StandardSession": StandardSession,
        "HighQualitySession": HighQualitySession,
        "LowLatencySession": LowLatencySession,
    }

    # JSON dosya yolunu dogrulayarak kalici depoyu ilklendirir.
    def __init__(self, file_path: str) -> None:
        if not isinstance(file_path, str) or not file_path.strip():
            raise ValidationError("file_path bos olmayan bir dosya yolu olmalidir.")
        self._path = Path(file_path)
        if not self._path.exists():
            self._write_all([])

    # JSON dosyasina yeni bir oturum kaydi ekler.
    def add(self, session: GameSessionBase) -> GameSessionBase:
        if not isinstance(session, GameSessionBase):
            raise ValidationError("Yalnizca GameSessionBase nesneleri eklenebilir.")
        sessions = self._read_all()
        if any(item.session_id == session.session_id for item in sessions):
            raise DuplicateSessionError(f"Bu session_id zaten kayitli: {session.session_id}")
        sessions.append(session)
        self._write_all(sessions)
        return session

    # JSON dosyasindaki mevcut oturum kaydini gunceller.
    def update(self, session: GameSessionBase) -> GameSessionBase:
        if not isinstance(session, GameSessionBase):
            raise ValidationError("Yalnizca GameSessionBase nesneleri guncellenebilir.")
        sessions = self._read_all()
        for index, item in enumerate(sessions):
            if item.session_id == session.session_id:
                sessions[index] = session
                self._write_all(sessions)
                return session
        raise SessionNotFoundError(f"Guncellenecek oturum bulunamadi: {session.session_id}")

    # Verilen kimlige sahip oturum kaydini JSON dosyasindan siler.
    def delete(self, session_id: str) -> bool:
        GameSessionBase.validate_non_empty_id(session_id, "session_id")
        sessions = self._read_all()
        filtered = [item for item in sessions if item.session_id != session_id]
        if len(filtered) == len(sessions):
            raise SessionNotFoundError(f"Silinecek oturum bulunamadi: {session_id}")
        self._write_all(filtered)
        return True

    # JSON dosyasinda kimlige gore oturum arar.
    def find_by_id(self, session_id: str) -> Optional[GameSessionBase]:
        GameSessionBase.validate_non_empty_id(session_id, "session_id")
        for item in self._read_all():
            if item.session_id == session_id:
                return item
        return None

    # JSON dosyasindaki kayitlari oyuncuya gore filtreler.
    def filter_by_player(self, player_id: str) -> list[GameSessionBase]:
        GameSessionBase.validate_non_empty_id(player_id, "player_id")
        return [item for item in self._read_all() if item.player_id == player_id]

    # JSON dosyasindaki kayitlari duruma gore filtreler.
    def filter_by_status(self, status: str) -> list[GameSessionBase]:
        if status not in GameSessionBase.VALID_STATUSES:
            raise ValidationError(f"Gecersiz durum filtresi: {status}")
        return [item for item in self._read_all() if item.status == status]

    # JSON dosyasindaki tum oturumlari dondurur.
    def list_all(self) -> list[GameSessionBase]:
        return self._read_all()

    # JSON dosyasindan kayitlari okuyup uygun alt sinif orneklerine donusturur.
    def _read_all(self) -> list[GameSessionBase]:
        raw_text = self._path.read_text(encoding="utf-8")
        raw_items = json.loads(raw_text) if raw_text.strip() else []
        result = []
        for item in raw_items:
            cls = self.CLASS_MAP.get(item.get("session_type"), StandardSession)
            result.append(cls.from_dict(item))
        return result

    # Oturum listesini JSON formatinda diske yazar.
    def _write_all(self, sessions: list[GameSessionBase]) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        serialized = [session.to_dict() for session in sessions]
        self._path.write_text(json.dumps(serialized, indent=2, ensure_ascii=False), encoding="utf-8")