from .implementations import (
    StandardSession,
    HighQualitySession,
    LowLatencySession,
    SessionService,
    calculate_batch_cost,
    summarize_sessions,
)
from .repository import InMemorySessionRepository
from .exceptions import SessionError


# Yalnizca oturum yonetim modulunu kullanan ornek calisma senaryosunu yurutur.
def run_session_demo() -> None:
    repo = InMemorySessionRepository()
    service = SessionService(repository=repo, max_concurrent_per_player=2)

    s1 = StandardSession(session_id="SES-101", player_id="PLR-01", game_id="GAME-RPG", resolution="1080p")
    s2 = HighQualitySession(session_id="SES-102", player_id="PLR-01", game_id="GAME-SIM", bitrate_mbps=80)
    s3 = LowLatencySession.create_queued(session_id="SES-103", player_id="PLR-02", game_id="GAME-FPS")

    service.start_session(s1)
    service.start_session(s2)
    service.start_session(s3)

    print("Aktif toplam oturum:", service.count_concurrent_sessions())
    print("PLR-01 aktif oturum:", service.count_concurrent_sessions("PLR-01"))

    service.pause_session("SES-101")
    service.resume_session("SES-101")

    service.finish_session("SES-101", additional_minutes=45)
    service.finish_session("SES-102", additional_minutes=30)
    service.finish_session("SES-103", additional_minutes=60)

    all_sessions = repo.list_all()
    print("Toplam oturum maliyeti:", calculate_batch_cost(all_sessions), "TL")
    for summary in summarize_sessions(all_sessions):
        print("Ozet:", summary)

    try:
        service.pause_session("SES-101")
    except SessionError as exc:
        print("Beklenen hata yakalandi:", exc)


if __name__ == "__main__":
    run_session_demo()