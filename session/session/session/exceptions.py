# Modul genelindeki ozel istisna hiyerarsisini tanimlar.
class SessionError(Exception):
    pass


# Gecersiz alan veya parametre girislerinde firlatilan dogrulama istisnasidir.
class ValidationError(SessionError, ValueError):
    pass


# Izin verilmeyen oturum durum gecislerinde firlatilan istisnadir.
class InvalidStateTransitionError(SessionError):
    pass


# Kayit deposunda aranan oturum bulunamadiginda firlatilan istisnadir.
class SessionNotFoundError(SessionError, LookupError):
    pass


# Ayni kimlikle mukerrer oturum eklenmeye calisildiginda firlatilir.
class DuplicateSessionError(SessionError):
    pass


# Oyuncu veya sunucu es zamanli oturum limiti asildiginda firlatilir.
class ConcurrencyLimitExceededError(SessionError):
    pass


# Diger modullerle entegrasyon on kosullari saglanmadiginda firlatilir.
class IntegrationRuleError(SessionError):
    pass