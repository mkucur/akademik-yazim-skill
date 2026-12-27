# akademik-yazim — Akademik Araştırma, Tez Yazımı ve Doğrulama Becerisi

> **English Summary:** `akademik-yazim` is a modular, zero-dependency Agent Skill, built first for Claude (Claude Code and claude.ai) and usable with any agent that reads `SKILL.md`, for graduate-level academic research, thesis/proposal writing, literature synthesis, methodological review, peer-reviewed journal workflows (IMRaD & Response to Reviewers), APA 7 / Crossref bibliography verification, and Turkish readability calibration (Ateşman, 1997; target range: 30–60). It also works with Codex, Gemini CLI, Antigravity, OpenCode, Cursor and GitHub Copilot. Built on the **Progressive Disclosure** architecture, it combines strict anti-hallucination rules with two standalone Python 3 standard-library CLI validators (`atesman_denetle.py` and `kaynakca_dogrula.py`).

**Hızlı kurulum (Claude Code):**

```bash
git clone https://github.com/mkucur/akademik-yazim-skill.git ~/.claude/skills/akademik-yazim
```

Sonra Claude'a *"akademik-yazim ile tez.docx dosyasını denetle"* yazmanız yeterlidir. claude.ai ve diğer yapay zekâ araçları için [Bölüm 3](#3-kurulum)'e bakın.

---

## 1. Proje Özeti ve Temel Yaklaşım

Yapay zekâ destekli akademik araştırma ve yazım süreçlerinde dört yapısal sorun sıklıkla ortaya çıkar: uydurma veya okunmamış kaynaklara dayalı atıf üretimi, kanıt gücünü aşan kesinlik iddiaları, mekanik çeviri kokan ya da aşırı ağdalı Türkçe cümleler ve uzun tez metinlerinde bölümler arası kavramsal kopukluk.

`akademik-yazim`, bu sorunları kural tabanlı çalışma ilkeleri ve deterministik doğrulama araçlarıyla çözmek üzere tasarlanmıştır:

- **Kaynak, Künye ve DOI Halüsinasyonunu Önleme:** Kaynak keşfi, kimlik doğrulaması, içerik okuması ve iddiaya uygunluk değerlendirmesi birbirinden ayrı işlemler olarak tanımlanır. Yalnızca Python 3 standart kütüphanesiyle çalışan `kaynakca_dogrula.py` aracı, metin içi APA 7 atıfları ile `Kaynakça` arasındaki bire bir eşleşmeyi ve Crossref REST API üzerinden DOI çözümlenmesini, yazar/yıl/başlık uyumunu ve geri çekilme (*retraction*) durumunu otomatik olarak denetler.
- **Erişim Düzeyi ve Kanıt Şeffaflığı:** Tam metni incelenen eserler, yalnızca özgün özeti görülen çalışmalar ve yalnızca bibliyografik kaydına ulaşılan yayınlar için açık kullanım sınırları koyar. Yalnızca özeti okunan bir makaleden sayfa numaralı doğrudan alıntı üretilmesini veya okunmamış birincil kaynağın kaynakçaya eklenmesini engeller.
- **Doğal Akademik Türkçe ve Ateşman (1997) 30–60 Kalibrasyonu:** Yüksek lisans ve doktora düzeyini gereksiz isimleştirmelerle veya takibi güç yan cümle zincirleriyle eşitlemez. `atesman_denetle.py` aracı; yazarın Türkçe düz yazısını Ateşman (1997) okunabilirlik ölçeğinde **30–60 puan** bandında tutar, yapay zekâya özgü mekanik kalıpları (*"yalnızca X değil, aynı zamanda Y"*, *"önemle belirtmek gerekir"*, *"bu da … göstermektedir"* vb.), APA 7 dışı `(Soyad, yıl: sayfa)` hatalarını, düz/kıvrık tırnak karışımlarını ve unutulmuş yer tutucuları satır numarasıyla yakalar.
- **Kademeli Açılım (*Progressive Disclosure*) Mimarisi:** Ana `SKILL.md` dosyası yalnızca her görevde geçerli çekirdek dürüstlük ilkelerini ve görev yönlendirme tablosunu içerir (~90 satır). Ayrıntılı referans kılavuzları ve şablonlar yalnızca ilgili görev türü tetiklendiğinde okunur; böylece modelin bağlam penceresi (*context window*) gereksiz kurallarla şişmez.

---

## 2. Dizin Yapısı ve Modül Rehberi

```text
akademik-yazim/
├── SKILL.md                                        # Çekirdek ilkeler, görev yönlendirme tablosu ve son kontrol kapısı
├── README.md                                       # Açık kaynak kurulum, mimari ve CLI kullanım dokümantasyonu
├── LICENSE                                         # MIT lisansı
├── .gitignore                                      # Python önbellek ve geçici dosya dışlama kuralları
├── references/
│   ├── kaynak-dogrulama-ve-apa7.md                 # Kaynak arama sırası, erişim düzeyi tablosu, sentez ve APA 7
│   ├── arastirma-tasarimi-ve-analiz.md             # Nicel/nitel/karma yöntem, veri analizi, etik ve mevzuat doğrulama
│   ├── ornekler.md                                 # Önce/sonra paragraf örnekleri ve dokunulmayacak metin örneği
│   ├── dogal-turkce-ve-yapi.md                     # Ateşman 30–60 kalibrasyonu, paragraf mimarisi ve düzenleme sınırları
│   └── tez-hafizasi-ve-dergi-sureci.md             # 80–150 s. tez hafıza yönetimi, IMRaD, cover letter ve hakeme yanıt
├── resources/
│   ├── tez_ve_hakem_sablonlari.md                  # Kavram sözlüğü, soru-bulgu matrisi ve hakeme yanıt şablonları
│   └── akdeniz_auae_tez_bicim_rehberi.md           # Akdeniz Üniv. AUAE doğrulanmış tez biçim ve Turnitin rehberi
└── scripts/
    ├── belge_oku.py                                # Ortak okuyucu: .md, .txt ve .docx (iki betik de kullanır)
    ├── atesman_denetle.py                          # Kelime sayımı, Ateşman (1997) 30–60 ve Türkçe üslup/biçim denetçisi
    └── kaynakca_dogrula.py                         # APA 7 metin içi–Kaynakça eşleşme ve Crossref REST API doğrulayıcısı
```

| Dosya | Tür | Devreye Girdiği Görev Türü ve İşlevi |
| :--- | :--- | :--- |
| `SKILL.md` | Ana Yönlendirici | Beceri etkinleştiğinde ilk okunan dosya; sıfır uydurma kuralını, görev ölçeklemeyi ve teslim öncesi kontrol listesini işletir. |
| `references/kaynak-dogrulama-ve-apa7.md` | Referans Kılavuz | Literatür taraması, kaynak/DOI doğrulaması, `iddia–kaynak` eşleştirme tablosu kurulumu, tematik sentez ve APA 7 denetimi. |
| `references/arastirma-tasarimi-ve-analiz.md` | Referans Kılavuz | Tez önerisi ve yöntem eleştirisi (`sorun → akademik sonucu → somut düzeltme`), nicel/nitel/karma tasarım, yeniden üretilebilir analiz ve mevzuat yürürlük kontrolü. |
| `references/dogal-turkce-ve-yapi.md` | Referans Kılavuz | Türkçe akademik metin yazımı, dil/üslup düzenlemesi, Ateşman 30–60 cümle kalibrasyonu, paragraf kurgusu ve yeniden ifade (*parafraz*) sınırları. |
| `references/ornekler.md` | Örnekler | Kuralların önce/sonra paragraflarla uygulanışı. Çalışma klasörünüze `uslup_ornekleri.md` koyarsanız ajan sizin üslubunuzu ondan alır. |
| `references/tez-hafizasi-ve-dergi-sureci.md` | Referans Kılavuz | Çok bölümlü tezlerde terim/soru/kaynak tutarlılığı ile hakemli dergi başvurularında IMRaD, sunuş mektubu ve hakem revizyonu yönetimi. |
| `resources/tez_ve_hakem_sablonlari.md` | Hazır Şablonlar | Projeye kopyalanabilir *Canlı Kavram Sözlüğü*, *Soru–Yöntem–Bulgu İzleme Matrisi*, *Ana Kaynak Havuzu*, *Cover Letter* ve *Hakeme Yanıt Tablosu*. |
| `resources/akdeniz_auae_tez_bicim_rehberi.md` | Kurumsal Rehber | Akdeniz Üniversitesi Akdeniz Uygarlıkları Araştırma Enstitüsü (AUAE) tez biçim, sayfa düzeni, atıf farkı ve Turnitin kuralları (diğer enstitüler için uyarlama örneği). |
| `scripts/belge_oku.py` | Yardımcı Modül | Word (`.docx`) ve Markdown dosyalarını iki betik için okur; doğrudan çalıştırılmaz. |
| `scripts/atesman_denetle.py` | Doğrulama Aracı | Türkçe Markdown metinlerinde çoklu kelime sayımı, genel/bölüm/paragraf Ateşman puanı ve mekanik kalıp / biçim taraması. |
| `scripts/kaynakca_dogrula.py` | Doğrulama Aracı | Metin içi atıf ↔ `Kaynakça` bire bir mutabakatı ve Crossref REST API üzerinden canlı DOI, künye ve geri çekilme kontrolü. |

---

## 3. Kurulum

Betikler **yalnızca Python 3 standart kütüphanesini** (`python3 >= 3.9`) kullanır; `pip install` ile herhangi bir haricî paket kurulmasına gerek yoktur. Kurulum klasörünün adı her araçta `akademik-yazim` olmalıdır.

### 3.1. Claude Code (Önerilen)

**Tüm projelerinizde kullanmak için:**

```bash
git clone https://github.com/mkucur/akademik-yazim-skill.git ~/.claude/skills/akademik-yazim
```

**Yalnızca bir tez veya makale projesinde kullanmak için** (proje kök dizininde):

```bash
git clone https://github.com/mkucur/akademik-yazim-skill.git .claude/skills/akademik-yazim
```

- **Kullanım:** Claude, akademik yazım istediğinizde beceriyi kendiliğinden devreye alır. Doğrudan çağırmak için `/akademik-yazim` yazın.
- **Denetim:** `/skills` komutu, becerinin yüklenip yüklenmediğini gösterir.
- **Güncelleme:** `git -C ~/.claude/skills/akademik-yazim pull`

Örnek istekler:

```text
akademik-yazim ile tez.docx dosyasının atıflarını ve okunabilirliğini denetle.
Bu bölümdeki uzun cümleleri böl, anlamı ve atıfları koru.
Hakem raporuna madde madde yanıt taslağı hazırla.
```

### 3.2. claude.ai

1. Klasör adı doğru olan bir ZIP dosyası üretin. GitHub'ın *Download ZIP* düğmesi klasörü farklı adlandırdığı için yükleme hata verebilir.

   ```bash
   git clone https://github.com/mkucur/akademik-yazim-skill.git
   cd akademik-yazim-skill
   git archive --format=zip --prefix=akademik-yazim/ -o ../akademik-yazim.zip HEAD
   ```

2. *Settings > Capabilities* altında kod çalıştırma ve dosya oluşturma özelliğini açın.
3. [claude.ai/plugins](https://claude.ai/plugins) sayfasında *Add > Upload plugin* ile ZIP dosyasını yükleyin. Menüde *Customize* görünüyorsa yol *Customize > Skills > + > Create skill > Upload a skill* biçimindedir.

Çalışma ortamının internet erişimi kapalıysa Crossref sorgusu yapılamaz. Bu durumda `kaynakca_dogrula.py` betiği `--offline` ile yalnızca atıf–kaynakça eşleşmesini denetler. Ayrıntılar için Claude'un [beceri kullanım sayfasına](https://support.claude.com/en/articles/12512180-use-skills-in-claude) bakın.

### 3.3. Diğer Yapay Zekâ Araçları

Paket, açık [Agent Skills](https://agentskills.io) biçimini izler ve Claude'a özgü bir komut içermez. Aynı klasörü aracınızın beceri dizinine koymanız yeterlidir:

| Araç | Tüm projeler için | Tek proje için |
| :--- | :--- | :--- |
| **OpenAI Codex** | `~/.agents/skills/` | `.agents/skills/` |
| **Gemini CLI** | `~/.gemini/skills/` veya `~/.agents/skills/` | `.gemini/skills/` veya `.agents/skills/` |
| **Google Antigravity** | `~/.gemini/config/skills/` veya `~/.agents/skills/` | `.agents/skills/` |
| **OpenCode** | `~/.config/opencode/skills/`, `~/.claude/skills/` veya `~/.agents/skills/` | `.opencode/skills/`, `.claude/skills/` veya `.agents/skills/` |
| **Cursor** | `~/.cursor/skills/` veya `~/.agents/skills/` | `.cursor/skills/` veya `.agents/skills/` |
| **GitHub Copilot** | `~/.copilot/skills/` veya `~/.agents/skills/` | `.github/skills/`, `.claude/skills/` veya `.agents/skills/` |

**Claude ile diğer araçları birlikte kullanıyorsanız** tek kopya indirip bağlayın (Linux/macOS):

```bash
git clone https://github.com/mkucur/akademik-yazim-skill.git ~/.agents/skills/akademik-yazim
mkdir -p ~/.claude/skills
ln -s ~/.agents/skills/akademik-yazim ~/.claude/skills/akademik-yazim
```

[Skillshare](https://github.com/runkids/skillshare) kullanıyorsanız aynı işi tek komut yapar:

```bash
skillshare install mkucur/akademik-yazim-skill -g && skillshare sync -g
```

**Beceri desteği olmayan araçlarda** `SKILL.md` dosyasını ve görevinize uyan `references/*.md` kılavuzunu sohbete ekleyin; metni kendi terminalinizde `scripts/` altındaki betiklerle denetleyin.

---

## 4. Doğrulama Betiklerinin Kullanımı

İki betik de `.md`, `.txt` ve `.docx` dosyalarını doğrudan okur; Word dosyası değiştirilmez. Dipnotlar denetlenmez, varsa sayısı bildirilir. Claude ve diğer ajanlar betikleri kendileri çalıştırır; aşağıdaki komutlar elle kullanım içindir. Enstitünüz `(Soyad, yıl: sayfa)` biçimini istiyorsa iki betiğe de `--atif-bicimi auae` ekleyin.

Komutlarda geçen `$SKILL`, kurulum klasörünüzdür; farklı bir yere kurduysanız yolu değiştirin:

```bash
SKILL=~/.claude/skills/akademik-yazim
```

### 4.1. Okunabilirlik, Kelime Sayımı ve Üslup Denetçisi (`scripts/atesman_denetle.py`)

Ateşman (1997) formülünü ($\text{Puan} = 198{,}825 - 40{,}175 \times \frac{\text{hece}}{\text{kelime}} - 2{,}610 \times \frac{\text{kelime}}{\text{cümle}}$) yalnızca yazarın kendi Türkçe düz yazı paragrafları üzerinde hesaplar. İngilizce `Abstract`, `Kaynakça`/`References`, başlık satırları (`#`), meta bilgi satırları (`Yazar:`, `Kurum:`, `Anahtar Kelimeler:`), Markdown tabloları (`|...|`) ve incelenen birincil kaynak/mevzuat metinlerini gösteren blok alıntılar (`> ...`) okunabilirlik puanını çarpıtmaması için otomatik olarak hariç tutulur.

**Temel kullanım örnekleri:**

```bash
# Okunaklı Türkçe analiz raporu (kelime sayımı + genel/bölüm/paragraf Ateşman + üslup taraması)
python3 "$SKILL/scripts/atesman_denetle.py" makale.md

# Belirli bir kelime aralığı (5000–6000) ve sıkı denetim (--strict) kapısı
python3 "$SKILL/scripts/atesman_denetle.py" makale.md \
  --min-words 5000 --max-words 6000 --strict

# Otomasyon veya ajan iş akışları için saf JSON çıktısı ve dosyaya kayıt
python3 "$SKILL/scripts/atesman_denetle.py" makale.md \
  --json --json-out denetim_okunabilirlik.json

# Standart girdiden (stdin) tek bir paragrafı hızlıca ölçme
cat taslak_paragraf.md | python3 "$SKILL/scripts/atesman_denetle.py" -
```

**Raporlanan ölçütler ve çıkış kodları:**
- **Üç ayrı kelime sayımı:** `toplam_kelime_wc_w` (`wc -w` eşdeğeri), `toplam_kelime_temiz` (Markdown işaretlerinden arındırılmış toplam) ve `govde_nesir_kelime` (`Kaynakça`, tablolar ve blok alıntılar hariç gövde metin). (`--min-words` / `--max-words` verildiğinde hem `wc -w` hem `govde_nesir_kelime` bu aralığa göre denetlenir.)
- **Ateşman (1997) 30–60 analizi:** Genel puan, her `##` ana bölümünün puanı, 30'un altına düşen veya 60'ın üstüne çıkan paragrafların satır numaraları, uç cümle (`>16` veya `<6` kelime) dağılımı ve 25 kelimeyi aşan cümleler. Parantez içi atıflar, kapak satırları ve tablo etiketleri puana girmez. `--strict`, 60'ın üstündeki tek paragrafı veya 100 kelimeden kısa metni ihlal saymaz. *(Pratik ipucu: Türkçe akademik metinlerde ~2,80–3,00 hece/kelime yoğunluğunda ortalama 10–14 kelimelik cümleler kurmak metni doğal biçimde 48–60 puan bandına yerleştirir.)*
- **Üslup uyarıları:** Mekanik kalıplar ve belirsiz atıflar (*"uzmanlara göre"*) listelenir ama `--strict` bunlarda durmaz; ifade yerindeyse bırakabilirsiniz.
- **Biçim denetimi:** APA 7 dışı `(Soyad, yıl: sayfa)` gösterimi, `TODO`/`[eklenecek]` yer tutucuları, düz/kıvrık tırnak karışımı ve resmî metne sızmış emojiler.
- **Çıkış kodları:** `0` = sorun yok; `1` = dosya okunamadı, boş veya desteklenmeyen biçimde; `2` = `--strict` modunda okunabilirlik, kelime sınırı veya biçim ihlali tespit edildi.

### 4.2. APA 7 Atıf–Kaynakça Eşleşme ve Crossref Doğrulayıcısı (`scripts/kaynakca_dogrula.py`)

Metin gövdesindeki anlatısal (`Piller (2016)`, `International Organization for Standardization [ISO] (2023)`) ve parantez içi (`(Moynihan vd., 2015; Wall vd., 2017)`) tüm atıfları ayrıştırarak `Kaynakça` / `References` bölümüyle karşılaştırır; ardından çevrimiçi modda Crossref REST API üzerinden bibliyografik doğrulama yapar.

**Temel kullanım örnekleri:**

```bash
# Tam doğrulama: yerel bire bir APA 7 eşleşmesi + canlı Crossref REST API sorgusu
python3 "$SKILL/scripts/kaynakca_dogrula.py" makale.md --strict

# Crossref "polite pool" için kurumsal/kişisel e-posta ve istek hızı tanımlama
python3 "$SKILL/scripts/kaynakca_dogrula.py" makale.md \
  --mailto <eposta> --timeout 12 --delay 0.2 --strict

# İnternet bağlantısı olmayan ortamlarda yalnızca yerel APA 7 eşleşme ve biçim denetimi
python3 "$SKILL/scripts/kaynakca_dogrula.py" makale.md --offline --strict

# JSON çıktısı üretme
python3 "$SKILL/scripts/kaynakca_dogrula.py" makale.md --offline --json
```

**Yakalanan hata türleri ve çıkış kodları:**
- **Bire bir eşleşme hataları:** Metinde atıf yapılıp `Kaynakça`da unutulan eserler, `Kaynakça`da yer alıp metinde hiç kullanılmayan eserler, yinelenen DOI/künyeler ve APA 7 dışı `(Soyad, yıl: sayfa)` kullanımları.
- **Crossref REST API bulguları:** Çözümlenmeyen (HTTP 404 / uydurma) DOI'ler, künye ile Crossref kaydı arasındaki yazar/yıl/başlık uyuşmazlıkları (Türkçe-İngilizce çift dilli dergi kayıtlarını ayırt ederek), DOI yazılmamış eserler için aday DOI önerileri ve **geri çekilmiş yayın (`updated-by` / `is-retracted-by`)** uyarıları.
- **Çıkış kodları:** `0` = tüm kritik denetimler başarılı; `1` = dosya okunamadı, boş veya desteklenmeyen biçimde; `2` = `--strict` modunda eşleşme hatası, çözümlenmeyen DOI, künye uyuşmazlığı veya geri çekilmiş yayın tespit edildi.

---

## 5. Kendi Üniversite/Enstitü veya Dergi Kılavuzunuza Uyarlama

Paketteki `resources/akdeniz_auae_tez_bicim_rehberi.md` dosyası, bir lisansüstü enstitü tez yazım yönergesinin **eksik kural uydurmadan** nasıl yapılandırılacağını gösteren somut bir örnektir. Kendi üniversiteniz, enstitünüz veya hedef hakemli derginiz için paketi şu üç adımda özelleştirebilirsiniz:

1. **Yeni bir kurum rehberi oluşturun:** `resources/<kurum_veya_dergi>_bicim_rehberi.md` adıyla yeni bir Markdown dosyası açın.
2. **Doğrulanmış kurallar ile teyit bekleyen ayrıntıları ayırın:**
   - Sayfa kenar boşlukları, yazı tipi/punto, satır aralığı, sayfa numaralandırma düzeni (Romen/Arap rakamları) ve Turnitin benzerlik üst sınırları gibi resmî kılavuzdan doğrudan doğruladığınız maddeleri tablo hâlinde yazın.
   - Enstitünüz uluslararası APA 7 `(Soyad, yıl, s. X)` yerine yerel `(Soyad, yıl: sayfa)` biçimini zorunlu tutuyorsa bu farkı açıkça belirtin (`SKILL.md` Bölüm 1 uyarınca açık kurum kılavuzu varsayılan APA 7'nin önüne geçer; ancak yerel biçim APA 7 diye adlandırılmaz).
   - Elinizdeki özet belgeden kesinleştirilemeyen ayrıntıları tahmin ederek doldurmayın; dosyanın sonunda *"Güncel Enstitü PDF / `.docx` Şablonundan Teyit Edilecek Noktalar"* başlığı altında listeleyin.
3. **`SKILL.md` yönlendirme tablosuna bağlayın:** `SKILL.md` içindeki *Görev ve Kılavuz Seçimi* tablosundaki enstitü satırını kendi `./resources/<kurum_veya_dergi>_bicim_rehberi.md` dosyanıza yönlendirin.

---

## 6. Akademik Dürüstlük ve Yapay Zekâ Beyanı İlkesi

`akademik-yazim`, araştırmacının birincil kaynak okuma yükümlülüğünün, bilimsel muhakemesinin ve yazarlık sorumluluğunun yerine geçmez; araştırma ve yazım sürecinde yöntemsel tutarlılığı, kaynak doğruluğunu ve dilsel açıklığı destekleyen bir kalite güvence çerçevesi sunar.

- **Sıfır veri ve işlem uydurma:** Bu beceri; yapılmamış saha çalışmasını, çalıştırılmamış istatistiksel analizi, okunmamış birincil eseri veya doğrulanmamış etik kurul onayını gerçekmiş gibi sunan metin üretimini kesin biçimde reddeder.
- **Şeffaf yapay zekâ kullanım beyanı:** Metnin doğal ve okunabilir bir akademik Türkçeyle kaleme alınması, üniversitenizin, enstitünüzün (ör. YÖK ve ilgili lisansüstü enstitü ilkeleri) veya hedeflediğiniz hakemli derginin zorunlu tuttuğu **yapay zekâ kullanım beyanını kaldırmak veya gizlemek için gerekçe olamaz**. Araştırmacılar, literatür keşfi, dil/okunabilirlik düzenlemesi veya biçimsel doğrulama aşamalarında aldıkları yapay zekâ desteğinin kapsamını ilgili kurum ve yayıncı politikalarına uygun biçimde şeffafça beyan etmelidir.

---

## 7. Lisans

Bu proje [MIT lisansı](LICENSE) ile yayımlanır. Telif ve lisans bildirimini koruyarak ticari kullanım dâhil serbestçe kullanabilir, değiştirebilir ve paylaşabilirsiniz.
