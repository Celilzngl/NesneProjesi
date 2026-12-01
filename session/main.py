from session import (
    StandardSession,
    HighQualitySession,
    LowLatencySession,
    SessionService,
    InMemorySessionRepository,
    IntegrationRuleError,
    calculate_batch_cost,
)


# Entegrasyon senaryosu icin hafif katalog, abonelik ve basarim baglamini tutar.
class IntegrationContext:
    # Disaridan verilen oyun katalogu, abonelik ve basarim verileriyle baglami kurar.
    def __init__(self, games: dict, subscriptions: dict, achievements: dict) -> None:
        self.games = games
        self.subscriptions = subscriptions
        self.achievements = achievements

    # Oyunu kataloga ekleyip yayina alir.
    def publish_game(self, game_id: str, title: str) -> None:
        self.games[game_id] = {"title": title, "published": True}

    # Oyunun yayinda olup olmadigini kontrol eder.
    def is_game_published(self, game_id: str) -> bool:
        return bool(self.games.get(game_id, {}).get("published", False))

    # Oyuncunun aktif aboneligi ve kalan suresi olup olmadigini kontrol eder.
    def has_active_subscription(self, player_id: str) -> bool:
        sub = self.subscriptions.get(player_id)
        return bool(sub and sub.get("active") and sub.get("remaining_minutes", 0) > 0)

    # Biten oturumun suresini abonelikten duser ve basarim ilerlemesini artirir.
    def handle_session_finished(self, session) -> None:
        sub = self.subscriptions[session.player_id]
        sub["remaining_minutes"] = max(0, sub["remaining_minutes"] - session.duration_minutes)
        if sub["remaining_minutes"] == 0:
            sub["active"] = False
        player_ach = self.achievements.setdefault(session.player_id, {"completed_sessions": 0, "total_minutes": 0})
        player_ach["completed_sessions"] += 1
        player_ach["total_minutes"] += session.duration_minutes


# Moduller arasi uctan uca entegrasyon akisini calistirir.
def run_integration() -> None:
    context = IntegrationContext(
        games={"GAME-DRAFT": {"title": "Taslak Oyun", "published": False}},
        subscriptions={
            "PLR-01": {"active": True, "remaining_minutes": 180},
            "PLR-02": {"active": False, "remaining_minutes": 0},
        },
        achievements={},
    )

    context.publish_game("GAME-CYBER", "Cyber Arena")

    repo = InMemorySessionRepository()
    service = SessionService(
        repository=repo,
        is_game_published=context.is_game_published,
        has_active_subscription=context.has_active_subscription,
        on_session_finished=context.handle_session_finished,
    )

    try:
        draft_session = StandardSession("SES-ERR-1", "PLR-01", "GAME-DRAFT")
        service.start_session(draft_session)
    except IntegrationRuleError as exc:
        print("Yayinda olmayan oyun engellendi:", exc)

    try:
        inactive_sub_session = LowLatencySession("SES-ERR-2", "PLR-02", "GAME-CYBER")
        service.start_session(inactive_sub_session)
    except IntegrationRuleError as exc:
        print("Pasif abonelik engellendi:", exc)

    active_session = HighQualitySession("SES-INT-1", "PLR-01", "GAME-CYBER", bitrate_mbps=70)
    service.start_session(active_session)
    service.pause_session("SES-INT-1")
    service.resume_session("SES-INT-1")
    service.finish_session("SES-INT-1", additional_minutes=50)

    print("Guncel abonelik durumu:", context.subscriptions["PLR-01"])
    print("Guncel basarim durumu:", context.achievements["PLR-01"])
    print("Oturum maliyeti:", calculate_batch_cost(repo.list_all()), "TL")


if __name__ == "__main__":
    run_integration()