#!/usr/bin/env python3
"""Denetim betikleri için ortak belge okuyucu: Markdown/düz metin (.md, .txt) ve Word (.docx).

Yalnızca Python 3 standart kütüphanesini kullanır. Word belgesini, betiklerin beklediği
basit Markdown yapısına çevirir; kaynak dosyayı değiştirmez:
- başlık stilleri -> '#', listeler -> '- ', alıntı stilleri -> '> ', tablolar -> '| ... |', italik -> *...*
- içindekiler tablosu, silinmiş (değişiklik izleme) metin ve metin kutuları alınmaz
- dipnotlar alınmaz; belgede dipnot varsa bu durum not olarak bildirilir
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
MC = "{http://schemas.openxmlformats.org/markup-compatibility/2006}"
ATLANAN_ETIKETLER = {f"{MC}Fallback", f"{W}txbxContent", f"{W}del", f"{W}moveFrom", f"{W}pPr"}
ALINTI_STILLERI = ("block text", "quote", "intense quote", "alıntı", "blok alıntı", "öbek metni")
STILSIZ_BASLIKLAR = {"kaynakça", "kaynaklar", "references", "bibliography", "öz", "özet", "abstract"}


class BelgeOkumaHatasi(Exception):
    """Belge okunamadığında kullanıcıya gösterilecek açıklamayı taşır."""


def _acik(el: ET.Element | None) -> bool:
    return el is not None and el.get(f"{W}val") not in ("0", "false", "none")


def _stilleri_oku(arsiv: zipfile.ZipFile) -> dict[str, dict]:
    if "word/styles.xml" not in arsiv.namelist():
        return {}
    stiller: dict[str, dict] = {}
    for s in ET.fromstring(arsiv.read("word/styles.xml")).iter(f"{W}style"):
        ad = s.find(f"{W}name")
        ust = s.find(f"{W}basedOn")
        duzey = s.find(f"{W}pPr/{W}outlineLvl")
        stiller[s.get(f"{W}styleId", "")] = {
            "ad": (ad.get(f"{W}val", "") if ad is not None else "").lower(),
            "ust": ust.get(f"{W}val") if ust is not None else None,
            "duzey": int(duzey.get(f"{W}val", "9")) if duzey is not None else None,
            "italik": _acik(s.find(f"{W}rPr/{W}i")),
            "liste": s.find(f"{W}pPr/{W}numPr") is not None,
        }
    return stiller


def _baslik_duzeyi(stil_id: str | None, stiller: dict[str, dict]) -> int | None:
    """Başlık düzeyini stil adından veya (üst stiller dâhil) anahat düzeyinden bulur."""
    gorulen: set[str] = set()
    while stil_id and stil_id in stiller and stil_id not in gorulen:
        gorulen.add(stil_id)
        stil = stiller[stil_id]
        if stil["ad"] == "title":
            return 0
        m = re.match(r"^(?:heading|başlık)\s*(\d)", stil["ad"])
        if m:
            return int(m.group(1))
        if stil["duzey"] is not None and stil["duzey"] < 9:
            return stil["duzey"] + 1
        stil_id = stil["ust"]
    return None


def _calismalar(el: ET.Element):
    for alt in el:
        if alt.tag in ATLANAN_ETIKETLER:
            continue
        if alt.tag == f"{W}r":
            yield alt
        yield from _calismalar(alt)


def _paragraf_metni(p: ET.Element, stiller: dict[str, dict], italik_isle: bool = True) -> str:
    parcalar: list[list] = []
    for r in _calismalar(p):
        metin = ""
        for x in r:
            if x.tag == f"{W}t":
                metin += x.text or ""
            elif x.tag in (f"{W}tab", f"{W}br", f"{W}cr"):
                metin += " "
            elif x.tag == f"{W}noBreakHyphen":
                metin += "-"
        if not metin:
            continue
        dogrudan = r.find(f"{W}rPr/{W}i")
        rstil = r.find(f"{W}rPr/{W}rStyle")
        if dogrudan is not None:
            italik = _acik(dogrudan)
        else:
            italik = rstil is not None and stiller.get(rstil.get(f"{W}val", ""), {}).get("italik", False)
        if parcalar and (parcalar[-1][1] == italik or not metin.strip()):
            parcalar[-1][0] += metin
        else:
            parcalar.append([metin, italik])

    cikti = ""
    for metin, italik in parcalar:
        if italik and italik_isle and metin.strip():
            bas = " " if metin[0].isspace() else ""
            son = " " if metin[-1].isspace() else ""
            metin = f"{bas}*{metin.strip()}*{son}"
        cikti += metin
    return re.sub(r"\s+", " ", cikti).strip()


def _bloklar(govde: ET.Element):
    """Gövdedeki paragraf ve tabloları, içerik denetimlerinin (sdt) içine de bakarak sırayla verir."""
    for el in govde:
        if el.tag in (f"{W}p", f"{W}tbl"):
            yield el
        elif el.tag == f"{W}sdt":
            icerik = el.find(f"{W}sdtContent")
            if icerik is not None:
                yield from _bloklar(icerik)
        elif el.tag == f"{W}ins":
            yield from _bloklar(el)


def docx_markdown(yol: Path) -> tuple[str, list[str]]:
    try:
        with zipfile.ZipFile(yol) as arsiv:
            govde = ET.fromstring(arsiv.read("word/document.xml")).find(f"{W}body")
            stiller = _stilleri_oku(arsiv)
            dipnot = 0
            if "word/footnotes.xml" in arsiv.namelist():
                for d in ET.fromstring(arsiv.read("word/footnotes.xml")).iter(f"{W}footnote"):
                    if d.get(f"{W}type") is None and any((t.text or "").strip() for t in d.iter(f"{W}t")):
                        dipnot += 1
    except (zipfile.BadZipFile, KeyError, ET.ParseError) as e:
        raise BelgeOkumaHatasi(f"Word belgesi açılamadı, dosya bozuk olabilir: {yol} ({type(e).__name__})") from e
    if govde is None:
        raise BelgeOkumaHatasi(f"Word belgesinde metin gövdesi bulunamadı: {yol}")

    bloklar: list[str] = []
    for el in _bloklar(govde):
        if el.tag == f"{W}tbl":
            satirlar = []
            for tr in el.iter(f"{W}tr"):
                hucreler = [
                    " ".join(filter(None, (_paragraf_metni(p, stiller) for p in tc.iter(f"{W}p"))))
                    for tc in tr.findall(f"{W}tc")
                ]
                satirlar.append("| " + " | ".join(hucreler) + " |")
            bloklar.append("\n".join(satirlar))
            continue

        stil_el = el.find(f"{W}pPr/{W}pStyle")
        stil_id = stil_el.get(f"{W}val") if stil_el is not None else None
        stil_adi = stiller.get(stil_id or "", {}).get("ad", "")
        if stil_adi.startswith(("toc", "table of figures")):
            continue
        metin = _paragraf_metni(el, stiller)
        if not metin:
            continue
        duzey = _baslik_duzeyi(stil_id, stiller)
        yalin = metin.replace("*", "").strip()
        if duzey is None and yalin.replace("I", "ı").replace("İ", "i").lower().rstrip(":") in STILSIZ_BASLIKLAR:
            duzey = 1
        if duzey is not None:
            bloklar.append("#" * min(duzey + 1, 6) + " " + yalin)
            continue
        num = el.find(f"{W}pPr/{W}numPr/{W}numId")
        liste = num.get(f"{W}val") != "0" if num is not None else stiller.get(stil_id or "", {}).get("liste", False)
        if stil_adi.startswith(ALINTI_STILLERI):
            bloklar.append("> " + metin)
        elif liste:
            bloklar.append("- " + metin)
        else:
            bloklar.append(metin)

    notlar = [
        "Word belgesi okundu; rapordaki satır numaraları Word'deki satırlar değil, dönüştürülmüş metnin satırlarıdır."
    ]
    if dipnot:
        notlar.append(f"Belgede {dipnot} dipnot var; dipnot metinleri denetime dâhil edilmedi, elle kontrol et.")
    return "\n\n".join(bloklar), notlar


def belge_oku(yol: Path) -> tuple[str, list[str]]:
    """Belgeyi (metin, notlar) olarak döndürür; okunamıyorsa veya boşsa BelgeOkumaHatasi verir."""
    if not yol.is_file():
        raise BelgeOkumaHatasi(f"Dosya bulunamadı -> {yol}")
    uzanti = yol.suffix.lower()
    if uzanti in (".doc", ".odt", ".rtf", ".pdf"):
        raise BelgeOkumaHatasi(f"{uzanti} biçimi desteklenmiyor; belgeyi .docx veya .md olarak kaydedip yeniden dene: {yol}")
    if uzanti == ".docx":
        metin, notlar = docx_markdown(yol)
    else:
        try:
            metin, notlar = yol.read_text(encoding="utf-8-sig"), []
        except UnicodeDecodeError as e:
            raise BelgeOkumaHatasi(f"Dosya UTF-8 metin değil; .md, .txt veya .docx ver: {yol}") from e
    if not metin.strip():
        raise BelgeOkumaHatasi(f"Belge boş, denetlenecek metin yok: {yol}")
    return metin, notlar
