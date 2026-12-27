# Akdeniz Üniversitesi Akdeniz Uygarlıkları Araştırma Enstitüsü (AUAE) Tez Biçim, Atıf ve Etik Rehberi

Bu referans belgesi, `akdeniz.edu.tr` (`auae.akdeniz.edu.tr`) resmî kayıtlarında yer alan *Tez, Seminer, Dönem Projesi Yazım ve Basım Yönergesi* ile Turnitin/Orijinallik duyurularından **doğrudan doğrulanan** kuralları özetler. Enstitünün yürürlükteki tam PDF yönergesinden ve `.docx` şablonundan ayrıca teyit edilmesi gereken ayrıntılar uydurulmamış, Bölüm 6'da açık kontrol listesi olarak ayrılmıştır.

---

## 1. Sayfa Düzeni, Kağıt ve Kenar Boşlukları (`akdeniz.edu.tr` Doğrulandı)

| Biçim Öğesi | Doğrulanmış Resmî Kural |
| :--- | :--- |
| **Kağıt türü ve boyutu** | En az **90 gramajlı** beyaz **A4** kağıt; ciltleme sonrası nihai boyut **20,5 × 29 cm**. |
| **Sol kenar boşluğu** | **3,0 cm** (cilt payı dâhil). |
| **Sağ kenar boşluğu** | **2,0 cm**. |
| **Üst kenar boşluğu** | **2,5 cm**. |
| **Alt kenar boşluğu** | **2,0 cm**. |
| **Azami yazı bloğu** | Başlıklar ve dipnotlar dâhil en fazla **15,5 × 25 cm**. |
| **Boş koruma yaprakları** | İç kapaktan önce ve tezin son sayfasından sonra **birer boş kağıt yaprağı** bırakılır. |

---

## 2. Yazı Tipi, Punto, Satır ve Paragraf Düzeni (`akdeniz.edu.tr` Doğrulandı)

| Metin Bileşeni | Doğrulanmış Resmî Kural |
| :--- | :--- |
| **Yazı tipi** | **Times New Roman**. |
| **Ana metin boyutu ve aralığı** | **12 punto**, **1,5 satır** aralığı. |
| **Paragraf başı girintisi** | **1 tab / 1,25 cm** (yönerge kaydında 12 boşluk / 1 tab). |
| **Paragraflar arası boşluk** | Paragraflar arasında ek boşluk bırakılmaz (**0 nk**). |
| **Dipnotlar** | **10 punto**, **1 satır (tek)** aralıklı; sayfa sonunda yer alır. |
| **Blok doğrudan alıntılar** | **4 satırı aşan** doğrudan alıntılarda **10 punto** kullanılır. |
| **Tablo, şekil, harita ve planlar** | Tablo/şekil/harita/plan içi ve alt yazılarında okunabilir **10 punto** kullanılır. |

---

## 3. Ön Sayfalar ve Sayfa Numaralandırma Düzeni (`akdeniz.edu.tr` Doğrulandı)

- **Numara konumu ve biçimi:** Tüm sayfa numaraları parantez, çizgi veya nokta eklenmeden yazı bloğunun **sağ alt köşesine** yerleştirilir.
- **Numara verilmeyen sayfalar:** **Dış Kapak**, **İç Kapak** (içerik/düzen olarak dış kapakla aynı, normal tez kağıdına basılı), **Kabul ve Onay Sayfası** (jüri ve Enstitü Müdürü imzalı) ile **Akademik Beyan / Etik Beyan Sayfası** üzerinde sayfa numarası gösterilmez.
- **Ön sayfalar (Giriş bölümüne kadar):** Küçük Romen rakamlarıyla (**`i, ii, iii, iv...`**) sağ alt köşede numaralandırılır. Bu grupta (varsa) İthaf ve Önsöz/Teşekkür, Türkçe **Öz/Özet**, İngilizce **Abstract**, ortalı büyük harfli **İÇİNDEKİLER** ve gerekiyorsa Tablolar/Çizelgeler, Şekiller ile Simgeler ve Kısaltmalar dizinleri yer alır.
- **Ana metin (Giriş ve sonrası):** Arap rakamlarıyla sağ alt köşede numaralandırılır. **Giriş bölümünün ilk sayfası `1` sayılır ancak üzerinde sayfa numarası görünmez**; izleyen sayfadan itibaren **`2, 3, 4...`** biçiminde devam eder.

---

## 4. Atıf Sistemi, Kaynakça ve Dipnotlar — Kurum Kılavuzu ile APA 7 Farkı

- **Metin içi yazar–tarih sistemi:** Metin içinde tam künye verilmez; atıf yapılan tüm eserlerin tez sonundaki alfabetik `Kaynakça` bölümünde eksiksiz yer alması zorunludur.
- **Kritik biçim ayrımı (`(Soyad, yıl: sayfa)` vs. Uluslararası APA 7):**
  - `akdeniz.edu.tr` üzerindeki yönerge özetinde APA sistemine atıf yapılmakla birlikte metin içi gösterim **`(Yazar soyadı, yıl: sayfa numarası)`** biçiminde örneklendirilmektedir.
  - Uluslararası **APA 7** standardında ise doğru biçim `(Soyad, yıl)` veya konum gerektiğinde `(Soyad, yıl, s. X)` şeklindedir; iki noktalı `(Soyad, yıl: X)` gösterimi yerel bir enstitü uyarlamasıdır ve **APA 7 olarak adlandırılmamalıdır**.
  - **Uygulama kuralı:** Hakemli dergi makalelerinde ve genel akademik metinlerde gerçek **APA 7** (`(Soyad, yıl, s. X)`) uygula ve `atesman_denetle.py` / `kaynakca_dogrula.py` denetiminden geçir. Doğrudan AUAE'ye teslim edilecek nihai tez metninde ise güncel PDF yönergesini ve danışman tercihini teyit ederek enstitünün zorunlu tuttuğu biçimi tutarlı uygula ve iki betiği `--atif-bicimi auae` ile çalıştır; aradaki farkı kullanıcıya açıkça belirt.
- **Dipnot kuralları:** Dipnotlar birincil kaynak gösterme yeri değil; metin akışını bozacak kavramsal açıklamalar, uzun URL'ler, gazete/arşiv notları veya söyleşi bilgileri içindir. Dipnot içi atıflar metin içi atıfla aynı stildedir. Numaralandırma `1`'den başlayıp Sonuç bölümüne dek kesintisiz sürer; nokta veya virgülden önceki ifadeye bağlı dipnot imi **noktalama işaretinden sonra** konur.

---

## 5. Bilimsel Etik, Etik Kurul ve Turnitin Orijinallik Kuralları (`akdeniz.edu.tr` Doğrulandı)

1. **Zorunlu yazılım ve yetki:** Benzerlik raporu yalnızca TÜBİTAK EKUAL kapsamındaki **Turnitin** üzerinden, `@akdeniz.edu.tr` uzantılı danışman/öğretim üyesi hesabıyla alınır (öğrenci adına bireysel hesap açılmaz, başka yazılım kabul edilmez).
2. **"Depo Yok" (*No Repository*) zorunluluğu:** Taslak kontrollerinde Turnitin ayarlarında **"depo yok"** seçeneği mutlaka işaretlenmelidir; aksi durumda tez havuza kaydolur ve sonraki taramada kendi kendisiyle eşleşerek yapay benzerlik üretir.
3. **Azami benzerlik eşikleri:**
   - **Alıntılar hariç:** Tezler için en fazla **%15** (dönem projeleri için en fazla **%20**).
   - **Alıntılar dâhil:** Tezler için en fazla **%30** (aşılması hâlinde danışman ve öğrenci imzalı gerekçeli açıklama rapora eklenir).
4. **Teslim belgeleri ve hukuki çerçeve:** İmzalı *Tez Çalışması Orijinallik Raporu* (alıntılar dâhil ve hariç çıktılarla), *Tez Kontrol ve Onay Formu* ve *Akademik/Etik Beyan Sayfası* zorunludur. Oranın eşik altında kalması intihal bulunmadığını tek başına kanıtlamaz; *5846 sayılı Fikir ve Sanat Eserleri Kanunu* ile *Akdeniz Üniversitesi Bilimsel Araştırma ve Yayın Etiği Kılavuzu* hükümleri bağlayıcıdır.
5. **Etik Kurul izni:** İnsan katılımcıdan veri toplanan (anket, görüşme, gözlem, ses/görüntü kaydı) araştırmalarda veri toplamadan önce Etik Kurul onayı alınmalıdır. Yalnızca kamuya açık metinlere dayanan çalışmalarda enstitüye danışılarak gerekiyorsa *"etik kurul izni gerektirmez"* yazısı temin edilmelidir.

---

## 6. Tez Teslimi Öncesinde Güncel Enstitü PDF/Şablonundan Teyit Edilecek Noktalar

Aşağıdaki ayrıntılar web özetlerinden kesinleştirilemediği için tahmin yürütülmemiştir; nihai tez dizgisinden önce `auae.akdeniz.edu.tr` üzerindeki güncel PDF yönergesi ve resmî `.docx` şablonundan kontrol edilmelidir:

1. Yürürlükteki yönergenin son Senato revizyon tarihi ve madde numaraları,
2. Güncel şablonda `(Soyad, yıl: sayfa)` yerel kuralının mı yoksa standart APA 7 `(Soyad, yıl, s. X)` biçiminin mi yürürlükte olduğu,
3. Bölüm ve alt başlıkların numaralandırma stili (`1.1.1.` vb.), büyük/küçük harf ve üst/alt nk boşluk değerleri,
4. Türkçe *Öz* ve İngilizce *Abstract* için kesin kelime/sayfa üst sınırı ile anahtar kelime adedi,
5. Ön sayfa dizinlerinin kesin ardışık sırası ve tez sonunda *Özgeçmiş* sayfasının zorunlu olup olmadığı,
6. Dış/iç kapak logo, punto ve cilt sırtı düzeni ile savunma sonrası basılı/dijital (YÖK Tez) teslim kopya sayıları,
7. Turnitin taramasında kaynakça dışlama ve asgari kelime eşleşme filtresi (ör. 5 kelime eşiği) ayarı.
