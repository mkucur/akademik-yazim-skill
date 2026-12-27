#!/usr/bin/env python3
"""Türkçe akademik Markdown ve Word (.docx) metinleri için Ateşman (1997) okunabilirlik, kelime sayımı ve APA 7 / üslup denetim aracı.

Yalnızca Python 3 standart kütüphanesini kullanır; dış bağımlılık gerektirmez.

Ölçütler:
1. Kelime sayımı:
   - toplam_kelime_wc_w: Dosyadaki boşlukla ayrılmış tüm birimler (wc -w eşdeğeri)
   - toplam_kelime_temiz: Markdown işaretlerinden arındırılmış gerçek kelime sayısı
   - govde_nesir_kelime: Kaynakça/References, tablolar (|...|) ve blok alıntılar (> ...) hariç gövde kelime sayısı
2. Ateşman (1997) okunabilirlik analizi (hedef: 30–60 puan; amaç uzun ve iç içe cümleleri önlemek):
   - Formül: 198,825 - 40,175 * (hece / kelime) - 2,610 * (kelime / cümle)
   - Parantez içi atıflar puana girmez; ünlüsü olmayan birimler (2015, TDK vb.) hece ortalamasını düşürmez
   - Yalnızca yazarın Türkçe düz yazı paragrafları ölçülür (Abstract, Kaynakça, başlıklar, meta satırlar,
     kapak satırları, tablo/şekil etiketleri, tablolar ve blok alıntılar hariç)
   - Genel puan, ana bölüm (##) puanları, 30–60 aralığı dışındaki paragraflar ve çok uzun cümleler raporlanır
3. Akademik biçim ve üslup tarayıcısı:
   - APA 7 dışı '(Soyad, yıl: sayfa)' atıf biçimi tespiti (--atif-bicimi iki-nokta ile kapatılır)
   - Mekanik tekrar kalıpları ve belirsiz kaynak kalıpları (yalnızca uyarı, --strict bunlarda durmaz)
   - Doldurulmamış yer tutucu (TODO/TBD/[eklenecek] vb.) tespiti
   - Tırnak / kesme işareti biçim tutarlılığı (düz vs. kıvrık karışımı) ve emoji kontrolü
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from belge_oku import BelgeOkumaHatasi, belge_oku

ATESMAN_ALT = 30.0
ATESMAN_UST = 60.0
KISA_METIN = 100  # bundan kısa metin veya bölümde üst sınır aranmaz; birkaç kısa cümle puanı kolayca 60'ın üstüne çıkarır
COK_UZUN_CUMLE = 25  # bu kelime sayısını aşan cümleler bölünmesi için ayrıca listelenir

TURKISH_VOWELS = set("aeıioöuüAEIİOÖUÜâîûÂÎÛ")

# Ardından büyük harf gelse de cümle bitirmeyen kısaltmalar (unvan, "bkz." vb.)
ABBREVIATIONS = {
    "dr", "prof", "doç", "yrd", "öğr", "arş", "av", "bkz", "ör", "örn", "krş", "akt",
    "haz", "çev", "ed", "yay", "st", "ltd", "t.c", "m.ö", "m.s", "a.ş", "et al",
}

# Cümle sonunda da bulunabilen kısaltmalar ("böyle der.", "altı ay.", "şekil vb."):
# ardından büyük harfle başlayan sözcük gelirse nokta cümle sonu sayılır.
SENTENCE_END_ABBREVIATIONS = {
    "vd", "vb", "vs", "s", "m", "b", "c", "no", "sy", "yy", "bs", "der", "ay", "yak", "göst",
    "mad", "fık", "km", "cm", "mm", "kg", "gr", "lt", "dk", "sn", "sa", "kr", "tl",
    "şti", "inc", "vol", "pp",
}

_YIL = r"(?:(?:19|20)\d{2}[a-z]?|(?:t\.y\.|n\.d\.)(?:[-–‑][a-z]\b)?)"
_ATIF = (
    rf"(?:[^;()]*?,\s*)?{_YIL}(?:\s*,\s*{_YIL})*"
    r"(?:\s*,\s*(?:s|ss|p|pp|m|par|böl)\.[^;()]*|\s*:\s*\d[^;()]*)?"
)
PAREN_CITATION_RE = re.compile(rf"\s*\(\s*{_ATIF}(?:\s*;\s*{_ATIF})*\s*\)")

STYLE_PATTERNS: list[tuple[str, str]] = [
    ("yalnizca_degil_ayni_zamanda", r"\byalnızca\b[^.!?]{1,80}\bdeğil,?\s*aynı zamanda\b"),
    ("onemle_belirtmek_gerekir", r"\bönemle belirtmek gerekir\b"),
    ("bu_da_gostermektedir", r"\bbu\s+(?:da|durum)\b[^.!?]{0,60}\bgöstermektedir\b"),
    ("zengin_bir_doku", r"\bzengin bir doku\b"),
    ("cok_boyutlu", r"\bçok boyutlu\b"),
    ("kritik_rol_onem", r"\bkritik\s+(?:bir\s+)?(?:rol|önem|unsur|faktör)\b"),
    ("onemli_rol_oyna", r"\bönemli\s+(?:bir\s+)?rol\s+(?:oyna|üstlen)"),
    ("mesele_x_degil", r"\bmesele\b[^.!?]{1,50}\bdeğil,"),
    ("belirsiz_uzman_atfi", r"\b(?:uzmanlara göre|araştırmalar gösteriyor ki)\b"),
]

EMOJI_RE = re.compile(
    "["
    "\U0001F300-\U0001F9FF"
    "\U00002600-\U000026FF"
    "\U00002700-\U000027BF"
    "]"
)


def atesman_duzeyi(puan: float) -> str:
    if puan >= 90:
        return "Çok kolay (90–100)"
    if puan >= 70:
        return "Kolay (70–89)"
    if puan >= 50:
        return "Orta güçlükte (50–69)"
    if puan >= 30:
        return "Zor (30–49)"
    if puan >= 1:
        return "Çok zor (1–29)"
    return '"Çok zor" aralığının (1–29) da altında (<1)'


def turkce_lower(text: str) -> str:
    return text.replace("I", "ı").replace("İ", "i").lower()


def strip_markdown_inline(text: str) -> str:
    text = re.sub(r"`([^`]+)`", r"\1", text)
    text = re.sub(r"!\[([^\]]*)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"(\*\*|__|\*|_|~~)", "", text)
    text = re.sub(r"<[^>]+>", "", text)
    return text


def tokenize_words(text: str) -> list[str]:
    cleaned = strip_markdown_inline(text)
    cleaned = cleaned.replace("—", " ").replace("–", " ")
    words: list[str] = []
    for tok in cleaned.split():
        stripped = tok.strip(".,;:!?\"'()[]{}«»“”‘’…-*/#")
        if not stripped:
            continue
        if not re.search(r"[0-9A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîû]", stripped):
            continue
        words.append(stripped)
    return words


def count_syllables_word(word: str) -> int:
    return sum(1 for ch in word if ch in TURKISH_VOWELS)


def count_syllables_text(words: list[str]) -> int:
    return sum(count_syllables_word(w) for w in words)


def split_sentences(text: str) -> list[str]:
    cleaned = strip_markdown_inline(text).strip()
    if not cleaned:
        return []

    protected = cleaned
    protected = re.sub(
        r"\b(?:https?://)?[a-zA-Z0-9-]+(?:\.[a-zA-Z0-9-]+)+(?:/[^\s)]*)?",
        lambda m: m.group(0).replace(".", "\x03"),
        protected,
    )
    protected = re.sub(r"(?<=\d)\.(?=\d)", "\x03", protected)
    protected = re.sub(
        r"(\d+)\.(?=\s+[a-zçğıöşüâîû])",
        lambda m: m.group(1) + "\x03",
        protected,
    )
    for multi in ("T.C.", "M.Ö.", "M.S.", "A.Ş.", "t.c.", "m.ö.", "m.s.", "a.ş.", "et al."):
        protected = protected.replace(multi, multi.replace(".", "\x03"))

    protected = re.sub(
        r"\b([A-ZÇĞİÖŞÜ])\.(?=\s+[A-ZÇĞİÖŞÜa-zçğıöşü,)])",
        lambda m: m.group(1) + "\x03",
        protected,
    )
    for abbreviations, lookahead in (
        (ABBREVIATIONS, ""),
        (SENTENCE_END_ABBREVIATIONS, r"(?!\s+[\"“‘'(]?(?-i:[A-ZÇĞİÖŞÜÂÎÛ]))"),
    ):
        alternatives = "|".join(re.escape(a) for a in sorted(abbreviations, key=len, reverse=True))
        protected = re.sub(
            rf"\b({alternatives})\.{lookahead}",
            lambda m: m.group(1) + "\x03",
            protected,
            flags=re.IGNORECASE,
        )
    protected = re.sub(r"\.\.\.(?=\s+[a-zçğıöşüâîû])", "\x02", protected)
    protected = protected.replace("...", "\x01")

    parts = re.split(r'(?<=[.!?\x01])(?:["”’\')]*)\s+', protected)
    sentences: list[str] = []
    for part in parts:
        restored = part.replace("\x03", ".").replace("\x02", "...").replace("\x01", "...").strip()
        if restored and tokenize_words(restored):
            sentences.append(restored)
    return sentences


def strip_citations(text: str) -> str:
    """Parantez içi atıfları çıkarır; '(10 Aralık 2026)' gibi açıklama parantezlerine dokunmaz."""
    return PAREN_CITATION_RE.sub("", text)


def is_scorable_prose(text: str, is_list: bool) -> bool:
    """Kapak satırı, imza ve tablo/şekil etiketi gibi cümle olmayan kısa satırları ayırır."""
    words = tokenize_words(text)
    if len(words) < 3:
        return False
    if is_list or len(words) > 40:
        return True
    return bool(re.search(r"[.!?…:;][\"”’')\]]*$", strip_markdown_inline(text).strip()))


def compute_atesman(words: list[str], sentences: list[str]) -> dict[str, Any]:
    kelime_sayisi = len(words)
    cumle_sayisi = max(len(sentences), 1) if kelime_sayisi > 0 else 0
    hece_sayisi = count_syllables_text(words)
    heceli_kelime = sum(1 for w in words if count_syllables_word(w) > 0)

    if heceli_kelime == 0 or cumle_sayisi == 0:
        return {
            "kelime_sayisi": 0,
            "cumle_sayisi": 0,
            "hece_sayisi": 0,
            "ort_hece_kelime": 0.0,
            "ort_kelime_cumle": 0.0,
            "atesman_puani": 0.0,
            "atesman_duzeyi": "Veri yok",
        }

    ort_hece = hece_sayisi / heceli_kelime
    ort_cumle = kelime_sayisi / cumle_sayisi
    puan = 198.825 - 40.175 * ort_hece - 2.610 * ort_cumle
    return {
        "kelime_sayisi": kelime_sayisi,
        "cumle_sayisi": cumle_sayisi,
        "hece_sayisi": hece_sayisi,
        "ort_hece_kelime": round(ort_hece, 2),
        "ort_kelime_cumle": round(ort_cumle, 1),
        "atesman_puani": round(puan, 1),
        "atesman_duzeyi": atesman_duzeyi(puan),
    }


@dataclass
class ParagraphBlock:
    start_line: int
    end_line: int
    section_title: str
    text: str
    is_list: bool = False


def is_references_heading(title: str) -> bool:
    norm = turkce_lower(strip_markdown_inline(title)).strip()
    norm = re.sub(r"^\d+(?:\.\d+)*\.?\s*", "", norm)
    return norm in {"kaynakça", "kaynaklar", "references", "bibliography"} or norm.startswith(
        ("kaynakça", "references")
    )


def is_abstract_heading(title: str) -> bool:
    norm = turkce_lower(strip_markdown_inline(title)).strip()
    norm = re.sub(r"^\d+(?:\.\d+)*\.?\s*", "", norm)
    return norm in {"abstract", "english abstract", "summary"} or norm.startswith("abstract")


def is_metadata_line(line: str) -> bool:
    norm = turkce_lower(strip_markdown_inline(line)).strip()
    prefixes = (
        "anahtar kelimeler:",
        "keywords:",
        "yazar:",
        "kurum:",
        "iletişim:",
        "eposta:",
        "e-posta:",
        "orcid:",
    )
    return norm.startswith(prefixes)


def parse_markdown(text: str) -> dict[str, Any]:
    lines = text.splitlines()
    govde_nesir_lines: list[str] = []
    prose_paragraphs: list[ParagraphBlock] = []

    current_section = "Başlık / Ön Kısım"
    in_code_block = False
    in_references = False
    in_abstract = False
    ref_level = 99
    abs_level = 99

    buffer_lines: list[str] = []
    buffer_start = 1
    buffer_is_list = False

    def flush_buffer(end_line: int) -> None:
        nonlocal buffer_lines, buffer_start, buffer_is_list
        if not buffer_lines:
            return
        joined = " ".join(line.strip() for line in buffer_lines if line.strip())
        if joined and not in_references and not in_abstract and not is_metadata_line(joined):
            prose_paragraphs.append(
                ParagraphBlock(
                    start_line=buffer_start,
                    end_line=end_line,
                    section_title=current_section,
                    text=joined,
                    is_list=buffer_is_list,
                )
            )
        buffer_lines = []
        buffer_is_list = False

    for idx, raw_line in enumerate(lines, start=1):
        stripped = raw_line.strip()

        if stripped.startswith("```"):
            flush_buffer(idx - 1)
            in_code_block = not in_code_block
            continue
        if in_code_block:
            continue

        heading_match = re.match(r"^(#{1,6})\s+(.+)$", stripped)
        if heading_match:
            flush_buffer(idx - 1)
            level = len(heading_match.group(1))
            title = strip_markdown_inline(heading_match.group(2)).strip()

            if is_references_heading(title):
                in_references = True
                ref_level = level
            elif in_references and level <= ref_level:
                in_references = False

            if is_abstract_heading(title):
                in_abstract = True
                abs_level = level
            elif in_abstract and level <= abs_level:
                in_abstract = False

            if level <= 2 and not in_references and not in_abstract:
                current_section = title

            if not in_references:
                govde_nesir_lines.append(title)
            continue

        if re.match(r"^([-*_])\1{2,}$", stripped) or not stripped or stripped.startswith(">"):
            flush_buffer(idx - 1)
            continue

        if stripped.startswith("|") or (stripped.endswith("|") and "|" in stripped):
            flush_buffer(idx - 1)
            continue

        if in_references:
            continue

        list_match = re.match(r"^(?:[-*+]|(?:\d+[.)]))\s+(.+)$", stripped)
        if list_match:
            content_line = list_match.group(1)
            govde_nesir_lines.append(content_line)
            if buffer_lines:
                flush_buffer(idx - 1)
            buffer_start = idx
            buffer_is_list = True
            buffer_lines.append(content_line)
            continue

        govde_nesir_lines.append(stripped)
        if not buffer_lines:
            buffer_start = idx
            buffer_is_list = False
        elif buffer_is_list:
            flush_buffer(idx - 1)
            buffer_start = idx
            buffer_is_list = False
        buffer_lines.append(stripped)

    flush_buffer(len(lines))
    return {
        "govde_nesir_text": "\n".join(govde_nesir_lines),
        "prose_paragraphs": prose_paragraphs,
    }


def run_style_audit(text: str, atif_bicimi: str = "apa7") -> dict[str, Any]:
    lines = text.splitlines()
    mekanik_kaliplar: list[dict[str, Any]] = []
    apa_hatalari: list[dict[str, Any]] = []
    yer_tutucular: list[dict[str, Any]] = []
    bicim_uyarilari: list[dict[str, Any]] = []

    apa_colon_re = re.compile(rf"\([^)]*\b{_YIL}\s*:\s*\d+[^)]*\)")
    placeholder_re = re.compile(
        r"(\bTODO\b|\bTBD\b|\bFIXME\b|\[eklenecek\]|\[kaynak\s*ekle\]|\[yer\s*tutucu\])",
        re.IGNORECASE,
    )

    has_straight_apos = "'" in text
    has_curly_apos = ("’" in text) or ("‘" in text)
    has_straight_quote = '"' in text
    has_curly_quote = ("“" in text) or ("”" in text)

    if has_straight_apos and has_curly_apos:
        for idx, line in enumerate(lines, start=1):
            if "’" in line or "‘" in line:
                bicim_uyarilari.append({
                    "tur": "kesme_isareti_tutarsizligi",
                    "satir": idx,
                    "aciklama": "Metinde hem düz (') hem kıvrık (’/‘) kesme işareti kullanılmış; tek biçimde tutarlı olun.",
                })

    if has_straight_quote and has_curly_quote:
        for idx, line in enumerate(lines, start=1):
            if "“" in line or "”" in line:
                bicim_uyarilari.append({
                    "tur": "tirnak_isareti_tutarsizligi",
                    "satir": idx,
                    "aciklama": 'Metinde hem düz (") hem kıvrık (“/”) tırnak işareti kullanılmış; tek biçimde tutarlı olun.',
                })

    for idx, line in enumerate(lines, start=1):
        for name, pat in STYLE_PATTERNS:
            for m in re.finditer(pat, line, flags=re.IGNORECASE):
                mekanik_kaliplar.append({
                    "kalip": name,
                    "satir": idx,
                    "eslesme": m.group(0),
                })

        for m in apa_colon_re.finditer(line) if atif_bicimi == "apa7" else ():
            apa_hatalari.append({
                "satir": idx,
                "eslesme": m.group(0),
                "aciklama": "APA 7 dışı '(Soyad, yıl: sayfa)' biçimi tespit edildi; '(Soyad, yıl, s. X)' kullanın.",
            })

        for m in placeholder_re.finditer(line):
            yer_tutucular.append({
                "satir": idx,
                "eslesme": m.group(0),
            })

        for m in EMOJI_RE.finditer(line):
            bicim_uyarilari.append({
                "tur": "emoji_tespiti",
                "satir": idx,
                "aciklama": f"Resmî akademik metinde emoji tespit edildi: {m.group(0)}",
            })

    return {
        "mekanik_kalip_sayisi": len(mekanik_kaliplar),
        "mekanik_kaliplar": mekanik_kaliplar,
        "apa_hatali_atif_sayisi": len(apa_hatalari),
        "apa_hatali_atiflar": apa_hatalari,
        "yer_tutucu_sayisi": len(yer_tutucular),
        "yer_tutucular": yer_tutucular,
        "bicim_uyari_sayisi": len(bicim_uyarilari),
        "bicim_uyarilari": bicim_uyarilari,
    }


def analyze_text(
    raw_text: str,
    source_name: str = "<stdin>",
    min_words: int | None = None,
    max_words: int | None = None,
    atif_bicimi: str = "apa7",
) -> dict[str, Any]:
    parsed = parse_markdown(raw_text)
    paragraphs: list[ParagraphBlock] = parsed["prose_paragraphs"]

    wc_w = len(raw_text.split())
    temiz_toplam = len(tokenize_words(raw_text))
    govde_nesir = len(tokenize_words(parsed["govde_nesir_text"]))

    kelime_uyarilari: list[str] = []
    if min_words is not None:
        if wc_w < min_words:
            kelime_uyarilari.append(f"toplam_kelime (wc -w = {wc_w}) alt sınırın ({min_words}) altında.")
        if govde_nesir < min_words:
            kelime_uyarilari.append(f"govde_nesir_kelime ({govde_nesir}) alt sınırın ({min_words}) altında.")
    if max_words is not None:
        if wc_w > max_words:
            kelime_uyarilari.append(f"toplam_kelime (wc -w = {wc_w}) üst sınırın ({max_words}) üstünde.")
        if govde_nesir > max_words:
            kelime_uyarilari.append(f"govde_nesir_kelime ({govde_nesir}) üst sınırın ({max_words}) üstünde.")

    all_words: list[str] = []
    all_sentences: list[str] = []
    section_buckets: dict[str, tuple[list[str], list[str]]] = {}
    paragraph_reports: list[dict[str, Any]] = []
    uzun_cumleler: list[dict[str, Any]] = []
    kisa_cumle_sayisi = 0
    puanlanmayan: list[dict[str, Any]] = []

    for p in paragraphs:
        p_text = strip_citations(p.text)
        if not is_scorable_prose(p_text, p.is_list):
            puanlanmayan.append({"satir": p.start_line, "metin": p.text[:80]})
            continue
        p_sents = split_sentences(p_text)
        p_words = tokenize_words(" ".join(p_sents)) if p_sents else tokenize_words(p_text)
        p_stats = compute_atesman(p_words, p_sents)

        all_words.extend(p_words)
        all_sentences.extend(p_sents)

        sec_words, sec_sents = section_buckets.setdefault(p.section_title, ([], []))
        sec_words.extend(p_words)
        sec_sents.extend(p_sents)

        for s in p_sents:
            s_len = len(tokenize_words(s))
            if s_len > 16:
                uzun_cumleler.append({
                    "satir": p.start_line,
                    "kelime_sayisi": s_len,
                    "cumle": s[:120] + ("..." if len(s) > 120 else ""),
                })
            elif s_len < 6:
                kisa_cumle_sayisi += 1

        uyari = None
        if p_stats["kelime_sayisi"] > 0:
            if p_stats["atesman_puani"] < ATESMAN_ALT:
                uyari = f"{ATESMAN_ALT:.0f} puanın altında: cümleleri böl"
            elif p_stats["atesman_puani"] > ATESMAN_UST:
                uyari = f"{ATESMAN_UST:.0f} puanın üstünde: bilgi amaçlı, cümle uzatma"

        snippet = " ".join(p_words[:8]) + ("..." if len(p_words) > 8 else "")
        paragraph_reports.append({
            "satir_araligi": f"{p.start_line}-{p.end_line}",
            "bolum": p.section_title,
            "onizleme": snippet,
            **p_stats,
            "uyari": uyari,
        })

    genel_atesman = compute_atesman(all_words, all_sentences)
    total_sents = len(all_sentences)
    uzun_oran = round((len(uzun_cumleler) / total_sents) * 100, 1) if total_sents else 0.0
    kisa_oran = round((kisa_cumle_sayisi / total_sents) * 100, 1) if total_sents else 0.0

    bolum_raporlari: list[dict[str, Any]] = []
    for sec_title, (s_words, s_sents) in section_buckets.items():
        stats = compute_atesman(s_words, s_sents)
        bolum_raporlari.append({"bolum": sec_title, **stats})

    aralik_disi_paragraflar = [pr for pr in paragraph_reports if pr["uyari"] is not None]
    uslup = run_style_audit(raw_text, atif_bicimi)

    return {
        "dosya": source_name,
        "kelime_sayimi": {
            "toplam_kelime_wc_w": wc_w,
            "toplam_kelime_temiz": temiz_toplam,
            "govde_nesir_kelime": govde_nesir,
            "uyarilar": kelime_uyarilari,
        },
        "genel_atesman": genel_atesman,
        "cumle_dagilimi": {
            "toplam_cumle": total_sents,
            "uzun_cumle_gt16_sayisi": len(uzun_cumleler),
            "uzun_cumle_gt16_orani_yuzde": uzun_oran,
            "kisa_cumle_lt6_sayisi": kisa_cumle_sayisi,
            "kisa_cumle_lt6_orani_yuzde": kisa_oran,
            "cok_uzun_cumleler": [c for c in uzun_cumleler if c["kelime_sayisi"] > COK_UZUN_CUMLE],
            "en_uzun_cumleler": sorted(uzun_cumleler, key=lambda x: x["kelime_sayisi"], reverse=True)[:5],
        },
        "bolum_atesman": bolum_raporlari,
        "aralik_disi_paragraflar": aralik_disi_paragraflar,
        "tum_paragraflar": paragraph_reports,
        "puanlanmayan_satirlar": puanlanmayan,
        "uslup_denetimi": uslup,
    }


def aralikta(stats: dict[str, Any]) -> bool:
    if stats["kelime_sayisi"] == 0 or stats["atesman_puani"] < ATESMAN_ALT:
        return False
    return stats["atesman_puani"] <= ATESMAN_UST or stats["kelime_sayisi"] < KISA_METIN


def has_strict_violations(report: dict[str, Any]) -> bool:
    ks = report["kelime_sayimi"]
    ga = report["genel_atesman"]
    ud = report["uslup_denetimi"]

    if ks["uyarilar"]:
        return True
    if not aralikta(ga):
        return True
    if any(not aralikta(b) for b in report["bolum_atesman"]):
        return True
    # Kolay okunan tek paragraf ihlal değildir; aksi kural cümle uzatmaya iterdi.
    if any(pr["atesman_puani"] < ATESMAN_ALT for pr in report["aralik_disi_paragraflar"]):
        return True
    # Kalıp eşleşmesi ihlal değildir: "çok boyutlu" gibi bir ifade teknik terim olabilir, bağlamı insan/ajan tartar.
    if (
        ud["apa_hatali_atif_sayisi"] > 0
        or ud["yer_tutucu_sayisi"] > 0
        or ud["bicim_uyari_sayisi"] > 0
    ):
        return True
    return False


def format_text_report(report: dict[str, Any]) -> str:
    lines: list[str] = []
    ks = report["kelime_sayimi"]
    ga = report["genel_atesman"]
    cd = report["cumle_dagilimi"]
    ud = report["uslup_denetimi"]

    lines.append(f"=== AKADEMİK YAZIM VE ATEŞMAN (1997) DENETİM RAPORU: {report['dosya']} ===")
    lines.append("")
    lines.append("[1] KELİME SAYIMI")
    lines.append(f"  - toplam_kelime (wc -w eşdeğeri) : {ks['toplam_kelime_wc_w']}")
    lines.append(f"  - toplam_kelime (temizlenmiş)    : {ks['toplam_kelime_temiz']}")
    lines.append(f"  - govde_nesir_kelime             : {ks['govde_nesir_kelime']}")
    for u in ks["uyarilar"]:
        lines.append(f"  ! UYARI: {u}")
    lines.append("")
    lines.append(f"[2] GENEL TÜRKÇE DÜZ YAZI ATEŞMAN (1997) SONUCU (Hedef: {ATESMAN_ALT:.0f}–{ATESMAN_UST:.0f})")
    lines.append(f"  - Kelime / Cümle / Hece          : {ga['kelime_sayisi']} / {ga['cumle_sayisi']} / {ga['hece_sayisi']}")
    lines.append(f"  - Ort. hece / kelime             : {ga['ort_hece_kelime']}")
    lines.append(f"  - Ort. kelime / cümle            : {ga['ort_kelime_cumle']}")
    lines.append(f"  - Ateşman Puanı                  : {ga['atesman_puani']} -> {ga['atesman_duzeyi']}")
    if ga["kelime_sayisi"] == 0:
        lines.append("  ! UYARI: Ölçülecek düz yazı bulunamadı; bu rapor okunabilirlik onayı değildir.")
    elif not aralikta(ga):
        lines.append(f"  ! UYARI: Genel Ateşman puanı hedef {ATESMAN_ALT:.0f}–{ATESMAN_UST:.0f} aralığının dışındadır!")
    if report["puanlanmayan_satirlar"]:
        ornek = "; ".join(x["metin"][:30] for x in report["puanlanmayan_satirlar"][:4])
        lines.append(f"  - Puana alınmayan kısa satır      : {len(report['puanlanmayan_satirlar'])} (kapak, etiket vb.: {ornek})")
    lines.append("")
    lines.append("[3] UÇ CÜMLE DAĞILIMI")
    lines.append(f"  - Uzun cümle (>16 kelime)        : {cd['uzun_cumle_gt16_sayisi']} (%{cd['uzun_cumle_gt16_orani_yuzde']})")
    lines.append(f"  - Kısa cümle (<6 kelime)         : {cd['kisa_cumle_lt6_sayisi']} (%{cd['kisa_cumle_lt6_orani_yuzde']})")
    if cd["en_uzun_cumleler"]:
        lines.append("  - En uzun cümleler:")
        for item in cd["en_uzun_cumleler"]:
            lines.append(f"    * Satır {item['satir']} ({item['kelime_sayisi']} kelime): {item['cumle']}")
    if cd["cok_uzun_cumleler"]:
        lines.append(f"  ! {COK_UZUN_CUMLE} kelimeyi aşan {len(cd['cok_uzun_cumleler'])} cümle var; anlamı koruyarak böl.")
    lines.append("")
    lines.append("[4] ANA BÖLÜM ATEŞMAN PUANLARI")
    for b in report["bolum_atesman"]:
        flag = "" if aralikta(b) else " [ARALIK DIŞI]"
        lines.append(
            f"  - {b['bolum']}: {b['atesman_puani']} "
            f"(kelime={b['kelime_sayisi']}, cümle={b['cumle_sayisi']}, "
            f"ort_cümle={b['ort_kelime_cumle']}, ort_hece={b['ort_hece_kelime']}){flag}"
        )
    lines.append("")
    lines.append(f"[5] {ATESMAN_ALT:.0f}–{ATESMAN_UST:.0f} ARALIĞI DIŞINDAKİ PARAGRAFLAR ({len(report['aralik_disi_paragraflar'])} adet)")
    if not report["aralik_disi_paragraflar"]:
        lines.append(f"  - Yok (tüm paragraflar {ATESMAN_ALT:.0f}–{ATESMAN_UST:.0f} bandında).")
    else:
        for pr in report["aralik_disi_paragraflar"]:
            lines.append(
                f"  - Satır {pr['satir_araligi']} [{pr['bolum']}] -> Puan: {pr['atesman_puani']} "
                f"({pr['uyari']}, ort_cümle={pr['ort_kelime_cumle']}, ort_hece={pr['ort_hece_kelime']}) | \"{pr['onizleme']}\""
            )
    lines.append("")
    lines.append("[6] ÜSLUP, APA 7 VE BİÇİM TARAYICISI")
    not_kalip = " (uyarı: somut bilgi taşımıyorsa değiştir, yerindeyse bırak)" if ud["mekanik_kalip_sayisi"] else ""
    lines.append(f"  - Mekanik tekrar kalıbı sayısı   : {ud['mekanik_kalip_sayisi']}{not_kalip}")
    for mk in ud["mekanik_kaliplar"]:
        lines.append(f"    * Satır {mk['satir']} [{mk['kalip']}]: \"{mk['eslesme']}\"")
    lines.append(f"  - Hatalı APA '(Soyad, yıl: s.)'  : {ud['apa_hatali_atif_sayisi']}")
    for ah in ud["apa_hatali_atiflar"]:
        lines.append(f"    * Satır {ah['satir']}: {ah['eslesme']} -> {ah['aciklama']}")
    lines.append(f"  - Yer tutucu (TODO/TBD vb.)      : {ud['yer_tutucu_sayisi']}")
    for yt in ud["yer_tutucular"]:
        lines.append(f"    * Satır {yt['satir']}: \"{yt['eslesme']}\"")
    lines.append(f"  - Tırnak / emoji biçim uyarısı   : {ud['bicim_uyari_sayisi']}")
    for bu in ud["bicim_uyarilari"]:
        lines.append(f"    * Satır {bu['satir']} [{bu['tur']}]: {bu['aciklama']}")

    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Türkçe akademik Markdown ve Word metinleri için Ateşman (1997) 30–60 okunabilirlik, kelime sayımı ve APA 7 / üslup denetim aracı."
    )
    parser.add_argument("dosya", help="Analiz edilecek .md, .txt veya .docx dosyası ('-' ile stdin)")
    parser.add_argument("--min-words", type=int, default=None, help="Opsiyonel minimum kelime sınırı")
    parser.add_argument("--max-words", type=int, default=None, help="Opsiyonel maksimum kelime sınırı")
    parser.add_argument(
        "--atif-bicimi",
        choices=("apa7", "iki-nokta"),
        default="apa7",
        help="iki-nokta: kurumun istediği '(Soyad, yıl: sayfa)' biçimini hata saymaz (varsayılan: apa7)",
    )
    parser.add_argument("--strict", action="store_true", help="Kural/aralık ihlali varsa çıkış kodu 2 döndürür")
    parser.add_argument("--json", action="store_true", help="Çıktıyı JSON formatında yazdırır")
    parser.add_argument("--json-out", type=str, default=None, help="JSON raporunu ayrıca belirtilen dosyaya yazar")
    args = parser.parse_args(argv)

    if args.dosya == "-":
        raw_text = sys.stdin.read()
        source_name = "<stdin>"
        if not raw_text.strip():
            print("Hata: Denetlenecek metin yok (standart girdi boş).", file=sys.stderr)
            return 1
    else:
        try:
            raw_text, notlar = belge_oku(Path(args.dosya))
        except BelgeOkumaHatasi as e:
            print(f"Hata: {e}", file=sys.stderr)
            return 1
        for n in notlar:
            print(f"Not: {n}", file=sys.stderr)
        source_name = args.dosya

    report = analyze_text(
        raw_text,
        source_name=source_name,
        min_words=args.min_words,
        max_words=args.max_words,
        atif_bicimi=args.atif_bicimi,
    )

    if args.json_out:
        Path(args.json_out).write_text(
            json.dumps(report, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(format_text_report(report))

    if args.strict and has_strict_violations(report):
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
