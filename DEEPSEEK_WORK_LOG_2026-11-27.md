# DeepSeek Çalışma Günlüğü ve Proje Planı

> **Hazırlayan:** DeepSeek (OpenCode ajanı)  
> **Model:** DeepSeek V4.1 Flash 1017  
> **Sağlayıcı:** opencode-go  
> **Dosya oluşturma zamanı:** 2026-11-27 19:06:08 +03 (16:06:08 UTC)  
> **Proje:** Race Energy Orchestrator  
> **Konum:** `/Users/batuhankucukaydin/Documents/Codex/race-energy-orchestrator`

---

## 2026-12-05 15:05 +03 — Güncel Durum Analizi

- **HEAD:** `4865fcb Use schedule-backed event and session calendar` (harici commit; DeepSeek atmadı).
- **Çalışma ağacı:** 22 dosya modified, `web/` → `src/race_energy_orchestrator/web/` staged rename, 6 yeni altyapı dosyası untracked (`.dockerignore`, `.github/`, `.python-version`, `Dockerfile`, `compose.yaml`, `uv.lock`).
- **Disk:** ~11 GB boş / 228 GB (%95 dolu). Önceki 273 MB’a göre iyileşti.
- **Test:** Python 3.10 ve 3.12 ile **39/39 geçti**. 3.12 için `/tmp/reo-venv` kullanıldı; proje içindeki `.venv` iCloud/APFS I/O’sunda takılıyor.
- **Ruff / mypy:** temiz (19 kaynak dosya).
- **Faz 2 ilk dilim:** `config.py`, `model.py`, `metrics.py`, `stint.py` güncellendi. Lumped termal model, 2026 hız taper’ı, regen tavanı ve adil ablation eklendi. `strategy.py` hâlâ kural tabanlı.
- **Kalan ana riskler:** adil baseline/ablation, fizik tabanlı tur süresi, MGU-K Override, aktif aero drag, validation harness, statik deployment API’si, UI nav seçimi, legacy `report.py` tekrarı, test/e2e kapsamı, commit edilmemiş çalışma ağacı.
- **Sıradaki adım:** Faz 2 devam — adil baseline/ablation ve fizik tabanlı tur süresi.

---

## 2026-12-05 15:34 +03 — Branch, Commit ve Push

- **Branch:** `feature/faz2-thermal-ablation`
- **Commit:** `bde4c23 Faz 2: physical thermal model, 2026 limits, fair ablation`
- **Push:** `origin/feature/faz2-thermal-ablation` başarılı.
- **PR linki:** https://github.com/batukucukaydin/race-energy-orchestrator/pull/new/feature/faz2-thermal-ablation
- **Test:** Python 3.10 ile **39/39**; ruff/mypy temiz.
- **Çalışma ağacı:** commit sonrası temiz.
- **Sıradaki adım:** Aynı branch’te oracle/DP üst sınırı ve fizik tabanlı tur süresi.

---

## 2026-12-05 15:42 +03 — Oracle Commit/Push

- **Commit:** `5ce26c5 Add perfect-foresight oracle to strategy ablation`
- **Branch:** `feature/faz2-thermal-ablation`
- **Push:** başarılı (`4d4b85b..5ce26c5`).
- **Oracle sonucu:** guarded fixed’ten **0.049–0.147 s** hızlı (gerçek telemetri), sentetikte **0.130 s**. Headroom var ama küçük; tur süresi modeli ana darboğaz.
- **Test:** Python 3.10 ile **39/39**; ruff/mypy temiz (19 kaynak dosya).
- **Çalışma ağacı:** temiz.
- **Sıradaki adım:** fizik tabanlı tur süresi modeli; oracle proxy’nin sınırını gösterdi.

---

## 2026-12-05 15:45 +03 — LP Oracle Commit/Push

- **Commit:** `be1e57d Use LP perfect-foresight oracle for ablation`
- **Push:** başarılı (`1f0bae0..be1e57d`).
- **Test:** Python 3.10 + 3.12 (`/tmp/reo-venv`) **39/39**; ruff/mypy temiz (19 dosya).
- **Oracle sonucu (gerçek telemetri):**
  - Suzuka: oracle **88.852**, guarded **88.901**, predictive **88.945**
  - Monaco: oracle **71.783**, guarded **71.838**, predictive **71.896**
  - Melbourne: oracle **81.662**, guarded **81.809**, predictive **81.794**
- **Yorum:** Gerçek headroom 0.049–0.147 s; predictive oracle’dan 0.093–0.132 s yavaş. Kazanç enerji miktarından değil, dağıtımdan geliyor. Tur süresi modeli hâlâ ana darboğaz.

---

## 2026-12-05 15:55 +03 — PR #1 Merged

- **PR:** #1 `Faz 2: physical thermal model, 2026 limits, and fair ablation`
- **URL:** https://github.com/batukucukaydin/race-energy-orchestrator/pull/1
- **CI:** `test (3.12)` ve `test (3.13)` **passed**.
- **Merge:** squash merge; merge commit `d69db4a`.
- **Local main:** `origin/main` ile güncellendi.
- **Feature branch:** `feature/faz2-thermal-ablation` korunuyor.
- **Doğrulama:** 39/39 test; ruff/mypy temiz.
- **Not:** Bu log girişi docs-only olarak `main`’e eklendi.

---

## 2026-12-06 16:39 +03 — Physics-Informed Lap Time

- **Branch:** `feature/faz2-physics-laptime`
- **Yeni modül:** `physics.py`
- **Yaklaşım:** Point-mass, aynı mesafe üzerinde yerel delta-time modeli.
  - 768 kg vehicle mass
  - 1.00 m² drag area
  - 0.015 rolling resistance
  - 1.60 traction coefficient
- **Yeni metrikler:**
  - `lap_time_physics_s`
  - `physics_gain_s`
  - `physics_requested_gain_s`
  - `physics_constraint_loss_s`
- **Ablation:** proxy ve physics metriği birlikte dönüyor.
- **Test:** 41/41 (Python 3.12, `/tmp/reo-venv`); ruff/mypy temiz (20 dosya).

Gerçek telemetri:

| Durum | Guarded physics | Predictive physics | Oracle physics |
|---|---:|---:|---:|
| Suzuka Q | 88.808 | **88.480** | 88.961 |
| Monaco Q | 71.313 | **70.445** | 71.634 |
| Melbourne R | 81.466 | **81.216** | 81.842 |

**Kritik bulgu:** Proxy-optimal oracle, fizik metriğinde predictive’in gerisinde kalıyor. Yani iki metrik aynı yönü göstermiyor:
- Proxy: guarded ≥ predictive; oracle en iyi.
- Physics: predictive > guarded > oracle.

Bu, oracle’ın hâlâ **proxy objective** ile çözüldüğünü ve fizik modelinin oracle’a dahil edilmediğini gösteriyor. Sıradaki adım: oracle objective’ini physics metriğine bağlamak veya tam lap simülasyonu.

---

## 2026-12-06 16:42 +03 — PR #2 Merged

- **PR:** #2 `Faz 2: physics-informed lap-time delta metric`
- **URL:** https://github.com/batukucukaydin/race-energy-orchestrator/pull/2
- **CI:** `test (3.12)` ve `test (3.13)` **passed**.
- **Merge:** squash merge; merge commit `f681e0f`.
- **Local main:** `origin/main` ile güncellendi.
- **Feature branch:** `feature/faz2-physics-laptime` korunuyor.
- **Test:** 41/41; ruff/mypy temiz (20 kaynak dosya).
- **Kritik bulgu:** Proxy-optimal oracle, fizik metriğinde predictive’in gerisinde. Proxy ve physics aynı yönü göstermiyor.
- **Sıradaki adım:** Oracle objective’ini physics’e bağlamak veya tam lap simülasyonu; ardından MGU-K Override ve validation/Monte Carlo.

---

## 0. Kısa Özet

Bu dosya, DeepSeek’in bu proje üzerinde yaptığı **analiz**, **test çalıştırmaları**, **gerçek telemetri incelemeleri**, **doğrulama adımları** ve kullanıcı onayıyla uygulanan **Faz 0 geliştirmelerini** tarih/saat sırasıyla kaydeder.

Ayrıca projenin nasıl geliştirileceğine dair **fazlara ayrılmış, adım adım bir plan** içerir.

### Önemli garantiler

- **01:00–02:30 analiz fazı salt-okunurdu; hiçbir kaynak kod dosyası değiştirilmedi.**
- **19:06 sonrası Faz 0 uygulaması kullanıcı onayıyla yapıldı.**
- **DeepSeek hiçbir commit atmadı.** Ancak 2026-11-27 19:32:48 +03’te harici bir süreç `4865fcb Use schedule-backed event and session calendar` commit’ini oluşturdu.
- **Sistem genelinde paket kurulmadı/güncellenmedi.** Proje içinde `.venv` oluşturuldu ve `uv sync` ile bağımlılıklar kuruldu; `uv.lock` güncellendi.
- **Kullanıcı dosyası silinmedi.** Yalnızca üretilmiş `build/` ve `src/*.egg-info/` temizlendi; `web/` dosyaları `src/race_energy_orchestrator/web/` altına taşındı.
- Testler: **39/39 geçti** (Python 3.10; 3.12 önceki doğrulama 32/32, yerel `.venv` I/O sorunu nedeniyle bu oturumda tamamlanamadı).
- Repo durumu: Faz 0/1 dosyaları değiştirildi; `git status` çıktısı aşağıda.
- Kullanıcıya ait şu untracked dosyalara dokunulmadı:
  - `assets/medium/`
  - `medium-article-draft.md`
  - `medium-article-feature.md`

> Not: Bu untracked dosyalar kullanıcıya aittir; DeepSeek tarafından oluşturulmadı ve değiştirilmedi.

---

## 1. Zaman Çizelgesi

Saatler, oturum ve dosya sistemi kayıtlarından **yaklaşık** olarak alınmıştır. Kesin olan tek zaman, bu dosyanın oluşturulduğu `2026-11-27 19:06:08 +03` anıdır.

| Zaman (yaklaşık) | Adım | Yapılan iş | Dosya değişikliği |
|---|---|---|---|
| 2026-11-27 ~01:00 | 1 | Proje envanteri, git geçmişi, dosya yapısı | Yok |
| 2026-11-27 ~01:05 | 2 | README, `pyproject.toml`, `package.json` incelemesi | Yok |
| 2026-11-27 ~01:10 | 3 | `config.py`, `model.py`, `strategy.py` okuması | Yok |
| 2026-11-27 ~01:15 | 4 | `segmentation.py`, `data.py`, `metrics.py` okuması | Yok |
| 2026-11-27 ~01:20 | 5 | `live.py`, `stint.py`, `scenarios.py` okuması | Yok |
| 2026-11-27 ~01:25 | 6 | `api.py`, `session_cache.py`, `cli.py`, `pages.py` okuması | Yok |
| 2026-11-27 ~01:30 | 7 | `report.py` (1702 satır), `web/` ve testlerin incelenmesi | Yok |
| 2026-11-27 ~01:35 | 8 | Testlerin çalıştırılması: 23 test geçti | Yok |
| 2026-11-27 ~01:40 | 9 | Kurulu paket sürümlerinin kontrolü | Yok |
| 2026-11-27 ~01:45 | 10 | Gerçek FastF1 telemetrisiyle Suzuka/Monaco/Melbourne analizi | Yok |
| 2026-11-27 ~02:00 | 11 | 243 konfigürasyonlu duyarlılık taraması | Yok |
| 2026-11-27 ~02:15 | 12 | FastF1 2026 takvimi ve event çözümlemesi doğrulaması | Yok |
| 2026-11-27 ~02:20 | 13 | Resmî FIA/F1 2026 regülasyon ve takvim kontrolü | Yok |
| 2026-11-27 ~02:25 | 14 | Frontend/backend tekrarı, deployment ve paketleme incelemesi | Yok |
| 2026-11-27 ~02:30 | 15 | Testlerin tarih bağımlılığı ve event resolution bulguları | Yok |
| 2026-11-27 ~18:50 | 16 | Git durumu tekrar denemesi; `mmap`/SIGBUS hatası teşhisi | Yok |
| 2026-11-27 ~19:00 | 17 | `git status` tekrar denemesi; repo temizliği doğrulaması | Yok |
| 2026-11-27 19:06 | 18 | Bu çalışma günlüğü ve plan dosyasının oluşturulması | **Sadece bu dosya** |
| 2026-11-27 ~19:08 | 19 | Kullanıcıdan Faz 0.1 + 0.2 + 0.3 + 0.5 onayı alındı | Yok |
| 2026-11-27 ~19:10 | 20 | 2026 takvimi FastF1’den üretildi, `data/2026_calendar.json` yazıldı | **Yeni veri dosyası** |
| 2026-11-27 ~19:12 | 21 | `calendar.py` eklendi: event/session çözümleme + availability | **Yeni modül** |
| 2026-11-27 ~19:14 | 22 | `config`, `data`, `api`, `report`, `cli` yeni takvime bağlandı | **Kod değişikliği** |
| 2026-11-27 ~19:16 | 23 | Tarih bağımsız testler ve `tests/test_calendar.py` eklendi | **Test değişikliği** |
| 2026-11-27 ~19:18 | 24 | Frontend seans seçenekleri event/session availability’ye bağlandı | **JS değişikliği** |
| 2026-11-27 ~19:20 | 25 | README ve `docs/` statik kopyası güncellendi | **Doküman/asset** |
| 2026-11-27 ~19:25 | 26 | `scripts/update-calendar.py` eklendi; testler 30/30 geçti | **Yeni script** |

---

## 2. Adım Adım Yapılanlar

### Adım 1 — Proje envanteri

**Ne yapıldı:**

- Proje kök dizini listelendi.
- Git geçmişi, branch’ler ve çalışma ağacı durumu incelendi.
- Kaynak, test, web, docs, scripts ve cache klasörleri haritalandı.

**Komutlar / araçlar:**

```bash
ls -la
git log --oneline -20
git branch -a
git status --short
```

**Bulgular:**

- Ana branch: `main`
- Son commit: `af32ebc Add session cache with failure cooldown`
- Son commit tarihi: `2026-10-11 14:10:32 +0300`
- Proje iki ayrı sunum katmanı içeriyor:
  - `src/race_energy_orchestrator/report.py` — eski, monolitik HTML dashboard üreticisi.
  - `web/` — ayrı FastAPI backend’iyle çalışan yeni SPA.
- `work/fastf1-cache` yaklaşık **152 MB**.
- `docs/`, `site/`, `dist/`, `outputs/` türetilmiş dosyalar içeriyor.

**Dosya değişikliği:** Yok.

---

### Adım 2 — Dokümantasyon ve bağımlılık incelemesi

**Ne yapıldı:**

- `README.md` baştan sona okundu.
- `pyproject.toml`, `package.json`, `.gitignore`, `.gitattributes` incelendi.
- README’deki mimari, veri sınırları ve API sözleşmeleri kodla karşılaştırıldı.

**Bulgular:**

- README, `predictive_mpc`’nin gerçek MPC olmadığını dürüstçe söylüyor.
- README “24 configured venues” diyor; 2026 gerçek takvimi 23 yarış.
- `requires-python >=3.10`; kurulu ortam Python **3.10.5** ve Python 3.10 Ekim 2026’da EOL oldu.
- Bağımlılıklar alt sınırla belirtilmiş; lockfile yok:
  - `fastf1>=3.0`
  - `numpy>=1.24`
  - `pandas>=2.0`
  - `plotly>=5.0`
  - `fastapi>=0.115`
  - `uvicorn[standard]>=0.30`

**Dosya değişikliği:** Yok.

---

### Adım 3 — Enerji modeli ve strateji kodunun okunması

**Okunan dosyalar:**

- `src/race_energy_orchestrator/config.py`
- `src/race_energy_orchestrator/model.py`
- `src/race_energy_orchestrator/strategy.py`

**Tespitler:**

1. `EnergyConfig` içinde 2026 tarzı parametreler var:
   - MGU-K deploy/regen: 350 kW
   - Kullanılabilir enerji: 4.0 MJ
   - Başlangıç/minimum/finish: 3.15 / 0.18 / 0.45 MJ
   - Deploy/regen verimi: 0.96 / 0.72
   - Termal yumuşak/sert limit: 58 / 68 °C
   - Look-ahead: 30 s
2. `fixed_map` stratejisi SoC’ye bakmadan yüksek güç isteyebiliyor.
3. `predictive_mpc` adına rağmen:
   - Sayısal optimizasyon yok.
   - Cost function çözümü yok.
   - Receding horizon yok.
   - Sadece 30 s içindeki ilk uzun düzlüğe göre rezerv bütçeliyor.
4. Enerji dengesi explicit Euler ile ilerliyor; iç tutarlı.
5. Termal model çok zayıf:
   - 350 kW deploy ≈ 0.012 °C/s ısıtıyor.
   - 15 °C farkta soğuma ≈ 0.27 °C/s.
   - Gerçek telemetride batarya 43 °C’den 42.9 °C’ye çıkıp tur sonunda ~31 °C’ye düşüyor.
   - Termal limit normal koşullarda hiç devreye girmiyor.

**Dosya değişikliği:** Yok.

---

### Adım 4 — Segmentasyon, veri ve metrik kodunun okunması

**Okunan dosyalar:**

- `src/race_energy_orchestrator/segmentation.py`
- `src/race_energy_orchestrator/data.py`
- `src/race_energy_orchestrator/metrics.py`

**Tespitler:**

- Segmentasyon tamamen eşik tabanlı:
  - Fren, yavaş viraj, hızlı viraj, hızlanma, düzlük.
  - X_MODE/Z_MODE çıkarımı telemetriden yapılıyor; gerçek aktif aero durumu değil.
- Düzlük grupları run-length ile bulunuyor; tek örneklik gaz düşüşü grubu bölebiliyor.
- `energy_value` katsayıları elle ayarlanmış.
- Veri yükleme:
  - Her zaman seçilen sürücünün **en hızlı turu** alınıyor.
  - Pit turu, safety car, in/out lap filtresi yok.
  - Hava/pist sıcaklığı, lastik, yakıt yükü yok.
  - Sadece `get_car_data().add_distance()` kullanılıyor; GPS/pozisyon yok.
- Metrikler:
  - `lap_time_proxy_s` fiziksel tur simülasyonu değil.
  - Deploy kazancı ve regen cezası keyfi katsayılara dayanıyor.
  - `clipping_control_score` 100’den clipping/termal süre çıkarıyor; hiç deploy etmeyen strateji de 100 alabilir.
  - `max_speed_loss_kmh` 12 km/h ile sınırlandırılmış.

**Dosya değişikliği:** Yok.

---

### Adım 5 — Karar akışı, stint planı ve senaryoların okunması

**Okunan dosyalar:**

- `src/race_energy_orchestrator/live.py`
- `src/race_energy_orchestrator/stint.py`
- `src/race_energy_orchestrator/scenarios.py`

**Tespitler:**

- `live.py` dört komut üretiyor:
  - `DEPLOY NOW`
  - `REGEN PRIORITY`
  - `ENERGY HOLD`
  - `THERMAL PROTECT`
- Komutlar öncelik sıralı kural listesi; histerezis yok.
- `confidence_pct` skoru:
  - `65 + 20 * sıcaklık güveni + 15 * risk güveni`
  - Risk 0.5 iken en yüksek güveni veriyor; sezgisel olarak ters.
  - Kalibre edilmemiş.
- Stint planı:
  - `BUILD`, `NORMAL`, `ATTACK`, `RECOVER`, `COOL` modları.
  - Tek turu lineer ölçekliyor.
  - Başlangıç SoC’si yüklenen turun sonundan geliyor; kullanıcı mevcut yarış state’ini giremiyor.
  - 3. adımda attack yapılamazsa sonraki turlarda bir daha attack moduna geçemiyor.
- Senaryolar:
  - `baseline`, `hot`, `low_soc`, `thermal_stress`.
  - Termal model zayıf olduğu için `thermal_stress` beklenen etkiyi üretmiyor.

**Dosya değişikliği:** Yok.

---

### Adım 6 — API, önbellek, CLI ve destek sayfalarının okunması

**Okunan dosyalar:**

- `src/race_energy_orchestrator/api.py`
- `src/race_energy_orchestrator/session_cache.py`
- `src/race_energy_orchestrator/cli.py`
- `src/race_energy_orchestrator/pages.py`

**Tespitler:**

- `SessionCache` iyi tasarlanmış:
  - LRU + TTL
  - Single-flight `Future`
  - Failure cooldown
  - `clear` sırasında yarışan load’u ezmeme
- API:
  - FastAPI + Pydantic response modelleri.
  - `/api/session`, `/api/metrics`, `/api/trace`, `/api/decision`, `/api/decisions`, `/api/explorer`, `/api/scenarios`, `/api/stint-plan`.
  - Timeout yok.
  - Hata taksonomisi zayıf: geçersiz sürücü/geçersiz seans/veri yok çoğunlukla `503`.
  - CORS sadece `localhost:8000`.
- `cli.py`:
  - `--synthetic-only` ile sentetik veri.
  - Varsayılan `--api-base http://localhost:8001`.
- `pages.py`:
  - Ayrı bir i18n sözlüğü ve inline JS/CSS.
  - `data-nav` linklerine `window.location.search` ekliyor; seçim korunuyor.

**Dosya değişikliği:** Yok.

---

### Adım 7 — Eski dashboard, web SPA ve testlerin incelenmesi

**Okunan dosyalar:**

- `src/race_energy_orchestrator/report.py` (1702 satır)
- `web/index.html`
- `web/explorer.html`
- `web/guide.html`
- `web/assets/app.js`
- `web/assets/styles.css`
- `tests/test_energy_model.py`
- `tests/test_session_cache.py`

**Tespitler:**

- `report.py` monolitik bir HTML üreticisi:
  - 1702 satır.
  - Inline CSS/JS.
  - Kendi i18n sözlüğü.
  - Plotly’yi inline gömüyor (~5 MB HTML).
- `web/` SPA aynı işi ikinci kez yapıyor:
  - Ayrı i18n sözlüğü.
  - Ayrı chart kodu.
  - Ayrı hata yönetimi.
- Nav seçimi:
  - `report.py:660` nav linklerine `selection_query` ekliyor.
  - `pages.py:140-141` `data-nav` linklerine `window.location.search` ekliyor.
  - `web/index.html` + `web/assets/app.js` nav linklerini güncellemiyor; seçim kaybı yalnızca yeni SPA’da.
- Testler:
  - 23 test geçiyor.
  - `tests/test_energy_model.py:224-226` tarihe bağımlı; 6 Aralık 2026’dan itibaren kırılacak.
  - Gerçek FastF1 verisiyle numerik regresyon testi yok.
  - Frontend/e2e testi yok.
  - `test_session_cache.py` güçlü ve değerli.

**Dosya değişikliği:** Yok.

---

### Adım 8 — Testlerin çalıştırılması

**Komut:**

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m pytest -p no:cacheprovider -q
```

**Sonuç:**

```text
....................... [100%]
23 passed
```

- `PYTHONDONTWRITEBYTECODE=1` ile `__pycache__` yazımı engellendi.
- `-p no:cacheprovider` ile `.pytest_cache` yazımı engellendi.
- Testler geçti; ancak kapsam ve gerçek veri doğrulaması sınırlı.

**Dosya değişikliği:** Yok.

---

### Adım 9 — Kurulu paket sürümlerinin kontrolü

**Kontrol edilen sürümler:**

| Paket | Sürüm |
|---|---|
| Python | 3.10.5 |
| FastF1 | 3.8.1 |
| NumPy | 2.2.6 |
| pandas | 2.3.3 |
| Plotly | 6.5.2 |
| FastAPI | 0.141.1 |
| Uvicorn | 0.52.4 |
| Pydantic | 2.12.5 |
| HTTPX | 0.28.1 |
| pytest | 9.0.2 |

**Tespit:**

- `pyproject.toml` alt sınırları eski; kurulu sürümler daha yeni.
- Lockfile olmadığı için tekrar üretilebilirlik garanti değil.
- Python 3.10 EOL.

**Dosya değişikliği:** Yok.

---

### Adım 10 — Gerçek FastF1 telemetrisiyle analiz

**Yöntem:**

- Projedeki mevcut FastF1 cache’i kullanıldı.
- Hiçbir yeni veri indirilmedi; cache’deki oturumlar okundu.
- Aşağıdaki durumlar için `fixed_map` ve `predictive_mpc` karşılaştırıldı:
  - Suzuka Q, LEC
  - Suzuka R, VER
  - Monaco Q, LEC
  - Monaco R, LEC
  - Melbourne R, LEC

**Sonuçlar:**

| Durum | Tur | Sabit proxy | Predictive proxy | Fark | Sabit clipping | Predictive clipping | Predictive final SoC | Maks. sıcaklık |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Suzuka Q, LEC | 89.28 s | 90.535 s | 88.927 s | **+1.608 s** | 39.28 s | 0.00 s | 0.671 MJ | 42.9 °C |
| Suzuka R, VER | 93.20 s | 94.282 s | 92.918 s | **+1.364 s** | 33.36 s | 0.00 s | 0.614 MJ | 42.9 °C |
| Monaco Q, LEC | 72.24 s | 72.250 s | 71.896 s | **+0.354 s** | 9.88 s | 0.00 s | 0.805 MJ | 42.9 °C |
| Monaco R, LEC | 75.68 s | 75.345 s | 75.326 s | **+0.018 s** | 2.40 s | 0.00 s | 1.231 MJ | 42.9 °C |
| Melbourne R, LEC | 82.12 s | 83.175 s | 81.794 s | **+1.382 s** | 33.08 s | 0.00 s | 0.455 MJ | 42.9 °C |

**Yorum:**

- Predictive her durumda sabit haritayı geçiyor.
- Clipping’i sıfırlıyor.
- Finish rezervini koruyor.
- Ancak bu kadar tutarlı kazanç, baseline’ın zayıflığından da kaynaklanıyor.
- Termal limit normal koşullarda hiç devreye girmiyor.
- Sonuçlar gerçek tur zamanı değil, proxy.

**Dosya değişikliği:** Yok.

---

### Adım 11 — 243 konfigürasyonlu duyarlılık taraması

**Denenen aralıklar:**

- Başlangıç SoC: 1.8 / 2.5 / 3.15 MJ
- Horizon: 15 / 30 / 45 s
- Ortam sıcaklığı: 20 / 28 / 36 °C
- Başlangıç batarya sıcaklığı: 43 / 52 / 64 °C
- 3 pist, 3×3×3×3 = 81 konfigürasyon → toplam **243 vaka**

**Sonuçlar:**

- Predictive’in sabit haritadan kötü çıktığı vaka: **0**
- Predictive clipping > 0 olan vaka: **0**
- Final SoC hedefin altına inen vaka: **0**
- Termal limitin devreye girdiği vakalar: yalnızca başlangıç 64 °C olan **18 vaka**
- Ortalama proxy kazancı: **~1.17 s**
- Minimum kazanç: **~0.335 s** (Monaco, 3.15 MJ, 15 s horizon, 36 °C, 64 °C başlangıç)
- Maksimum kazanç: **~1.76 s**

**Yorum:**

- Model kendi içinde tutarlı.
- Ancak “her zaman kazanma” sonucu, modelin dış doğrulaması olmadığı için ihtiyatla okunmalı.
- Termal senaryoların çoğu gerçekçi değil.

**Dosya değişikliği:** Yok.

---

### Adım 12 — FastF1 2026 takvimi ve event çözümlemesi

**Komutlar:**

```python
import fastf1
fastf1.Cache.enable_cache("work/fastf1-cache")
schedule = fastf1.get_event_schedule(2026)
```

**Sonuç:**

- FastF1 2026 takvimi **23 yarış** döndürüyor.
- Round 16: `Bahrain Grand Prix` / `Kuala Lumpur` / `2026-10-04`.
- Suudi Arabistan GP yok.
- Projedeki `F1_2026_EVENTS` listesi ise **24 yarış** ve şunları içeriyor:
  - `Sakhir` (12 Nisan)
  - `Jeddah` (19 Nisan)
- `fastf1.get_session(2026, "Sakhir", "Q")` → **Chinese Grand Prix / Shanghai**
- `fastf1.get_session(2026, "Jeddah", "Q")` → **Canadian Grand Prix / Montréal**

**Kritik sonuç:**

> FastF1 fuzzy matching, olmayan event adlarını sessizce başka yarışlara çözüyor. Proje dönen etkinliği doğrulamadığı için “Sakhir” seçimi Çin telemetrisini “Sakhir” etiketiyle gösterebilir.

**Dosya değişikliği:** Yok.

---

### Adım 13 — Resmî 2026 regülasyon ve takvim kontrolü

**Kontrol edilen kaynaklar:**

- FIA 2026 teknik regülasyon duyurusu
- Formula 1 2026 takvim sayfası
- 2026 sezon güncellemeleri

**Doğrulanan 2026 parametreleri:**

- MGU-K: 350 kW
- ICE: ~400 kW
- MGU-H kaldırıldı
- Tur başına geri kazanılabilir enerji: ~8.5 MJ
- Kullanılabilir enerji deposu: ~4 MJ
- Aktif aero: X-mode / Z-mode
- Öndeki araç deploy taper: 290 km/h sonrası azalır, 355 km/h’te sıfırlanır
- Takip eden araç MGU-K Override: 337 km/h’e kadar 350 kW + 0.5 MJ

**Projede eksik olanlar:**

- Hız-bağımlı deploy taper
- MGU-K Override
- Tur başına regen tavanı
- Aktif aero drag etkisi
- 50/50 ICE/electric
- Fuel flow / fuel burn
- Lastik / sıcaklık / rüzgâr
- Regülasyon sürümü/tarihi

**Dosya değişikliği:** Yok.

---

### Adım 14 — Frontend, deployment ve paketleme incelemesi

**Tespitler:**

- `scripts/build-worker.mjs` yalnızca statik dosya servis ediyor.
- `dist/server/index.js` içinde API proxy yok.
- `docs/` statik kopyası `/api/...` çağırıyor; yanında FastAPI yok.
- Statik deployment büyük ihtimalle “API Bağlı Değil” durumunda kalıyor.
- `web/` paketlenmiyor:
  - `pyproject.toml` sadece `src` altındaki paketleri buluyor.
  - `web/` wheel’e girmiyor.
  - `api.py` `_PROJECT_ROOT / "web"` bekliyor.
- CORS sadece `localhost:8000`; CLI raporu `localhost:8001` kullanıyor.
- API’de timeout, GZip, rate limit, structured log yok.
- `scripts/git-sync-once.sh` otomatik `git add -A`, commit ve push yapıyor; riskli.
- CI, lint, type check, Docker, LICENSE yok.
- `report.py`, `pages.py` ve `web/assets/app.js` üç ayrı i18n sözlüğü tutuyor.
- `web/` nav linkleri seçim parametrelerini taşımıyor; seçim kaybı var.

**Dosya değişikliği:** Yok.

---

### Adım 15 — Testlerin tarih bağımlılığı

**Tespit:**

`tests/test_energy_model.py:224-226`:

```python
yas_option = next(event for event in options.json()["events"] if event["event"] == "Yas Marina")
assert yas_option["data_available"] is False
assert client.get("/api/session", params={"year": 2026, "event": "Yas Marina"}).status_code == 409
```

- `event_data_available` yarış bitiş tarihine bakıyor.
- 6 Aralık 2026’dan itibaren Yas Marina `data_available=True` olacak.
- Bu test **6 Aralık 2026’da kırılacak**.
- Ayrıca 29 Mart 2026’dan önce çalıştırılsaydı varsayılan Suzuka `409` döneceği için başka testler de kırılırdı.

**Dosya değişikliği:** Yok.

---

### Adım 16 — Git durumu ve disk teşhisi

**İlk denemeler:**

```bash
git status --short
git diff --stat
```

**Sonuç:**

```text
fatal: mmap failed: Operation timed out
exit=128
```

Daha sonra:

```text
Exit code: 138 (SIGBUS)
```

**Tespitler:**

- Disk **%99 dolu**: 228 GB içinde ~2.5 GB boş.
- `.git/index` sağlam görünüyor; `index.lock` yok.
- `git log` çalışıyor; `git status`/`git diff` zaman zaman I/O hatası veriyor.
- Aynı repoda başka bir OpenCode oturumu ve 8000 portunda uvicorn çalışıyor.
- `git-auto-sync` veya yarım kalmış `git add` olabilir.
- Bu, kodla ilgili değil; ortam/disk kaynaklı.

**Son deneme:**

```text
$ git status --short
?? assets/medium/
?? medium-article-draft.md
?? medium-article-feature.md

$ git diff --stat
(çıktı yok)
```

**Sonuç:**

- Takip edilen dosyalarda değişiklik yok.
- Sadece untracked Medium dosyaları var.
- DeepSeek hiçbir kod dosyasını değiştirmedi.

**Dosya değişikliği:** Yok (bu günlük dosyası hariç).

---

### Faz 0 Uygulaması — 2026-11-27 19:08–19:25

Kullanıcı onayıyla Faz 0.1 + 0.2 + 0.3 + 0.5 uygulandı. Faz 0.4’ün bir kısmı da (hata taksonomisi) bu değişikliklerin içinde yapıldı.

#### Yapılan değişiklikler

| # | İş | Sonuç |
|---|---|---|
| 0.1 | Takvim FastF1’den üretildi | 23 etkinlik; `Sakhir`/`Jeddah` yok; `Sepang` var |
| 0.2 | Event resolution doğrulandı | Fuzzy match kaldırıldı; round number ile `get_session` |
| 0.3 | Seans bazlı availability | `FP1/FP2/FP3/Q/R/S/SQ`; gelecek seans `409` |
| 0.4 | Hata taksonomisi (kısmi) | `404` bilinmeyen event, `422` belirsiz/geçersiz seans, `409` gelecek seans, `503` veri yok |
| 0.5 | Tarih bağımsız testler | `calendar.now_utc` monkeypatch; 7 yeni test |

#### Yeni dosyalar

- `src/race_energy_orchestrator/calendar.py`
  - `EventInfo`, `EventSession`, `UnknownEvent`, `AmbiguousEvent`, `UnknownSession`
  - `resolve_event`, `resolve_session`, `session_available`
  - `event_options`, `all_session_codes`
  - `write_snapshot` ile FastF1’den JSON üretimi
- `src/race_energy_orchestrator/data/2026_calendar.json`
  - FastF1 3.8.1 `get_event_schedule(2026)` çıktısı
  - 23 etkinlik, seans başlangıçları UTC
- `tests/test_calendar.py`
  - 7 yeni test: takvim, alias, ambiguity, session availability, options
- `scripts/update-calendar.py`
  - Takvimi FastF1’den yeniden üretmek için

#### Değiştirilen dosyalar

- `src/race_energy_orchestrator/config.py`
  - Eski 24 etkinliklik hard-code liste ve `F1_2026_RACE_END_DATES` kaldırıldı.
  - `SUPPORTED_YEAR` ve `EnergyConfig` kaldı.
- `src/race_energy_orchestrator/data.py`
  - `event: int | str` desteği.
  - `source_detail` artık gerçek FastF1 event adını/location’ını gösteriyor.
  - Sentetik lap int round ile de çalışıyor.
- `src/race_energy_orchestrator/api.py`
  - `/api/options` artık `calendar.event_options()` kullanıyor.
  - `SessionResponse` yeni alanlar: `round_number`, `event_name`, `event_date`, `session_start_utc`.
  - `_build_session` seans availability kontrolü yapıyor.
  - `_session` cache anahtarı kanonik event/session kullanıyor.
  - `Sakhir` → `Sepang` alias’ı çalışıyor; `Jeddah` → `404`.
- `src/race_energy_orchestrator/report.py`
  - Eski takvim importları kaldırıldı; `calendar.event_options()` kullanılıyor.
  - Sprint ve Sprint Qualifying seçenekleri eklendi.
- `src/race_energy_orchestrator/cli.py`
  - Event/session çözümlemesi eklendi.
  - FastF1’e round number gönderiliyor.
- `tests/test_energy_model.py`
  - Tarih sabitleme (`_freeze_calendar`) eklendi.
  - 23 etkinlik, Sepang, Sakhir alias, Jeddah 404 kontrolleri eklendi.
- `tests/test_session_cache.py`
  - Availability testleri için tarih sabitleme eklendi.
- `web/assets/app.js`
  - Event’e göre seans seçenekleri.
  - Gelecek seanslar disabled.
  - Sprint/Sprint Qualifying desteği.
  - `Sakhir` alias’ı UI’da `Sepang`’a çözülüyor.
- `docs/assets/app.js`
  - `scripts/build-dashboard.sh` ile senkronize edildi.
- `README.md`
  - 23 etkinlik, seans bazlı availability, calendar snapshot notu.
- `pyproject.toml`
  - `data/*.json` package-data eklendi.

#### Doğrulama

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m pytest -p no:cacheprovider -q
# 30 passed
```

Gerçek API doğrulaması:

```text
/api/options          -> 200, 23 events, 7 session codes
/api/session?Suzuka   -> 200, round 3, Japanese Grand Prix, 89.28 s, 328 samples
/api/session?Jeddah   -> 404
/api/session?Yas Marina&Q -> 409
/api/session?Sakhir   -> 200, event = Sepang, round 16
```

`Suzuka Q` gerçek FastF1 cache’inden yüklendi:

```text
source_detail = FastF1 2026 Japanese Grand Prix (Suzuka) Q, driver LEC, lap 11
```

#### Kalan Faz 0 işleri

- 0.6 Event resolution testi: **tamamlandı** (`tests/test_calendar.py`).
- 0.7 Disk temizliği: **kullanıcı onayı bekliyor**; disk hâlâ ~%99 dolu.
- 0.8 Auto-sync’i durdur/kaldır: **kullanıcı onayı bekliyor**.

#### Git durumu (bu değişikliklerden sonra)

```text
 M README.md
 M docs/assets/app.js
 M pyproject.toml
 M src/race_energy_orchestrator/api.py
 M src/race_energy_orchestrator/cli.py
 M src/race_energy_orchestrator/config.py
 M src/race_energy_orchestrator/data.py
 M src/race_energy_orchestrator/report.py
 M tests/test_energy_model.py
 M tests/test_session_cache.py
 M web/assets/app.js
?? DEEPSEEK_WORK_LOG_2026-11-27.md
?? scripts/update-calendar.py
?? src/race_energy_orchestrator/calendar.py
?? src/race_energy_orchestrator/data/
?? tests/test_calendar.py
```

DeepSeek commit atmadı. Ancak **2026-11-27 19:32:48 +03**’te harici bir süreç `4865fcb Use schedule-backed event and session calendar` commit’ini oluşturdu; Faz 0 dosyalarının bir kısmı bu commit içinde. Kalan değişiklikler çalışma ağacında.

> Not: Bu commit DeepSeek tarafından atılmadı. Aynı repoda eşzamanlı çalışan başka bir OpenCode oturumu veya kullanıcı tarafından oluşturulmuş olabilir. DeepSeek commit/reset/amend yapmadı; yalnızca çalışma ağacını ve staged `git mv` taşımalarını bıraktı.

---

### Faz 1 Uygulaması — 2026-11-27 19:26–20:10

Kullanıcı onayıyla Faz 1 altyapı işleri uygulandı.

| # | İş | Sonuç |
|---|---|---|
| 1.1 | Python 3.12/3.13 | `requires-python = ">=3.12"`, `.python-version` = 3.12 |
| 1.2 | Lockfile | `uv.lock` üretildi; 68 paket çözüldü |
| 1.3 | CI | `.github/workflows/ci.yml`; pytest + ruff + mypy, Python 3.12/3.13 matrisi |
| 1.4 | `web/` paketleme | `src/race_energy_orchestrator/web/` altına taşındı; wheel’e dahil |
| 1.5 | Docker | `Dockerfile`, `compose.yaml`, `.dockerignore`, healthcheck |
| 1.6 | CORS / API base | `REO_CORS_ORIGINS`; frontend `reo-api-base` meta etiketi |
| 1.7 | Timeout / GZip / log | `REO_LOAD_TIMEOUT_S`, GZip, `X-Request-ID`, structured log |
| 1.8 | Cache metrikleri | `/api/cache/stats`; hit/miss/load/coalesced/eviction sayaçları |
| 1.9 | FastF1 3.9 uyumu | `Cache.configure`, `pick_drivers`; 3.8 fallback korundu |

#### Yeni dosyalar

- `uv.lock`
- `.python-version`
- `Dockerfile`
- `compose.yaml`
- `.dockerignore`
- `.github/workflows/ci.yml`

#### Değiştirilen dosyalar

- `pyproject.toml` — Python 3.12, güncel bağımlılık aralıkları, dev extras, ruff/mypy config, package-data
- `.gitignore` — `.venv`, `.ruff_cache`, `.mypy_cache`, `build/`
- `README.md` — Quickstart, Docker, environment variables
- `src/race_energy_orchestrator/web/` — `web/` buraya taşındı; meta API base
- `src/race_energy_orchestrator/api.py` — GZip, CORS env, request log, timeout, cache stats, web root
- `src/race_energy_orchestrator/data.py` — FastF1 3.9 cache/driver API uyumu
- `src/race_energy_orchestrator/session_cache.py` — metrik sayaçları
- `tests/test_energy_model.py` — timeout + cache stats testleri
- `tests/test_session_cache.py` — cache stats testi
- `docs/assets/app.js`, `dist/server/index.js` — build ile senkronize edildi

#### Doğrulama

```text
Python 3.12 pytest: 32 passed
Python 3.10 pytest: 32 passed
ruff check: All checks passed
mypy: Success: no issues found in 17 source files
wheel: web/html + data/2026_calendar.json dahil
GZip: /api/trace -> content-encoding: gzip
X-Request-ID: mevcut
/api/cache/stats: hit/miss/load sayaçları dönüyor
```

#### Kalan Faz 1 notları

- Docker imajı henüz lokal olarak build edilmedi; Dockerfile/CI hazır.
- Python 3.13 CI matrisi lokal olarak test edilmedi; 3.12 doğrulandı.
- `4865fcb` harici commit’i (19:32:48) DeepSeek tarafından atılmadı.
- `git mv` ile `web/` → `src/race_energy_orchestrator/web/` taşıması staged durumda; commit edilmedi.
- Statik `docs/` hâlâ API’siz; ayrı API deploy veya worker proxy Faz 2/3.
- Disk kritik: **~273 MB boş, %100 dolu**; `git status`/`git diff` yeniden `mmap failed` verebiliyor. `uv sync` `.venv` oluşturdu; gerekirse `.venv`, `dist/` ve `work/fastf1-cache` temizlenebilir (yeniden üretilebilir).
- Auto-sync hâlâ durdurulmadı.
- UI nav seçimi ve `outputs/`/`site/` temizliği sonraki fazlarda.

#### Güncel git durumu (20:10 +03)

- **Harici commit:** `4865fcb Use schedule-backed event and session calendar` (DeepSeek atmadı).
- **Staged:** `web/` → `src/race_energy_orchestrator/web/` taşımaları (`git mv`).
- **Modified:** `.gitignore`, `README.md`, `docs/*`, `pyproject.toml`, `scripts/build-dashboard.sh`, `src/race_energy_orchestrator/{ablation,api,calendar,cli,config,data,metrics,model,report,scenarios,session_cache,stint,strategy}.py`, `src/race_energy_orchestrator/web/*`, `tests/*`.
- **Untracked:** `.dockerignore`, `.github/`, `.python-version`, `Dockerfile`, `compose.yaml`, `uv.lock`, `src/race_energy_orchestrator/ablation.py`.
- **Ignored/generated:** `.venv/`, `dist/`, `build/`, `src/*.egg-info/`.
- **Commit edilmedi.** DeepSeek `git add`, `commit`, `reset` veya `amend` yapmadı; yalnızca `git mv` ile dosya taşıdı.
- **20:25 itibarıyla** disk 273 MB’a düştü; `git status` yeniden `mmap failed: Operation canceled` verdi. Son başarılı durum 20:10 çıktısıdır.

---

### Faz 2 — İlk Dilim: Termal Model + 2026 Limitleri (2026-12-05 15:14 +03)

Faz 2’nin ilk diliminde model fiziği iyileştirildi.

#### Yapılan değişiklikler

| # | İş | Sonuç |
|---|---|---|
| 2.1 | Lumped termal model | Batarya ısı kapasitesi, güç kaybı ve soğutma ayrı modellendi |
| 2.2 | 2026 hız taper’ı | 290 km/h’den sonra deploy azalıyor, 355 km/h’de sıfır |
| 2.3 | Tur başına regen tavanı | 8.5 MJ/lap; aşılırsa `regen_limited` |
| 2.4 | Speed/regen limit ayrımı | Hız limiti artık clipping sayılmıyor |
| 2.5 | Metrikler | `speed_limited_duration_s`, `regen_limited_duration_s` |
| 2.6 | Stint termal/regen | Yeni termal model ve regen tavanı stint planına uygulandı |
| 2.7 | Explorer durumu | `speed_limited` / `regen_limited` artık “Incident” olarak görünüyor |

#### Termal model

Eski model:

- 350 kW deploy, 60 s → ~0.74 °C
- 43 °C’den 15 °C farkta soğuma → 0.27 °C/s
- Termal limit normal koşullarda hiç devreye girmiyordu.

Yeni model:

\[
T_{k+1}=T_k+\frac{(P_{dep}h_{dep}+P_{reg}h_{reg}-c(T_k-T_{amb}))\Delta t}{C_{th}}
\]

- \(C_{th}=45\) kJ/°C
- \(h_{dep}=0.025\), \(h_{reg}=0.030\)
- \(c=0.30\) kW/°C

Sonuç:

- 350 kW deploy, 60 s → **48.67 °C**
- 0 kW, 60 s → **37.0 °C**
- Baseline sentetik tur: maks. **43.4 °C**, termal limit yok
- Hot sentetik tur (52 °C / 36 °C): maks. **52.3 °C**
- Thermal stress (64 °C / 34 °C): termal limit **2.45 s** (predictive), **19.43 s** (fixed)

#### 2026 limitleri

- `deploy_taper_start_kmh = 290`
- `deploy_taper_end_kmh = 355`
- `max_regen_energy_mj_per_lap = 8.5`
- Hız limiti ayrı `speed_limited` bayrağı; clipping’e dahil edilmiyor.
- Regen tavanı ayrı `regen_limited` bayrağı.

#### Gerçek telemetri — yeni model

| Durum | Fixed proxy | Predictive proxy | Fark | Fixed clipping | Pred clipping | Speed-limited (pred) | Maks. sıcaklık |
|---|---:|---:|---:|---:|---:|---:|---:|
| Suzuka Q | 90.410 s | 88.945 s | **+1.465 s** | 36.60 s | 0.00 s | 6.64 s | 43.30 °C |
| Monaco Q | 72.250 s | 71.896 s | **+0.354 s** | 9.88 s | 0.00 s | 0.00 s | 43.95 °C |
| Melbourne R | 83.155 s | 81.794 s | **+1.362 s** | 32.88 s | 0.00 s | 0.00 s | 43.24 °C |

#### 72 konfigürasyon taraması

- Predictive’in sabit haritadan kötü çıktığı vaka: **0**
- Predictive clipping > 0: **0**
- Final SoC hedefin altına inen vaka: **0**
- Termal limit devreye giren vaka: **26** (hepsi 64 °C başlangıç)
- Ortalama proxy kazancı: **1.003 s**
- Minimum kazanç: **0.241 s** (Monaco, 3.15 MJ, 15 s horizon, 36 °C, 64 °C)
- Ortalama speed-limited süre: **1.43 s**

#### Adil baseline / ablation

`/api/ablation` ve `compare_strategies` eklendi. Beş strateji karşılaştırılıyor:

1. `fixed_map` — legacy, muhafazakâr regen
2. `fixed_map_fair` — aynı agresif regen, enerji guard’ı yok
3. `fixed_map_guarded` — aynı agresif regen + finish rezerv guard’ı
4. `predictive_mpc` — look-ahead
5. `oracle` — tüm turu bilen perfect-foresight enerji dağıtım benchmark’ı

Gerçek telemetri sonuçları:

| Durum | Fixed | Fair fixed | Guarded fixed | Predictive |
|---|---:|---:|---:|---:|
| Suzuka Q proxy | 90.410 | 90.272 | **88.901** | 88.945 |
| Monaco Q proxy | 72.250 | 72.092 | **71.838** | 71.896 |
| Melbourne R proxy | 83.155 | 83.029 | 81.809 | **81.794** |

Sentetik turda oracle sonucu:

| Strateji | Proxy | Clipping | Deploy | Regen | Final SoC |
|---|---:|---:|---:|---:|---:|
| Fixed | 102.997 | 37.55 s | 4.61 MJ | 2.66 MJ | 0.263 MJ |
| Fair fixed | 102.930 | 36.19 s | 4.92 MJ | 3.24 MJ | 0.364 MJ |
| Guarded fixed | 101.366 | 0.00 s | 4.66 MJ | 3.24 MJ | 0.634 MJ |
| Predictive | 101.400 | 0.00 s | 4.82 MJ | 3.24 MJ | 0.465 MJ |
| **Oracle** | **101.236** | 0.00 s | 4.83 MJ | 3.24 MJ | 0.450 MJ |

**Kritik bulgu 1:** Guarded fixed, Suzuka ve Monaco’da predictive’ten **daha hızlı** (0.044 s ve 0.058 s). Melbourne’da predictive yalnızca **0.015 s** önde. Yani mevcut look-ahead’in tur süresi katkısı ölçülebilir değil; eski “1.5 s kazanç” büyük ölçüde zayıf baseline’ın clipping’inden geliyordu.

**Kritik bulgu 2:** Oracle, guarded fixed’ten Suzuka’da **0.049 s**, Monaco’da **0.055 s**, Melbourne’da **0.147 s** ve sentetik turda **0.130 s** hızlı. Predictive ise oracle’dan sırasıyla **0.093 / 0.113 / 0.132 s** yavaş. Yani gerçek bir headroom var, ama küçük; kazanç daha çok **enerji miktarından değil, enerjinin doğru örneklere dağıtılmasından** geliyor. Bu, tur süresi modelinin hâlâ ana darboğaz olduğunu gösteriyor.

Predictive’in ek avantajı daha yüksek final SoC (Suzuka 0.677 vs 0.450; Monaco 0.805 vs 0.450) ama bu, aynı turda kullanılmayan enerji. Gerçek değeri ancak sonraki turlarda kanıtlanabilir.

Bu, Faz 2’nin en önemli sonucu: **model artık kendi kazancını abartmıyor; oracle bile büyük bir headroom göstermiyor.**

#### Testler

```text
Python 3.10 + 3.12: 39/39 passed
ruff: All checks passed
mypy: Success: no issues found in 19 source files
```

Not: 3.12 testleri `/tmp/reo-venv` içinde çalıştırıldı; proje içindeki `.venv` iCloud/APFS I/O’sunda takılıyor. README’ye `UV_PROJECT_ENVIRONMENT` notu eklendi.

#### Kalan Faz 2 işleri

- Gerçek MPC/DP (oracle sadece benchmark)
- MGU-K Override +0.5 MJ
- Aktif aero drag etkisi
- Fizik tabanlı tur süresi
- Validation harness + Monte Carlo
- Stint planner’ın gerçek yarış state’i
- UI nav seçimi / i18n birleştirme / ablation UI

---

## 3. Kritik Bulgular — Özet

> Not: Bu bölüm 01:00–02:30 analiz anındaki bulguları özetler. Faz 0 ile takvim/event ve seans availability bulguları düzeltildi; güncel durum için yukarıdaki **Faz 0 Uygulaması** bölümüne bakın.

### 3.1 En kritik 5 bulgu

1. **Takvim/event hatası**
   - Kod 24 yarışlık eski takvimi tutuyor.
   - Gerçek 2026 sezonu 23 yarış.
   - `Sakhir` → Çin GP, `Jeddah` → Kanada GP olarak sessizce çözülüyor.
   - Veri provenance’ı yanlış.

2. **“MPC” gerçek MPC değil**
   - Kural tabanlı, greedy look-ahead.
   - İsim ve API alanı yanıltıcı.
   - README dürüst; UI/API değil.

3. **Termal model gerçekçi değil**
   - Batarya neredeyse hiç ısınmıyor.
   - Termal limit normal koşullarda devreye girmiyor.
   - “Thermal stress” senaryosu anlamsız kalıyor.

4. **Tur süresi proxy’si keyfi**
   - Fiziksel tur simülasyonu yok.
   - Katsayılar kalibre değil.
   - “1.6 s kazanç” gerçek saniye değil.

5. **Baseline adil değil**
   - Sabit harita SoC’ye bakmıyor.
   - Predictive daha agresif regen yapıyor.
   - Kazancın bir kısmı look-ahead değil, regen farkı.

### 3.2 Diğer önemli bulgular

- Testler tarihe bağımlı; 6 Aralık 2026’da kırılacak.
- Python 3.10 EOL; lockfile yok; CI yok.
- Statik deployment’ta API yok.
- `web/` wheel’e girmiyor.
- CORS/API base uyumsuz.
- Üç ayrı i18n sözlüğü.
- Yeni SPA’da nav seçimi kayboluyor.
- Stint planında attack lap mantık hatası.
- Confidence skoru risk 0.5’te maksimum.
- Disk %99 dolu; git komutları ara sıra I/O hatası veriyor.
- `git-auto-sync.sh` riskli.

---

## 4. Mevcut Durum Tablosu

| Alan | Durum | Not |
|---|---|---|
| Kod çalışıyor mu? | ✅ | Testler 39/39 geçti (Python 3.10) |
| Gerçek telemetri | ✅ | FastF1 cache ile çalışıyor |
| Model doğruluğu | 🟡/❌ | Fiziksel doğrulama yok |
| 2026 uyumu | 🟡 | Taper + regen cap var; Override/aero/fuel yok |
| Takvim | ✅ | 23 etkinlik; Sepang; Sakhir alias; Jeddah 404 |
| Termal model | 🟡 | Lumped model eklendi; kalibrasyon/validasyon eksik |
| Test kapsamı | 🟡 | 39 test; cache/calendar/timeout/termal/ablation iyi; gerçek veri/e2e yok |
| Deployment | 🟡 | Docker/CI hazır; statik worker’da API yok |
| Paketleme | ✅ | `web/` + `data/` wheel’e dahil |
| CI/lint/type | ✅ | CI dosyası; lokal ruff/mypy temiz |
| Dokümantasyon | ✅ | README Quickstart + rehber |
| UI/UX | 🟡 | Şık; nav seçimi ve erişilebilirlik eksik |
| Disk | ❌ | ~273 MB boş, %100 dolu; git I/O sorunları |

---

## 5. Plan — Neler Yapacağız?

> Bu plan **öneridir**. Tarihler hedef tarihlerdir; öncelikler değişirse güncellenebilir.  
> Her fazın sonunda **çalışan, test edilmiş ve commit edilmeye hazır** bir durum hedeflenir.

### Faz 0 — Doğruluk ve güvenlik (27–28 Kasım 2026)

**Amaç:** Yanlış veri göstermeyi tamamen durdurmak.

| # | İş | Dosyalar | Kabul kriteri | Durum |
|---|---|---|---|---|
| 0.1 | Takvimi FastF1 schedule’dan üret | `calendar.py`, `data/2026_calendar.json` | 23 yarış; Sakhir/Jeddah yok; Sepang var | ☑ |
| 0.2 | Event çözümlemesini doğrula | `calendar.py`, `data.py`, `api.py` | Fuzzy match yok; round number kullanılıyor | ☑ |
| 0.3 | Seans bazlı availability | `calendar.py`, `api.py`, `web/` | Sıralama günü Q verisi 409 değil | ☑ |
| 0.4 | Hata taksonomisi | `api.py` | 404/409/422/503 ayrımı | ◐ |
| 0.5 | Tarih bağımsız testler | `tests/` | Testler her tarihte geçiyor | ☑ |
| 0.6 | Event resolution testi | `tests/test_calendar.py` | Sakhir/Jeddah yanlış eşleşmiyor | ☑ |
| 0.7 | Disk temizliği (kullanıcı onayı) | — | En az 10–20 GB boş | ☐ |
| 0.8 | Auto-sync’i durdur/kaldır | `scripts/` | Otomatik commit/push yok | ☐ |

**Faz 0 çıkış kriteri:**

- API yalnızca gerçekten var olan yarışları listeliyor.
- Yanlış event etiketiyle veri dönmüyor.
- Testler tarihe bağımlı değil.
- Repo temiz ve commit edilebilir.

---

### Faz 1 — Altyapı ve tekrar üretilebilirlik (29 Kasım–5 Aralık 2026)

**Amaç:** “Benim makinemde çalışıyor” durumundan çıkmak.

| # | İş | Dosyalar | Kabul kriteri | Durum |
|---|---|---|---|---|
| 1.1 | Python 3.12/3.13’e yükselt | `pyproject.toml`, `.python-version` | CI’da 3.12+ test | ☑ |
| 1.2 | Lockfile ekle | `uv.lock` | Temiz kurulum tekrar üretilebilir | ☑ |
| 1.3 | CI kur | `.github/workflows/ci.yml` | pytest + ruff + mypy | ◐ |
| 1.4 | `web/` paketle | `pyproject.toml`, `api.py` | `pip install .` sonrası UI açılıyor | ☑ |
| 1.5 | Dockerfile | `Dockerfile`, `compose.yaml` | Tek komutla çalışıyor | ◐ |
| 1.6 | CORS/API base | `api.py`, `web/` | CLI raporu ve SPA API’ye erişiyor | ☑ |
| 1.7 | Timeout/GZip/log | `api.py` | Yavaş FastF1 isteği 504 dönüyor | ☑ |
| 1.8 | Cache metrikleri | `session_cache.py`, `api.py` | Hit/miss/load süresi görünür | ☑ |

**Faz 1 çıkış kriteri:**

- `docker compose up` ile API + frontend çalışıyor.
- CI yeşil.
- Lockfile var.
- `pip install .` sonrası web asset’leri bulunuyor.

---

### Faz 2 — Model güvenilirliği (6–20 Aralık 2026)

**Amaç:** “Güzel demo”dan “savunulabilir model”e geçmek.

| # | İş | Dosyalar | Kabul kriteri | Durum |
|---|---|---|---|---|
| 2.1 | Adil baseline | `ablation.py`, `strategy.py` | Aynı regen politikasıyla ablation | ☑ |
| 2.2 | Enerji-farkında sabit harita | `strategy.py` | SoC guard’lı fixed map | ☑ |
| 2.3 | Oracle/DP üst sınır | `oracle.py` | “Ne kadar kaybediyoruz?” cevabı | ☑ |
| 2.4 | Termal modeli düzelt | `model.py`, `config.py` | Termal limit gerçekten ulaşılabilir | ◐ |
| 2.5 | 2026 hız taper’ı | `model.py` | 290→355 km/h eğrisi | ☑ |
| 2.6 | MGU-K Override | `model.py`, `config.py` | +0.5 MJ senaryosu | ☐ |
| 2.7 | Regen tavanı | `model.py` | Tur başına limit | ☑ |
| 2.8 | Fizik tabanlı tur süresi | yeni modül | Gerçek hız trace’i ile kalibre | ☐ |
| 2.9 | Validation harness | `tests/`, `scripts/` | MAE/RMSE + backtest raporu | ☐ |
| 2.10 | Monte Carlo | `scripts/` | Güven aralıkları | ☐ |

**Faz 2 çıkış kriteri:**

- Aynı koşullarda adil ablation raporu.
- Termal model gerçekçi.
- 2026 kural seti tam.
- Gerçek telemetri üzerinde doğrulama raporu.
- “Tur süresi kazancı” iddiası ya fiziksel modelle destekleniyor ya da “proxy” olarak etiketleniyor.

---

### Faz 3 — Gerçek optimizasyon (21 Aralık 2026–15 Ocak 2027)

**Amaç:** “MPC” adını hak etmek.

| # | İş | Dosyalar | Kabul kriteri | Durum |
|---|---|---|---|---|
| 3.1 | MPC/DP tasarımı | yeni modül | State/control/constraint tanımı | ☐ |
| 3.2 | Receding horizon | yeni modül | 1–5 Hz çözüm | ☐ |
| 3.3 | Pareto front | yeni modül | Tur süresi vs SoC vs termal | ☐ |
| 3.4 | Rule-based karşılaştırma | `strategy.py` | MPC vs heuristic | ☐ |
| 3.5 | Race-level simulator | yeni modül | Çoklu tur, yakıt, lastik | ☐ |
| 3.6 | Stint planner entegrasyonu | `stint.py` | Gerçek yarış state’i | ☐ |
| 3.7 | Explainability | `live.py`, UI | Kısıt bağlayıcı bilgisi | ☐ |
| 3.8 | UI what-if | `web/` | SoC/sıcaklık/horizon kontrolü | ☐ |

**Faz 3 çıkış kriteri:**

- `predictive_mpc` gerçekten optimizasyon çözüyor veya adı `lookahead` olarak değişiyor.
- MPC, rule-based’e karşı ölçülebilir avantaj sağlıyor.
- Çoklu tur senaryosu çalışıyor.
- UI’da kararın nedeni görülebiliyor.

---

### Faz 4 — Ürünleşme (16 Ocak–15 Şubat 2027)

**Amaç:** Güvenli, gözlemlenebilir, test edilmiş ürün.

| # | İş | Kabul kriteri | Durum |
|---|---|---|---|
| 4.1 | Observability | Log/metric/trace | ☐ |
| 4.2 | Auth/rate limit | API korumalı | ☐ |
| 4.3 | Redis/persistent cache | Çoklu worker | ☐ |
| 4.4 | Playwright e2e | Kritik akışlar testli | ☐ |
| 4.5 | Accessibility | Klavye + aria + kontrast | ☐ |
| 4.6 | Load test | p95 < hedef | ☐ |
| 4.7 | Model card + validation report | Dokümante | ☐ |
| 4.8 | LICENSE/CONTRIBUTING/SECURITY | Repo hazır | ☐ |

---

## 6. İlk 10 Somut İş — Önerilen Sıra

1. **Takvimi FastF1 schedule’dan üret**; `Sakhir`/`Jeddah` hayaletlerini kaldır.
2. **Event çözümlemesini doğrula**; yanlış eşleşmede hata dön.
3. **Seans bazlı availability** ekle.
4. **Tarih bağımlı testleri** düzelt; event resolution testi ekle.
5. **Lockfile + Python 3.12 + CI** kur.
6. **`web/` paketleme + Docker + API base/CORS** düzelt.
7. **Timeout, GZip, hata taksonomisi, cache metrikleri** ekle.
8. **Adil baseline + ablation** kur.
9. **Termal modeli** fiziksel hale getir.
10. **2026 hız taper’ı + Override + regen cap** ekle.

Bundan sonrası: validation harness → gerçek MPC → race simulator.

---

## 7. Karar Noktaları — Kullanıcı Onayı Gerekenler

Aşağıdaki sorular netleşmeden büyük kod değişikliklerine başlanmamalı:

1. **Projenin birincil amacı ne?**
   - Portföy / demo
   - Eğitim
   - Gerçek yarış mühendisliği prototipi
   - Ürün / SaaS

2. **Sadece 2026 mı, yoksa 2014–2027 çok sezon mu?**
   - Çok sezon, regülasyon profili katmanı gerektirir.

3. **`predictive_mpc` ne olacak?**
   - Gerçek MPC mi yazılacak?
   - Yoksa `predictive_lookahead` olarak mı yeniden adlandırılacak?

4. **Model doğruluğu için ne kadar veri/efor var?**
   - Tek pist mi, çok pist mi?
   - Gerçek telemetri backtest’i kabul edilecek mi?

5. **Deployment hedefi ne?**
   - Lokal demo
   - Cloudflare static + ayrı API
   - Docker / VPS
   - Üretim

6. **Kod değişikliği izni:**
   - Şu an sadece bu günlük dosyası oluşturuldu.
   - Faz 0’a başlamak için açık onay gerekiyor.

---

## 8. Sonraki Oturum Protokolü

Her yeni oturumda bu dosya güncellenecek:

1. Tarih/saat ekle.
2. Yapılan işi yaz.
3. Değiştirilen dosyaları listele.
4. Çalıştırılan komutları ve sonuçlarını yaz.
5. Test sonucunu yaz.
6. Açık kalan işleri işaretle.
7. Bir sonraki adımı belirt.

Örnek giriş:

```markdown
### 2026-11-28 10:00 +03 — Faz 0.1

**Yapılan:** FastF1 2026 schedule’dan takvim üretildi.
**Değiştirilen dosyalar:** `config.py`, `data.py`
**Komut:** `pytest -q`
**Sonuç:** 25 passed
**Sonraki adım:** Event resolution testi.
```

---

## 9. Sonuç

DeepSeek bu oturumda üç faz tamamladı:

**1. Analiz fazı (salt-okunur):**

- projeyi okudu,
- testleri çalıştırdı,
- gerçek telemetriyle modeli analiz etti,
- 2026 takvimini ve regülasyonları doğruladı,
- kritik hataları ve geliştirme fırsatlarını belirledi,
- bu çalışma günlüğü + plan dosyasını oluşturdu.

**2. Faz 0 uygulaması (kullanıcı onayıyla):**

- 2026 takvimi FastF1’den üretildi: **23 etkinlik**.
- `Sakhir`/`Jeddah` hayaletleri kaldırıldı; `Sakhir` legacy alias olarak `Sepang`’a bağlandı.
- Event resolution fuzzy match’ten çıkarıldı; FastF1’e **round number** gönderiliyor.
- Seans bazlı availability eklendi: `FP1/FP2/FP3/Q/R/S/SQ`.
- Gelecek seanslar `409`, bilinmeyen event `404`, geçersiz/ambiguous seçim `422`, veri yok `503`.
- Frontend event’e göre seans seçeneklerini gösteriyor; gelecek seansları disabled yapıyor.
- Testler tarihten bağımsız hale getirildi.
- `scripts/update-calendar.py` ile takvim yeniden üretilebilir.

**3. Faz 1 uygulaması (kullanıcı onayıyla):**

- Python 3.12+ hedefi ve `.python-version`.
- `uv.lock` ile tekrar üretilebilir kurulum.
- GitHub Actions CI: pytest + ruff + mypy, Python 3.12/3.13.
- `web/` paket içine taşındı; wheel’e HTML/CSS/JS ve takvim JSON’u dahil.
- Dockerfile + compose + healthcheck.
- CORS env, API base meta etiketi.
- FastF1 timeout, GZip, structured log, `X-Request-ID`.
- `/api/cache/stats` metrikleri.
- FastF1 3.9 `Cache.configure` / `pick_drivers` uyumu (3.8 fallback korundu).
- **32/32 test** Python 3.12 ve 3.10’da geçti; ruff/mypy temiz.

**4. Faz 2 ilk dilimi (kullanıcı onayıyla):**

- Lumped termal model: 45 kJ/°C ısı kapasitesi, %2.5/3.0 kayıp, 0.30 kW/°C soğutma.
- 2026 hız taper’ı: 290 → 355 km/h.
- Tur başına 8.5 MJ regen tavanı.
- `speed_limited` / `regen_limited` ayrı bayraklar.
- Stint planına yeni termal/regen modeli.
- **39/39 test** Python 3.10’da geçti; ruff/mypy temiz.
- Gerçek telemetri: Suzuka +1.465 s, Monaco +0.354 s, Melbourne +1.362 s (legacy fixed’e göre proxy).
- **Adil ablation:** guarded fixed, Suzuka/Monaco’da predictive’ten 0.044/0.058 s daha hızlı; Melbourne’da predictive yalnızca 0.015 s önde. Look-ahead’in tur süresi katkısı ölçülebilir değil.
- **Oracle:** guarded fixed’ten 0.049–0.147 s hızlı (gerçek telemetri), sentetikte 0.130 s. Headroom var ama küçük; kazanç enerji miktarından çok dağıtımda. Tur süresi modeli hâlâ ana darboğaz.
- 72 konfigürasyon: predictive legacy fixed’e göre hiç kötüleşmedi; termal limit 26 vakada (64 °C başlangıç).

Projenin en büyük değeri **fikir, veri hikâyesi ve açıklanabilir sunum**; en büyük eksiği artık **fizik tabanlı tur süresi, oracle/DP üst sınırı ve dış doğrulama**.

Bir sonraki önerilen adım:

> **Faz 2 devam:** oracle/DP üst sınır, fizik tabanlı tur süresi, validation harness ve Monte Carlo.
> Paralel: MGU-K Override, aktif aero drag, statik deployment API proxy’si, UI nav seçimi.

---

**Bu dosya DeepSeek tarafından 2026-11-27 19:06:08 +03 tarihinde oluşturulmuş; Faz 0 19:25 +03, Faz 1 20:10 +03, Faz 2 ilk dilim 2026-12-05 15:14 +03 itibarıyla eklenmiştir.**
