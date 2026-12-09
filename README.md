# akademik-yazim (v2)

Lisansüstü tez yazımı, araştırma yöntemi değerlendirmesi, APA 7 kaynak/DOI doğrulaması, hakemli dergi yayın süreçleri ve Ateşman (1997) **40–70** okunabilirlik kalibrasyonu için geliştirilmiş modüler (*Progressive Disclosure*) Antigravity / AI Agent Skill paketi.

## Dizin Yapısı

```text
akademik-yazim/
├── SKILL.md                                        # Ana yönlendirici ve çekirdek kurallar
├── README.md                                       # Paket ve CLI kullanım kılavuzu
├── .gitignore                                      # Python önbellek dışlama kuralları
├── references/
│   ├── kaynak-dogrulama-ve-apa7.md                 # Kaynak keşif sırası, erişim sınırları, sentez ve APA 7
│   ├── arastirma-tasarimi-ve-analiz.md             # Nicel/nitel/karma yöntem, veri analizi, etik ve mevzuat
│   ├── dogal-turkce-ve-yapi.md                     # Ateşman 40–70 kalibrasyonu, paragraf yapısı ve düzenleme
│   └── tez-hafizasi-ve-dergi-sureci.md             # Uzun tez hafıza yönetimi, IMRaD, cover letter ve hakeme yanıt
├── resources/
│   ├── tez_ve_hakem_sablonlari.md                  # Kavram sözlüğü, soru-bulgu matrisi ve hakem yanıt şablonları
│   └── akdeniz_auae_tez_bicim_rehberi.md           # Akdeniz Üniv. AUAE doğrulanmış tez biçim ve Turnitin rehberi
└── scripts/
    ├── atesman_denetle.py                          # Kelime sayımı, Ateşman (1997) 40–70 ve Türkçe üslup denetçisi
    └── kaynakca_dogrula.py                         # APA 7 metin içi–Kaynakça eşleşme ve Crossref/DOI doğrulayıcısı
```

## Kurulum

- **Proje bazlı (Antigravity / Universal):** Klasörü projenizin `.agents/skills/akademik-yazim/` dizinine yerleştirin.
- **Global (Antigravity & Skillshare):**
  - Doğrudan kurulum: `~/.gemini/config/skills/akademik-yazim/`
  - Skillshare üzerinden tüm hedeflere (`~/.gemini/skills/`, `~/.gemini/config/skills/`, `~/.claude/skills/` vb.) dağıtım:
    ```bash
    cp -R akademik-yazim ~/.config/skillshare/skills/akademik-yazim
    rm -rf ~/.config/skillshare/skills/akademik-yazim/.git
    skillshare sync -g --no-tui
    ```

## Doğrulama Betikleri (Yalnızca Python 3 Standart Kütüphanesi)

### 1. Okunabilirlik, Kelime Sayımı ve Üslup Denetimi (`atesman_denetle.py`)

```bash
python3 scripts/atesman_denetle.py makale.md
python3 scripts/atesman_denetle.py makale.md --min-words 5000 --max-words 6000 --strict
python3 scripts/atesman_denetle.py makale.md --json
```

### 2. APA 7 Atıf–Kaynakça Eşleşme ve Crossref/DOI Doğrulaması (`kaynakca_dogrula.py`)

```bash
# Çevrimiçi (yerel APA 7 eşleşmesi + Crossref REST API DOI/başlık/geri çekilme kontrolü)
python3 scripts/kaynakca_dogrula.py makale.md --strict

# Çevrimdışı (yalnızca bire bir metin içi atıf <-> Kaynakça ve biçim kontrolü)
python3 scripts/kaynakca_dogrula.py makale.md --offline --strict
```
