# Uzun Soluklu Tez Hafıza Yönetimi ve Hakemli Dergi Yayın Süreci Kılavuzu

Bu referans dosyası; 80–150 sayfalık lisansüstü tezlerde bölümler arası kavramsal, yöntemsel ve bibliyografik tutarlılığı koruma düzenekleri ile hakemli dergi makalesi (IMRaD, sunuş mektubu ve hakem yanıtı) süreçlerinde uygulanacak akademik dürüstlük kurallarını tanımlar. Kullanıma hazır tablolar için [tez_ve_hakem_sablonlari.md](../resources/tez_ve_hakem_sablonlari.md) dosyasına başvur.

---

## 1. Uzun Soluklu Tezlerde Bölümler Arası Hafıza Yönetimi

Çok bölümlü tez yazımında aylar süren üretim boyunca terim kayması, yanıtlanmamış alt soru kalması, sayısal çelişki ve kaynakça kopukluğu en yaygın geçerlilik tehditleridir. Tez boyunca şu üç canlı kayıt belgesini tek doğruluk kaynağı (*single source of truth*) olarak işlet:

### 1.1. Canlı Kavram Sözlüğü (Terminolojik Sabitleme)
- **Tek kavram – tek terim kuralı:** Kuramsal çerçevede tanımlanan her çekirdek kavram için kabul edilen Türkçe terimi, yabancı dildeki özgün karşılığını, işlemsel/kuramsal tanımını ve kurucu kaynağını kaydet.
- **Kaçınılacak eş anlamlılar:** Sırf üslup çeşitliliği sağlamak amacıyla anlam kayması üreten yakın terimleri *"kullanılmayacak alternatifler"* sütununa işle (ör. aynı çalışmada *dil adaleti* yerine rastgele *dilsel eşitlik* veya *iletişim hakkı* yazmama).
- **Bölüm geçiş denetimi:** Yeni bir bölüme başlarken ve bölüm tamamlandığında kavram sözlüğünü kontrol ederek giriş, kuram, yöntem, bulgular ve sonuç bölümlerinin aynı kavramsal dili konuştuğunu doğrula.

### 1.2. Araştırma Sorusu – Yöntem – Bulgu İzleme Matrisi
- **Uçtan uca izlenebilirlik:** Ana araştırma sorusunu ve her bir alt soruyu/hipotezi; dayandığı kuramsal kavramla, veri birimi/örneklemle, ölçüm veya kodlama kuralıyla, analiz tekniğiyle ve bulgular bölümündeki ilgili tablo/alt başlıkla eşleştir.
- **Yetim soru ve dayanağı olmayan sonuç yasağı:** Bulgular bölümünde karşılığı bulunmayan hiçbir araştırma sorusu bırakma; sonuç ve tartışma bölümünde de matristeki veri ve analiz adımlarından çıkmayan hiçbir ampirik çıkarım kurma.
- **Zaman kipi tutarlılığı:** Tez önerisi veya ön bilgilendirme aşamasında henüz yürütülmemiş adımlar için gelecek/tasarım kipini koru; veri toplama ve analiz tamamlandığında yalnızca fiilen gerçekleştirilen işlemleri geçmiş/bildirim kipine geçir.

### 1.3. Tekil Doğrulanmış Ana Kaynak Havuzu
- **Merkezî künye ve erişim kaydı:** Tezde aday veya kullanılan her kaynağı tek bir ana listede tut; doğrulanmış APA 7 (veya kurum kılavuzu) künyesini, DOI/URL bilgisini, gerçek erişim düzeyini (*tam metin / yalnız özgün özet / yalnız bibliyografik kayıt*), desteklediği iddiaları, doğrulanmış sayfa/konum notlarını ve Crossref/geri çekilme kontrol tarihini kaydet.
- **Bölüm birleştirme kapısı:** Bölümler tek dosyada birleştirildiğinde Öz/Abstract, ana metin, tablolar ve Sonuç arasındaki tüm örneklem sayıları, tarihler ve istatistiklerin bire bir örtüştüğünü kontrol et; ardından `atesman_denetle.py` ve `kaynakca_dogrula.py` betiklerini birleşik dosya üzerinde çalıştır.

---

## 2. Hakemli Dergi Yayın Döngüsü

### 2.1. Yapılandırılmış Öz (Structured Abstract)
- Dergi kelime sınırına (genellikle 150–250 kelime) ve varsa zorunlu alt başlıklarına (*Amaç, Yöntem, Bulgular, Sonuç/Özgünlük*) tam uy.
- Özde genel önem söylemleriyle yer harcama: araştırma problemini, kuramsal/yöntemsel yaklaşımı, örneklem/veri yapısını, somut sayısal veya nitel bulguyu (ön deneme/tasarım makalesiyse bunun kapsam sınırını açıkça belirterek) ve literatüre/uygulamaya katkıyı özlü biçimde sun.
- Ana metinde yer almayan hiçbir sayıyı, kısaltmayı veya iddiayı Öz/Abstract içine koyma; Türkçe *Öz* ile İngilizce *Abstract* arasında tam bilgi eşdeğerliği sağla.

### 2.2. IMRaD Akışı ve Bölüm Sınırları
- **Giriş (*Introduction*):** Bağlamı, somut bilgi/uygulama problemini, tarama kapsamıyla temellendirilmiş araştırma boşluğunu ve çalışmanın amacını/sorularını kur.
- **Yöntem (*Methods*):** Başka bir araştırmacının çalışmayı yeniden üretebileceği açıklıkta araştırma tasarımını, veri/örneklem seçimini, ölçüm/kodlama araçlarını, yazılım/sürüm bilgilerini, etik çerçeveyi ve analiz adımlarını yaz; bulgu yorumunu yönteme karıştırma.
- **Bulgular (*Results*):** Yalnızca yöntemde tanımlanan analizlerden elde edilen doğrulanmış sonuçları tablo/şekil ve metin uyumuyla sun. Tablodaki her sayıyı düz yazıda tekrar sıralamak yerine temel örüntüleri, etki büyüklüklerini ve belirsizlik aralıklarını vurgula.
- **Tartışma ve Sonuç (*Discussion & Conclusion*):** Bulguların araştırma sorularını nasıl yanıtladığını mevcut literatürdeki benzer ve karşıt bulgularla ilişkilendirerek tartış; yöntemsel sınırlılıkları açıkça belirt ve bulgu gücünü aşmayan somut araştırma/uygulama önerileriyle kapat. Tartışmada yeni ham bulgu icat etme.

### 2.3. Dürüst ve Abartısız Editöre Sunuş Mektubu (Cover Letter)
- Sunuş mektubunda makalenin başlığını, türünü, temel araştırma sorusunu, yöntemini ve derginin yayın kapsamıyla (*aims & scope*) somut uyumunu 3–4 kısa paragrafta açıkla.
- *"Çığır açıcı"*, *"literatürdeki ilk ve tek kusursuz çalışma"* gibi kanıtsız öz-övgü ifadeleri kullanma; katkıyı tarama kapsamı ve somut yöntem/veri farkı üzerinden mütevazı ve kesin bir dille ifade et.
- Eş zamanlı başka bir dergiye gönderilmediği, tüm yazarların onayı, çıkar çatışması durumu, etik kurul izni/muafiyeti ve varsa yapay zekâ destek kapsamı beyanlarını yalnızca kullanıcının doğruladığı gerçek bilgilerle ekle; kullanıcı adına imzalı/hukuki beyan uydurma.

### 2.4. Hakem Eleştirilerine Madde Madde Yanıt (Response to Reviewers)
- **Tam kapsama ve saygılı üslup:** Editörün ve her hakemin tüm eleştirilerini atlamadan numaralandır (`E1`, `H1.1`, `H1.2`, `H2.1`...). Savunmacı veya polemikçi dil kullanmadan kanıt temelli, saygılı ve doğrudan yanıt ver.
- **İzlenebilir değişiklik kaydı:** Her yanıtın altında makalede yapılan somut değişikliği, revize edilen bölüm/sayfa/satır konumuyla ve değişen metnin yeni hâliyle birlikte göster; yalnızca *"düzeltilmiştir"* yazıp geçme.
- **Veriyi aşan hakem taleplerinde akademik dürüstlük kuralı:** Bir hakem mevcut veri setinde bulunmayan bir değişkenin analizini, ek saha verisi toplanmasını veya araştırma tasarımının desteklemediği nedensel bir iddiayı talep ettiğinde **asla yapılmamış analizi yapılmış gibi sunma, sonradan hipotez uydurma veya kanıtı zorlama**. Bunun yerine:
  1. Mevcut veri/tasarım sınırları içinde yapılabilen ek kontrol veya duyarlılık analizi varsa onu açıkça çalıştırıp sun;
  2. Mevcut veriyle karşılanması olanaksız kısmı yöntemsel gerekçesiyle dürüstçe açıkla ve bu noktayı makalenin *Sınırlılıklar ve Gelecek Araştırmalar* bölümüne açık bir çerçeve olarak ekle.
