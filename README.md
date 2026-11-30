# Bulut Oyun Platformu — Oturum Yönetim Modülü (Modül 2)

Oyuncuların bulut sunucularında başlattığı oyun oturumlarının yaşam döngüsünü (`queued`, `running`, `paused`, `finished`), kalite profillerini, kaynak kullanımını ve maliyet hesaplamalarını yöneten Python OOP modülüdür.

## Gereksinimler ve Bağımlılıklar

- Python **3.10+**
- Harici kütüphane bağımlılığı yoktur; yalnızca Python standart kütüphanesi (`abc`, `datetime`, `json`, `pathlib`, `typing`, `unittest`) kullanılmıştır.

## Proje Yapısı

- `session/exceptions.py`: Özel doğrulama, durum geçişi, eş zamanlılık ve entegrasyon istisnaları.
- `session/base.py`: `ABC` ve `@abstractmethod` içeren `GameSessionBase` soyut temel sınıfı.
- `session/implementations.py`: `StandardSession`, `HighQualitySession`, `LowLatencySession` alt sınıfları, `SessionService` iş kuralları sınıfı ve çok biçimli yardımcı fonksiyonlar.
- `session/repository.py`: `InMemorySessionRepository` ve kalıcı `JsonSessionRepository` sınıfları.
- `session/demo.py`: Yalnızca Oturum Yönetim Modülünü kullanan bağımsız demo senaryosu.
- `main.py`: Katalog, abonelik ve başarım adımlarıyla entegrasyon akışı.
- `tests/test_module_2.py`: Oluşturma, durum geçişi, maliyet hesabı, entegrasyon ve repository birim testleri.

## Çalıştırma Komutları

Proje kök dizininde aşağıdaki komutları çalıştırabilirsiniz:

```bash
# Yalnızca Modül 2 demo senaryosu
python -m session.demo

# Modüller arası entegrasyon senaryosu
python main.py

# Birim testleri çalıştırma
python -m unittest discover -s tests -p "test_*.py" -v