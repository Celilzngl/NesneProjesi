import tempfile
import unittest
from pathlib import Path

from session import (
    GameSessionBase,
    StandardSession,
    HighQualitySession,
    LowLatencySession,
    SessionService,
    InMemorySessionRepository,
    JsonSessionRepository,
    ValidationError,
    InvalidStateTransitionError,
    SessionNotFoundError,
    DuplicateSessionError,
    ConcurrencyLimitExceededError,
    IntegrationRuleError,
    calculate_batch_cost,
    summarize_sessions,
)


# Modul 2 oturum yonetim bilesenleri icin birim test paketidir.
class TestModule2Session(unittest.TestCase):
    # Her test oncesinde temiz bellek deposu ve servis olusturur.
    def setUp(self) -> None:
        self.repo = InMemorySessionRepository()
        self.service = SessionService(repository=self.repo, max_concurrent_per_player=2)

    # Soyut temel siniftan dogrudan nesne uretilemedigini dogrular.
    def test_abstract_base_cannot_be_instantiated(self) -> None:
        with self.assertRaises(TypeError):
            GameSessionBase("S1", "P1", "G1")

    # Alt siniflarin gecerli parametrelerle olusturulmasini ve kapsullemeyi test eder.
    def test_session_creation_and_validation(self) -> None:
        std = StandardSession("S-STD", "P1", "G1", resolution="1440p")
        hq = HighQualitySession("S-HQ", "P1", "G2", bitrate_mbps=80)
        ll = LowLatencySession("S-LL", "P2", "G3", target_latency_ms=10)

        self.assertEqual(std.status, "queued")
        self.assertEqual(std.resolution, "1440p")
        self.assertEqual(hq.bitrate_mbps, 80)
        self.assertEqual(ll.target_latency_ms, 10)

        with self.assertRaises(ValidationError):
            StandardSession("", "P1", "G1")
        with self.assertRaises(ValidationError):
            StandardSession("S2", "P1", "G1", resolution="8K")
        with self.assertRaises(ValidationError):
            HighQualitySession("S3", "P1", "G1", bitrate_mbps=200)
        with self.assertRaises(ValidationError):
            LowLatencySession("S4", "P1", "G1", target_latency_ms=2)
        with self.assertRaises(ValidationError):
            std.duration_minutes = -10

    # Sinif ve statik metotlarin dogru calistigini test eder.
    def test_class_and_static_methods(self) -> None:
        queued = LowLatencySession.create_queued("S-Q1", "P9", "G9")
        self.assertEqual(queued.status, "queued")

        restored = HighQualitySession.from_dict(
            {
                "session_id": "S-D1",
                "player_id": "P9",
                "game_id": "G9",
                "bitrate_mbps": 60,
                "duration_minutes": 25,
                "status": "paused",
            }
        )
        self.assertEqual(restored.bitrate_mbps, 60)
        self.assertEqual(restored.status, "paused")
        self.assertEqual(GameSessionBase.format_duration(135), "2 sa 15 dk")

    # Durum gecislerinin kurallara uygun ilerledigini ve hatali gecisleri reddettigini test eder.
    def test_state_transitions(self) -> None:
        session = StandardSession("S-TR", "P1", "G1")
        self.service.start_session(session)
        self.assertEqual(session.status, "running")
        self.assertEqual(self.service.count_concurrent_sessions(), 1)

        self.service.pause_session("S-TR")
        self.assertEqual(session.status, "paused")
        self.assertEqual(self.service.count_concurrent_sessions(), 0)

        with self.assertRaises(InvalidStateTransitionError):
            session.pause()

        self.service.resume_session("S-TR")
        self.assertEqual(session.status, "running")

        session.add_play_time(20)
        self.service.finish_session("S-TR", additional_minutes=15)
        self.assertEqual(session.status, "finished")
        self.assertEqual(session.duration_minutes, 35)

        with self.assertRaises(InvalidStateTransitionError):
            self.service.resume_session("S-TR")
        with self.assertRaises(InvalidStateTransitionError):
            self.service.finish_session("S-TR", additional_minutes=5)

    # Farkli oturum turlerinin maliyet hesaplamalarini ve cok bicimli toplu hesabi test eder.
    def test_cost_calculation_and_polymorphism(self) -> None:
        std = StandardSession("S-C1", "P1", "G1", resolution="1080p", duration_minutes=40, status="finished")
        hq = HighQualitySession("S-C2", "P1", "G2", bitrate_mbps=50, duration_minutes=40, status="finished")
        ll = LowLatencySession("S-C3", "P2", "G3", target_latency_ms=10, duration_minutes=40, status="finished")

        self.repo.add(std)
        self.repo.add(hq)
        self.repo.add(ll)

        self.assertAlmostEqual(self.service.calculate_session_cost("S-C1"), 2.5)
        self.assertAlmostEqual(self.service.calculate_session_cost("S-C2"), 5.4)
        self.assertAlmostEqual(self.service.calculate_session_cost("S-C3"), 6.4)

        sessions = [std, hq, ll]
        self.assertAlmostEqual(calculate_batch_cost(sessions), 14.3)
        summaries = summarize_sessions(sessions)
        self.assertEqual(len(summaries), 3)
        self.assertEqual(summaries[0]["resource_profile"]["tier"], "standard")
        self.assertEqual(summaries[1]["resource_profile"]["tier"], "high_quality")
        self.assertEqual(summaries[2]["resource_profile"]["tier"], "low_latency")

    # Es zamanlilik sinirlarini ve moduller arasi entegrasyon kancalarini test eder.
    def test_concurrency_limits_and_integration_hooks(self) -> None:
        deducted = []
        hooked_service = SessionService(
            repository=self.repo,
            max_concurrent_per_player=2,
            is_game_published=lambda gid: gid == "G-LIVE",
            has_active_subscription=lambda pid: pid == "P-VIP",
            on_session_finished=lambda s: deducted.append((s.player_id, s.duration_minutes)),
        )

        with self.assertRaises(IntegrationRuleError):
            hooked_service.start_session(StandardSession("S-I1", "P-VIP", "G-UNPUBLISHED"))

        with self.assertRaises(IntegrationRuleError):
            hooked_service.start_session(StandardSession("S-I2", "P-FREE", "G-LIVE"))

        hooked_service.start_session(StandardSession("S-I3", "P-VIP", "G-LIVE"))
        hooked_service.start_session(HighQualitySession("S-I4", "P-VIP", "G-LIVE"))
        self.assertEqual(hooked_service.count_concurrent_sessions("P-VIP"), 2)

        with self.assertRaises(ConcurrencyLimitExceededError):
            hooked_service.start_session(LowLatencySession("S-I5", "P-VIP", "G-LIVE"))

        hooked_service.finish_session("S-I3", additional_minutes=30)
        self.assertEqual(deducted, [("P-VIP", 30)])

    # Bellek ve JSON tabanli repository islemlerini test eder.
    def test_repositories(self) -> None:
        s1 = StandardSession("S-R1", "P1", "G1")
        s2 = HighQualitySession("S-R2", "P1", "G2")
        s3 = LowLatencySession("S-R3", "P2", "G3")

        self.repo.add(s1)
        self.repo.add(s2)
        self.repo.add(s3)

        with self.assertRaises(DuplicateSessionError):
            self.repo.add(s1)

        self.assertEqual(self.repo.find_by_id("S-R2").game_id, "G2")
        self.assertIsNone(self.repo.find_by_id("YOK"))
        self.assertEqual(len(self.service.list_player_history("P1")), 2)
        self.assertEqual(len(self.repo.filter_by_status("queued")), 3)

        self.repo.delete("S-R3")
        self.assertIsNone(self.repo.find_by_id("S-R3"))
        with self.assertRaises(SessionNotFoundError):
            self.repo.delete("S-R3")

        with tempfile.TemporaryDirectory() as tmp_dir:
            json_path = str(Path(tmp_dir) / "sessions.json")
            json_repo = JsonSessionRepository(json_path)
            json_repo.add(s1)
            json_repo.add(s2)
            loaded = json_repo.find_by_id("S-R2")
            self.assertIsInstance(loaded, HighQualitySession)
            self.assertEqual(loaded.bitrate_mbps, 50)
            self.assertEqual(len(json_repo.filter_by_player("P1")), 2)
            json_repo.delete("S-R1")
            self.assertEqual(len(json_repo.list_all()), 1)


if __name__ == "__main__":
    unittest.main()