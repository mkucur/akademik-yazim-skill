#!/usr/bin/env python3
"""Türkçe ve İngilizce akademik Markdown ve Word (.docx) metinleri için APA 7 atıf–kaynakça eşleşme ve Crossref doğrulama aracı.

Yalnızca Python 3 standart kütüphanesini kullanır; dış bağımlılık gerektirmez.

Denetimler:
1. Yerel APA 7 eşleşme denetimi:
   - Metin içi parantez içi ve anlatısal atıfları çıkarır
   - Kaynakça / References bölümündeki künyeleri ayrıştırır
   - Metinde olup kaynakçada eksik olan eserleri, kaynakçada olup metinde kullanılmayan eserleri
     ve yinelenen künyeleri raporlar
   - Yazarı çözülemeyen yıllı parantezleri sessizce atlamaz, elle bakılması için listeler
   - APA 7 dışı '(Soyad, yıl: sayfa)' atıf biçimini yakalar (--atif-bicimi iki-nokta ile kapatılır)
2. Çevrimiçi Crossref REST API doğrulaması (--offline ile kapatılabilir):
   - DOI bulunan künyeleri doğrudan Crossref /works/{doi} uç noktasından sorgular
   - DOI bulunmayan künyeler için başlık + yazar + yıl sorgusuyla aday kayıt arar
   - DOI çözümlenmeme/halüsinasyon, yıl/yazar/başlık uyuşmazlığı ve geri çekilme
     (updated-by / is-retracted-by) uyarılarını raporlar
"""

from __future__ import annotations

import argparse
import difflib
import json
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from belge_oku import BelgeOkumaHatasi, belge_oku

USER_AGENT_BASE = "akademik-yazim-skill/2.0 (https://api.crossref.org; APA7-verifier)"

REFERENCE_HEADING_KEYWORDS = (
    "kaynakça",
    "kaynaklar",
    "references",
    "bibliography",
)

STOPWORDS = {
    "a", "an", "the", "of", "in", "on", "for", "and", "or", "to", "with", "from",
    "by", "as", "at", "is", "are", "be", "into", "between", "through", "over",
    "ve", "ile", "bir", "bu", "da", "de", "için", "icin", "uzerine", "üzerine",
    "hakkinda", "hakkında", "yonelik", "yönelik", "iliskin", "ilişkin", "icin",
}

TURKISH_CASE_SUFFIX_RE = re.compile(
    r"['’](?:nın|nin|nun|nün|ın|in|un|ün|dan|den|tan|ten|nda|nde|ta|te|da|de|"
    r"ya|ye|na|ne|a|e|ı|i|u|ü|la|le|yla|yle|ca|ce|s|m)?$",
    re.IGNORECASE,
)


# "vd.", "et al." ve Türkçe karşılıkları; ek almış biçimler dâhil ("ve arkadaşlarının", "vd.'nin")
ET_AL_PATTERN = r"(?:vd\.|et\s+al\.?|ve\s+(?:arkadaşları|diğerleri|ark\.|diğ\.))"
ET_AL_SUFFIX = r"(?:['’]?[a-zçğıöşü]+)?"
SECONDARY_RE = re.compile(r"(?:^|,\s*|\s)(?:aktaran|akt\.|as cited in)\s+", re.IGNORECASE)


def turkce_lower(text: str) -> str:
    return text.replace("I", "ı").replace("İ", "i").lower()


def normalize_ascii(text: str) -> str:
    """Türkçe harfleri, aksanları ve æ/œ/ß gibi ligatürleri karşılaştırma için sadeleştirir."""
    if not text:
        return ""
    s = turkce_lower(text)
    replacements = {
        "æ": "ae",
        "œ": "oe",
        "ß": "ss",
        "ø": "o",
        "ð": "d",
        "þ": "th",
        "ı": "i",
        "ğ": "g",
        "ş": "s",
        "ç": "c",
        "ö": "o",
        "ü": "u",
        "’": "'",
        "‘": "'",
        "–": "-",
        "—": "-",
    }
    for k, v in replacements.items():
        s = s.replace(k, v)
    s = unicodedata.normalize("NFKD", s)
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    s = re.sub(r"[^a-z0-9\s-]", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def strip_turkish_suffix(token: str) -> str:
    return TURKISH_CASE_SUFFIX_RE.sub("", token.strip())


def strip_markdown_inline(text: str) -> str:
    text = re.sub(r"`([^`]+)`", r"\1", text)
    text = re.sub(r"!\[([^\]]*)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"(\*\*|__|\*|_|~~)", "", text)
    text = re.sub(r"<[^>]+>", "", text)
    return text


def is_references_heading(title: str) -> bool:
    norm = turkce_lower(strip_markdown_inline(title)).strip()
    norm = re.sub(r"^\d+(?:\.\d+)*\.?\s*", "", norm)
    return norm in REFERENCE_HEADING_KEYWORDS or norm.startswith(("kaynakça", "references"))


def split_body_and_references(raw_text: str) -> tuple[list[tuple[int, str]], list[tuple[int, str]], int | None]:
    """Markdown dosyasını gövde satırları ve Kaynakça satırlarına ayırır."""
    lines = raw_text.splitlines()
    body_lines: list[tuple[int, str]] = []
    ref_lines: list[tuple[int, str]] = []
    in_code = False
    in_refs = False
    ref_level = 99
    ref_heading_line: int | None = None

    for idx, line in enumerate(lines, start=1):
        stripped = line.strip()
        if stripped.startswith("```"):
            in_code = not in_code
            continue
        if in_code:
            continue

        hm = re.match(r"^(#{1,6})\s+(.+)$", stripped)
        if hm:
            level = len(hm.group(1))
            title = hm.group(2).strip()
            if is_references_heading(title):
                in_refs = True
                ref_level = level
                ref_heading_line = idx
                continue
            if in_refs and level <= ref_level:
                in_refs = False

        if in_refs:
            ref_lines.append((idx, line))
        else:
            body_lines.append((idx, line))

    return body_lines, ref_lines, ref_heading_line


@dataclass
class ReferenceEntry:
    index: int
    line: int
    raw: str
    clean: str
    author_raw: str
    year: str
    year_base: str
    title: str
    doi: str | None
    url: str | None
    surnames: list[str] = field(default_factory=list)
    surnames_norm: list[str] = field(default_factory=list)
    corporate_norm: str = ""
    law_number: str | None = None
    is_corporate_or_legal: bool = False
    acronyms_norm: set[str] = field(default_factory=set)


@dataclass
class CitationOccurrence:
    line: int
    raw: str
    author_raw: str
    author_norm: str
    year: str
    year_base: str
    kind: str  # "parenthetical" | "narrative"
    explicit_surnames_norm: list[str] = field(default_factory=list)
    has_et_al: bool = False


DOI_RE = re.compile(
    r"(?:https?://(?:dx\.)?doi\.org/|doi:\s*)(10\.\d{4,9}/[^\s<>\]\"']+)",
    re.IGNORECASE,
)
RAW_DOI_RE = re.compile(r"\b(10\.\d{4,9}/[^\s<>\]\"']+)\b")
URL_RE = re.compile(r"https?://[^\s<>\]\"']+")
# Yıl: 2020, 2020a; tarihsiz kaynakta t.y., n.d. ve aynı yazarın birden çok tarihsiz kaynağı için t.y.-a
TARIHSIZ = r"(?:t\.y\.|n\.d\.)(?:[-–‑][a-z]\b)?"
YIL = rf"(?:(?:19|20)\d{{2}}[a-z]?|{TARIHSIZ})"
YIL_VAR_RE = re.compile(rf"\b(?:(?:19|20)\d{{2}}[a-z]?\b|{TARIHSIZ})")
# "t.y" veya "ty." gibi yanlış yazılmış tarihsiz atıflar da sessizce atlanmasın
YIL_BENZERI_RE = re.compile(r",\s*(?:(?:19|20)\d{2}[a-z]?\b|(?:t\.?\s?y|n\.?\s?d)\.?(?:[-–‑]?[a-z])?\s*(?:$|[,:]))")
YEAR_IN_REF_RE = re.compile(rf"\(\s*({YIL})(?:\s*,\s*[^)]*)?\)\.")


def yil_duzelt(year: str) -> str:
    """Tire çeşitlerini birleştirir: 't.y.–a' -> 't.y.-a'."""
    return re.sub(r"[–‑]", "-", year.strip())


def yil_koku(year: str) -> str:
    """Harf ekini atar: '2020a' -> '2020', 't.y.-a' -> 't.y.'."""
    if re.match(r"^(?:19|20)\d{2}", year):
        return year[:4]
    return re.sub(r"-[a-z]$", "", turkce_lower(year))


def extract_doi(text: str) -> str | None:
    text = text.replace("\\_", "_")
    m = DOI_RE.search(text) or RAW_DOI_RE.search(text)
    if not m:
        return None
    doi = m.group(1).rstrip(".,;:)*")
    return doi


def extract_title_from_rest(rest_raw: str) -> str:
    """APA 7 künyesinde yıldan sonraki kısımdan eser başlığını çıkarır."""
    s = rest_raw.strip()
    if not s:
        return ""
    # URL / DOI kısmını sondan ayır
    s = re.sub(r"\s*https?://\S+\s*$", "", s).strip()
    # Eğer yıldan hemen sonra italik başlık varsa (kitap, tez, rapor, standart): *Başlık*
    m_italic = re.match(r"^\*([^*]+)\*", s)
    if m_italic:
        return strip_markdown_inline(m_italic.group(1)).strip(" .")

    # Makale başlığı + *Dergi Adı* kalıbı: başlıkta '?' veya '!' olsa bile dergi italik kısmına kadar al
    m_before_journal = re.match(r"^(.+?)[.!?]\s+\*[^*]+\*", s)
    if m_before_journal:
        cand = strip_markdown_inline(m_before_journal.group(1)).strip()
        # Eğer dergiden önce editör listesi ("H. Bouamor, ...") varsa başlığı ilk '. ' noktasından kes
        m_ed = re.search(r"\.\s+[A-ZÇĞİÖŞÜ]\.\s+[A-ZÇĞİÖŞÜ]", cand)
        if m_ed:
            cand = cand[: m_ed.start()].strip()
        return cand.rstrip(".")

    clean = strip_markdown_inline(s)
    # Kısaltmalarda kesmemek için 2+ harfli kelimeden sonraki nokta+boşluk+büyük harf ara
    m_end = re.search(r"(?<![A-ZÇĞİÖŞÜ])\.\s+(?=[A-ZÇĞİÖŞÜ0-9\[])", clean)
    if m_end:
        return clean[: m_end.start()].strip().rstrip(".")
    return clean.split(".")[0].strip()


def parse_authors_from_ref(author_raw: str) -> tuple[list[str], bool, str | None]:
    """APA 7 yazar alanından soyadlarını ve kurumsal/mevzuat bilgisini çıkarır."""
    clean_full = strip_markdown_inline(author_raw).strip()
    if not clean_full:
        return [], False, None

    # Mevzuat / Kanun tespiti (ör. "Fikir ve Sanat Eserleri Kanunu, Kanun No. 5846")
    law_match = re.search(r"kanun\s+no\.?\s*(\d+)", clean_full, re.IGNORECASE)
    if law_match:
        law_num = law_match.group(1)
        law_name = clean_full.split(",")[0].strip().rstrip(".")
        return [law_name], True, law_num

    # Bireysel APA 7 yazar biçimi kontrolü: "Soyad, A." veya "Soyad, A. B."
    # Not: Son harfin noktasını koruyarak eşleştiririz (ör. "Tankink, T.").
    individual_pattern = re.compile(
        r"([^,;&]+?),\s*(?:[A-ZÇĞİÖŞÜ]\.(?:\s*-?\s*[A-ZÇĞİÖŞÜ]\.)*)"
    )
    matches = list(individual_pattern.finditer(clean_full))
    if matches:
        surnames: list[str] = []
        for m in matches:
            part = m.group(1).strip()
            # Başındaki "ve ", "& ", "and ", "," gibi bağlaçları ve önceki baş harf kalıntılarını temizle
            part = re.sub(r"^(?:,|ve\s+|and\s+|&\s+)+", "", part, flags=re.IGNORECASE).strip()
            part = re.sub(r"^(?:[A-ZÇĞİÖŞÜ]\.\s*)+", "", part).strip()
            if part:
                surnames.append(part)
        if surnames:
            return surnames, False, None

    # Kurumsal / grup yazar
    return [clean_full.rstrip(".")], True, None


def parse_references(ref_lines: list[tuple[int, str]]) -> list[ReferenceEntry]:
    """Kaynakça satırlarını paragraf bazında birleştirip künye listesine dönüştürür."""
    blocks: list[tuple[int, str]] = []
    buf: list[str] = []
    start_line = 0

    for line_no, raw_line in ref_lines:
        stripped = raw_line.strip()
        if not stripped:
            if buf:
                blocks.append((start_line, " ".join(buf)))
                buf = []
            continue
        # Madde işaretli veya numaralı kaynakça ise her madde ayrı blok
        list_m = re.match(r"^(?:[-*+]|\d+[.)])\s+(.+)$", stripped)
        if list_m:
            if buf:
                blocks.append((start_line, " ".join(buf)))
                buf = []
            blocks.append((line_no, list_m.group(1).strip()))
            continue
        if not buf:
            start_line = line_no
        buf.append(stripped)

    if buf:
        blocks.append((start_line, " ".join(buf)))

    entries: list[ReferenceEntry] = []
    for idx, (line_no, raw) in enumerate(blocks, start=1):
        clean = strip_markdown_inline(raw).strip()
        ym = YEAR_IN_REF_RE.search(clean)
        ym_raw = YEAR_IN_REF_RE.search(raw)

        if ym:
            author_raw = clean[: ym.start()].strip()
            year = yil_duzelt(ym.group(1))
            year_base = yil_koku(year)
            rest_for_title = raw[ym_raw.end() :].strip() if ym_raw else clean[ym.end() :].strip()
        else:
            author_raw = clean.split(".")[0].strip()
            year = ""
            year_base = ""
            rest_for_title = ""

        title = extract_title_from_rest(rest_for_title)
        # Ham metinden al: Markdown temizliği DOI ve URL içindeki alt çizgiyi (10.1007/..._12) siler
        doi = extract_doi(raw)
        url_m = URL_RE.search(raw)
        url = url_m.group(0).rstrip(".,;)*") if url_m else None

        surnames, is_corp, law_num = parse_authors_from_ref(author_raw)
        surnames_norm = [normalize_ascii(s) for s in surnames if normalize_ascii(s)]
        corporate_norm = normalize_ascii(author_raw.rstrip(".")) if is_corp else ""

        acronyms: set[str] = set()
        if is_corp:
            # Kurum adından büyük harf kısaltma adayı (ör. Türk Dil Kurumu -> tdk)
            words = [w for w in re.split(r"\s+", author_raw.rstrip(".")) if w and w[0].isupper()]
            if 2 <= len(words) <= 6:
                acronyms.add(normalize_ascii("".join(w[0] for w in words)))
            # Metinde parantez/köşeli parantez içinde geçen kısaltma varsa (ör. ISO Standard No.)
            for ac_m in re.finditer(r"\b([A-ZÇĞİÖŞÜ]{2,8})\b", clean):
                tok = normalize_ascii(ac_m.group(1))
                if tok not in {"doi", "url", "http", "https", "no", "ed", "ss", "tc"}:
                    acronyms.add(tok)

        entries.append(
            ReferenceEntry(
                index=idx,
                line=line_no,
                raw=raw,
                clean=clean,
                author_raw=author_raw,
                year=year,
                year_base=year_base,
                title=title,
                doi=doi,
                url=url,
                surnames=surnames,
                surnames_norm=surnames_norm,
                corporate_norm=corporate_norm,
                law_number=law_num,
                is_corporate_or_legal=is_corp,
                acronyms_norm=acronyms,
            )
        )

    return entries


def extract_acronyms_from_body(body_lines: list[tuple[int, str]]) -> dict[str, str]:
    """Metin içinde tanımlanan 'Tam Kurum Adı [KISALTMA] (YYYY)' kısaltmalarını çıkarır."""
    mapping: dict[str, str] = {}
    pat = re.compile(
        r"([A-ZÇĞİÖŞÜ][A-Za-zÇĞİÖŞÜçğıöşü\s&\-]{3,90}?)\s*\[([A-ZÇĞİÖŞÜ]{2,12})\]\s*(?:\(" + YIL + r"\)|,\s*" + YIL + r")"
    )
    for _, line in body_lines:
        clean = strip_markdown_inline(line)
        for m in pat.finditer(clean):
            full_name = normalize_ascii(m.group(1))
            acr = normalize_ascii(m.group(2))
            if full_name and acr:
                mapping[acr] = full_name
    return mapping


def parse_author_tokens(author_str: str) -> tuple[list[str], bool]:
    """Atıf yazar ifadesinden normalleştirilmiş soyadları ve vd./et al. durumunu çıkarır."""
    s = author_str.strip()
    # Başındaki bkz., ör., akt., see, cf. vb. niteleyicileri temizle
    s = re.sub(
        r"^(?:bkz\.|ör\.|örn\.|karş\.|krş\.|akt\.|see|cf\.|e\.g\.,?|for example,?)\s+",
        "",
        s,
        flags=re.IGNORECASE,
    ).strip()

    has_et_al = bool(re.search(rf"\b{ET_AL_PATTERN}", s, re.IGNORECASE))
    s_no_etal = re.sub(rf"\b{ET_AL_PATTERN}{ET_AL_SUFFIX}", "", s, flags=re.IGNORECASE).strip()
    s_no_etal = s_no_etal.rstrip(",. ")

    # Çok yazarlı ifadeleri ayır (" ve ", " & ", " and ", ", ")
    parts = re.split(r",?\s+(?:ve|and|&)\s+|\s*,\s*", s_no_etal, flags=re.IGNORECASE)
    cleaned_parts: list[str] = []
    for p in parts:
        p = strip_turkish_suffix(p.strip(" ,."))
        norm = normalize_ascii(p)
        if norm:
            cleaned_parts.append(norm)
    return cleaned_parts, has_et_al


def extract_citations(
    body_lines: list[tuple[int, str]],
    references: list[ReferenceEntry],
    acronym_map: dict[str, str],
    atif_bicimi: str = "apa7",
) -> tuple[list[CitationOccurrence], list[dict[str, Any]], list[dict[str, Any]]]:
    """Metin gövdesinden parantez içi ve anlatısal APA 7 atıflarını çıkarır."""
    citations: list[CitationOccurrence] = []
    apa_format_errors: list[dict[str, Any]] = []
    cozulemeyen: list[dict[str, Any]] = []

    apa_colon_re = re.compile(rf"\([^)]*\b{YIL}\s*:\s*\d+[^)]*\)")
    paren_re = re.compile(r"\(([^()]+)\)")

    # Bilinen yazar soyadları ve kurumsal kelimeler kümesi (anlatısal atıf sınırı için)
    known_ref_tokens: set[str] = set()
    for r in references:
        for sn in r.surnames_norm:
            known_ref_tokens.add(sn)
            for w in sn.split():
                if len(w) >= 3:
                    known_ref_tokens.add(w)
        if r.corporate_norm:
            known_ref_tokens.add(r.corporate_norm)
        if r.law_number:
            known_ref_tokens.add(r.law_number)
        known_ref_tokens.update(r.acronyms_norm)
    known_ref_tokens.update(acronym_map.keys())

    for line_no, raw_line in body_lines:
        clean = strip_markdown_inline(raw_line)
        if not clean.strip():
            continue

        # APA 7 dışı (Soyad, yıl: sayfa) biçim hatası taraması
        for m in apa_colon_re.finditer(clean) if atif_bicimi == "apa7" else ():
            apa_format_errors.append({
                "satir": line_no,
                "eslesme": m.group(0),
                "aciklama": "APA 7 dışı '(Soyad, yıl: sayfa)' biçimi tespit edildi; '(Soyad, yıl, s. X)' kullanın.",
            })

        for m in paren_re.finditer(clean):
            inner = m.group(1).strip()
            # Tarih/yıl içeriyor mu?
            if not YIL_VAR_RE.search(inner) and not YIL_BENZERI_RE.search(inner):
                continue
            # Yıl aralığı veya salt erişim tarihi/sayı ise atla: (1940–2015), (erişim: 20 Ekim 2026)
            if re.fullmatch(r"(?:19|20)\d{2}\s*[-–—]\s*(?:19|20)\d{2}", inner):
                continue
            if re.match(r"^(?:erişim|access|accessed|retrieved)\b", inner, re.IGNORECASE):
                continue

            # Durum 1: Anlatısal atıf: yalnızca yıl (ve varsa sayfa konumu) -> "(2016)" veya "(2016, s. 12)"
            narr_m = re.fullmatch(
                rf"({YIL})(?:\s*,\s*(?:s\.|ss\.|p\.|pp\.|m\.|par\.|böl\.)\s*[^;)]+|\s*:\s*\d[^;)]*)?",
                inner,
            )
            if narr_m:
                year = yil_duzelt(narr_m.group(1))
                year_base = yil_koku(year)
                prefix = clean[: m.start()].rstrip()
                # En yakın cümle/yan cümle başından itibaren yazar ifadesini çıkar
                clause = re.split(r"[.!?;:]\s+", prefix)[-1].strip()
                author_candidate = extract_narrative_author(clause, references, acronym_map)
                if author_candidate:
                    surnames_norm, has_et_al = parse_author_tokens(author_candidate)
                    citations.append(
                        CitationOccurrence(
                            line=line_no,
                            raw=f"{author_candidate} ({inner})",
                            author_raw=author_candidate,
                            author_norm=normalize_ascii(strip_turkish_suffix(author_candidate)),
                            year=year,
                            year_base=year_base,
                            kind="narrative",
                            explicit_surnames_norm=surnames_norm,
                            has_et_al=has_et_al,
                        )
                    )
                else:
                    cozulemeyen.append({"satir": line_no, "metin": f"{clause[-60:]} ({inner})"})
                continue

            # Durum 2: Parantez içi atıf(lar), noktalı virgülle ayrılmış olabilir
            segments = [seg.strip() for seg in inner.split(";") if seg.strip()]
            for seg in segments:
                # Örn: "Piller, 2016" veya "Piller vd., 2020, s. 12" veya "Piller, 2016, 2020"
                seg_m = re.match(
                    rf"^(.+?),\s*({YIL}(?:\s*,\s*{YIL})*)(?:,\s*(?:s\.|ss\.|p\.|pp\.|m\.|par\.|böl\.).*)?(?::\s*\d+.*)?$",
                    seg,
                )
                if not seg_m:
                    # Virgülden sonra yıl geliyorsa atıfa benziyor demektir; sessizce atlama
                    if YIL_BENZERI_RE.search(seg):
                        cozulemeyen.append({"satir": line_no, "metin": f"({seg})"})
                    continue
                # "Ateşman, 1997, aktaran Kaya, 2020": kaynakçada aranacak eser Kaya'dır
                author_part = SECONDARY_RE.split(seg_m.group(1))[-1].strip()
                # Köşeli parantez kısaltma tanımını temizle: "International Organization for Standardization [ISO]"
                author_part_clean = re.sub(r"\s*\[[^\]]+\]\s*", " ", author_part).strip()
                years_part = seg_m.group(2)
                years = [yil_duzelt(y) for y in re.findall(YIL, years_part)]
                # Yazar kısmı sadece rakam/tarih/ay adından ibaretse atıf değildir (ör. "Ağustos 2026")
                if not re.search(r"[A-Za-zÇĞİÖŞÜçğıöşü]", author_part_clean):
                    continue
                if re.fullmatch(
                    r"(?:ocak|şubat|mart|nisan|mayıs|haziran|temmuz|ağustos|eylül|ekim|kasım|aralık|"
                    r"january|february|march|april|may|june|july|august|september|october|november|december)",
                    turkce_lower(author_part_clean),
                ):
                    continue

                surnames_norm, has_et_al = parse_author_tokens(author_part_clean)
                for y in years:
                    y_base = yil_koku(y)
                    citations.append(
                        CitationOccurrence(
                            line=line_no,
                            raw=f"({seg})",
                            author_raw=author_part_clean,
                            author_norm=normalize_ascii(author_part_clean),
                            year=y,
                            year_base=y_base,
                            kind="parenthetical",
                            explicit_surnames_norm=surnames_norm,
                            has_et_al=has_et_al,
                        )
                    )

    return citations, apa_format_errors, cozulemeyen


def extract_narrative_author(
    clause: str,
    references: list[ReferenceEntry],
    acronym_map: dict[str, str],
) -> str | None:
    """Anlatısal '(YYYY)' öncesindeki tümceden yazar veya kurum/kanun adını çıkarır."""
    if not clause:
        return None

    # 1. Köşeli parantezli kurum tanımı: "... International Organization for Standardization [ISO]"
    m_acr = re.search(r"([A-ZÇĞİÖŞÜ][A-Za-zÇĞİÖŞÜçğıöşü\s&\-]{2,80}?)\s*\[([A-ZÇĞİÖŞÜ]{2,12})\]\s*$", clause)
    if m_acr:
        return m_acr.group(1).strip()

    # 2. Kanun adı: "... 5846 sayılı Fikir ve Sanat Eserleri Kanunu'nun"
    m_law = re.search(
        r"(\d{3,5}\s+sayılı\s+(?:[A-ZÇĞİÖŞÜ][A-Za-zÇĞİÖŞÜçğıöşü\s]+?)?Kanunu?(?:['’]?[a-zçğıöşü]+)?)\s*$",
        clause,
    )
    if m_law:
        return m_law.group(1).strip()

    # 3. Kaynakçadaki kurumsal yazar adlarından biri doğrudan tümce sonunda geçiyorsa
    clause_norm = normalize_ascii(strip_turkish_suffix(clause))
    for r in references:
        if r.is_corporate_or_legal and r.corporate_norm and len(r.corporate_norm) >= 4:
            if clause_norm.endswith(r.corporate_norm):
                return r.author_raw.rstrip(".")

    # 4. "... Soyad vd." veya "... Soyad et al."
    m_etal = re.search(
        r"([A-ZÇĞİÖŞÜ][A-Za-zÇĞİÖŞÜçğıöşüÆæØøÁáÉéÍíÓóÚú\-]+(?:\s+[A-ZÇĞİÖŞÜ][A-Za-zÇĞİÖŞÜçğıöşüÆæ\-]+)?\s+"
        + ET_AL_PATTERN + ET_AL_SUFFIX + r")\s*$",
        clause,
    )
    if m_etal:
        return m_etal.group(1).strip()

    # 5. İki veya daha çok yazarlı: "... Soyad1, Soyad2 ve Soyad3" / "... Soyad1 ve Soyad2" / "... Soyad1 & Soyad2" / "... Soyad1 and Soyad2"
    m_two = re.search(
        r"((?:[A-ZÇĞİÖŞÜ][A-Za-zÇĞİÖŞÜçğıöşüÆæØøÁáÉéÍíÓóÚú\-]+,\s+)*[A-ZÇĞİÖŞÜ][A-Za-zÇĞİÖŞÜçğıöşüÆæØøÁáÉéÍíÓóÚú\-]+\s+(?:ve|and|&)\s+[A-ZÇĞİÖŞÜ][A-Za-zÇĞİÖŞÜçğıöşüÆæØøÁáÉéÍíÓóÚú\-]+(?:['’][a-zçğıöşü]+)?)\s*$",
        clause,
    )
    if m_two:
        return m_two.group(1).strip()

    # 6. Çok sözcüklü özel/kurum adı (ör. "Türk Dil Kurumu" veya "World Health Organization")
    m_multi = re.search(
        r"([A-ZÇĞİÖŞÜ][A-Za-zÇĞİÖŞÜçğıöşüÆæ\-]+(?:\s+(?:ve|and|of|for|the|without|in|on)?\s*[A-ZÇĞİÖŞÜ][A-Za-zÇĞİÖŞÜçğıöşüÆæ\-]+){1,6}(?:['’][a-zçğıöşü]+)?)\s*$",
        clause,
    )
    if m_multi:
        cand = m_multi.group(1).strip()
        # Eğer son kelime tek başına bir yazar soyadıysa ve önceki kelimeler cümle başı kelimesiyse ayır
        words = cand.split()
        last_word_norm = normalize_ascii(strip_turkish_suffix(words[-1]))
        generic_starters = {
            "ardindan", "ayrica", "bununla", "ornek", "ornegin", "ozellikle",
            "sonuc", "ancak", "fakat", "oysa", "buna",
            "yontemsel", "kuramsal", "nicel", "nitel", "genel", "ilk", "ikinci",
            "daha", "bu", "su", "o", "ise", "gibi", "icin",
            "sonra", "sonrasinda", "nitekim", "boylece", "dolayisiyla", "benzer", "once", "oncelikle",
        }
        # Yalnızca baştaki geçiş sözcüklerini at; kurum adının tamamını koru
        while len(words) >= 2 and normalize_ascii(words[0]) in generic_starters:
            words = words[1:]
        cand = " ".join(words)
        # Tekil soyad referansı varsa sadece o soyadı döndür (ör. "Ardından Çetinkaya" -> "Çetinkaya")
        for r in references:
            if not r.is_corporate_or_legal and r.surnames_norm and r.surnames_norm[0] == last_word_norm:
                return words[-1]
        return cand

    # 7. Tek büyük harfli sözcük (tekil yazar soyadı veya kısaltma): "... Ateşman" / "... Piller" / "... ISO"
    m_single = re.search(
        r"\b([A-ZÇĞİÖŞÜ][A-Za-zÇĞİÖŞÜçğıöşüÆæØøÁáÉéÍíÓóÚú\-]{1,40}(?:['’][a-zçğıöşü]+)?)\s*$",
        clause,
    )
    if m_single:
        word = m_single.group(1).strip()
        norm_w = normalize_ascii(strip_turkish_suffix(word))
        # Yaygın yazar-olmayan kelimeleri (ör. "Yıl (2024)", "Tablo (2024)") ele
        non_authors = {
            "yil", "yili", "yilda", "donem", "donemi", "tarih", "tarihli",
            "rapor", "raporu", "kanun", "kanunu", "madde", "maddesi",
            "tablo", "sekil", "bolum", "ekim", "agustos", "aralik", "nisan",
            "ocak", "subat", "mart", "mayis", "haziran", "temmuz", "eylul", "kasim",
        }
        if norm_w in non_authors:
            return None
        return word

    return None


def trim_leading_words(
    cit: CitationOccurrence,
    references: list[ReferenceEntry],
    acronym_map: dict[str, str],
) -> bool:
    """'Sonra TDK (2020)' gibi atıflarda cümle başı sözcüklerini yazar adından ayırır.

    Yalnızca kalan ad bir künyeyle birebir örtüşürse düzeltir; 'X Kurumu' ile 'Y Kurumu'nu karıştırmaz.
    """
    words = cit.author_raw.split()
    for i in range(1, len(words)):
        rest = " ".join(words[i:])
        norm = normalize_ascii(strip_turkish_suffix(rest))
        for ref in references:
            if ref.year != cit.year:
                continue
            if ref.is_corporate_or_legal:
                names = {ref.corporate_norm} | ref.acronyms_norm
                names |= {a for a, full in acronym_map.items() if full == ref.corporate_norm}
            else:
                names = set(ref.surnames_norm[:1])
            if norm and norm in names:
                cit.raw = cit.raw.replace(cit.author_raw, rest, 1)
                cit.author_raw, cit.author_norm = rest, norm
                cit.explicit_surnames_norm = [norm]
                return True
    return False


def citation_matches_reference(
    cit: CitationOccurrence,
    ref: ReferenceEntry,
    acronym_map: dict[str, str],
) -> bool:
    """Tek bir metin içi atfın belirli bir kaynakça künyesiyle eşleşip eşleşmediğini kontrol eder."""
    # 1. Yıl kontrolü
    if not ref.year:
        return False
    if cit.year != ref.year:
        # Eğer birinde harf eki yoksa (ör. 2024 vs 2024a) eşleştirme yapma; yıl tam uyumlu olmalı
        return False

    # 2. Kısaltma eşleşmesi (ör. ISO -> International Organization for Standardization)
    cit_norm_plain = normalize_ascii(strip_turkish_suffix(cit.author_raw))
    if cit_norm_plain in acronym_map:
        expanded = acronym_map[cit_norm_plain]
        if ref.corporate_norm and (expanded in ref.corporate_norm or ref.corporate_norm in expanded):
            return True
    if ref.is_corporate_or_legal and cit_norm_plain in ref.acronyms_norm:
        return True

    # 3. Mevzuat / Kanun eşleşmesi
    if ref.law_number:
        if ref.law_number in cit.author_raw or (
            ref.surnames_norm and ref.surnames_norm[0] in cit_norm_plain
        ):
            return True

    # 4. Kurumsal / grup yazar eşleşmesi
    if ref.is_corporate_or_legal and ref.corporate_norm:
        if cit_norm_plain == ref.corporate_norm:
            return True
        if cit_norm_plain in ref.corporate_norm or ref.corporate_norm in cit_norm_plain:
            if len(cit_norm_plain) >= 4:
                return True
        # Token örtüşmesi (ör. iki kurum birlikte)
        c_toks = {t for t in cit_norm_plain.split() if t not in STOPWORDS}
        r_toks = {t for t in ref.corporate_norm.split() if t not in STOPWORDS}
        if c_toks and r_toks and len(c_toks & r_toks) / max(len(c_toks), 1) >= 0.75:
            return True

    # 5. Bireysel yazar eşleşmesi
    if not ref.surnames_norm or not cit.explicit_surnames_norm:
        return False

    # İlk yazar soyadı eşleşmeli (bileşik soyadlar dahil: "Otis Campbell" vs "Campbell")
    c_first = cit.explicit_surnames_norm[0]
    r_first = ref.surnames_norm[0]
    first_ok = (c_first == r_first) or (c_first in r_first.split()) or (r_first in c_first.split())
    if not first_ok:
        return False

    # İki yazar açıkça yazılmışsa ikincisi de eşleşmeli
    if len(cit.explicit_surnames_norm) >= 2 and not cit.has_et_al:
        if len(ref.surnames_norm) < 2:
            return False
        c_second = cit.explicit_surnames_norm[1]
        r_second = ref.surnames_norm[1]
        second_ok = (
            (c_second == r_second)
            or (c_second in r_second.split())
            or (r_second in c_second.split())
        )
        if not second_ok:
            return False

    # Atıfta "vd." / "et al." varsa kaynakçada en az 3 yazar (veya grup) olmalı — yine de eşleşmeyi bozmaz,
    # yalnızca yazar sayısı 1 ise eşleştirme yapma
    if cit.has_et_al and len(ref.surnames_norm) == 1 and not ref.is_corporate_or_legal:
        return False

    return True


def detect_duplicate_references(references: list[ReferenceEntry]) -> list[dict[str, Any]]:
    """Kaynakçada yinelenen (aynı DOI veya aynı yazar+yıl+başlık) künyeleri tespit eder."""
    duplicates: list[dict[str, Any]] = []
    seen_doi: dict[str, ReferenceEntry] = {}

    for i, ref in enumerate(references):
        if ref.doi:
            doi_key = ref.doi.lower()
            if doi_key in seen_doi:
                prev = seen_doi[doi_key]
                duplicates.append({
                    "sebep": "ayni_doi",
                    "satir_1": prev.line,
                    "satir_2": ref.line,
                    "doi": ref.doi,
                    "kunye_1": prev.clean[:120],
                    "kunye_2": ref.clean[:120],
                })
            else:
                seen_doi[doi_key] = ref

        for prev in references[:i]:
            if ref.doi and prev.doi and ref.doi.lower() == prev.doi.lower():
                continue  # zaten DOI üzerinden yakalandı
            if ref.year_base and ref.year_base == prev.year_base:
                a1 = ref.surnames_norm[0] if ref.surnames_norm else ref.corporate_norm
                a2 = prev.surnames_norm[0] if prev.surnames_norm else prev.corporate_norm
                # Tarihsiz web sayfaları aynı başlığı taşıyabilir; adresleri farklıysa ayrı kaynaktır
                ayri_sayfa = not ref.year_base.isdigit() and ref.url and prev.url and ref.url != prev.url
                if a1 and a1 == a2 and not ayri_sayfa:
                    t1 = normalize_ascii(ref.title)
                    t2 = normalize_ascii(prev.title)
                    sim = difflib.SequenceMatcher(None, t1, t2).ratio() if (t1 and t2) else 0.0
                    if sim >= 0.85 or normalize_ascii(ref.clean) == normalize_ascii(prev.clean):
                        duplicates.append({
                            "sebep": "ayni_yazar_yil_baslik",
                            "satir_1": prev.line,
                            "satir_2": ref.line,
                            "benzerlik": round(sim, 2),
                            "kunye_1": prev.clean[:120],
                            "kunye_2": ref.clean[:120],
                        })

    return duplicates


# ---------------------------------------------------------------------------
# Crossref REST API doğrulama modülü
# ---------------------------------------------------------------------------
def crossref_get_json(url: str, user_agent: str, timeout: float) -> tuple[int, dict[str, Any] | None, str | None]:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": user_agent,
            "Accept": "application/json",
        },
    )
    try:
        try:
            resp = urllib.request.urlopen(req, timeout=timeout)
        except urllib.error.HTTPError as e:
            if e.code != 429:
                raise
            # Hız sınırı: bir kez bekleyip yeniden dene
            bekle = e.headers.get("Retry-After", "")
            time.sleep(min(int(bekle) if bekle.isdigit() else 3, 10))
            resp = urllib.request.urlopen(req, timeout=timeout)
        with resp:
            body = resp.read().decode("utf-8", errors="replace")
            return resp.status, json.loads(body), None
    except urllib.error.HTTPError as e:
        return e.code, None, f"HTTP {e.code}: {e.reason}"
    except urllib.error.URLError as e:
        return 0, None, f"Ağ hatası: {e.reason}"
    except TimeoutError:
        return 0, None, f"Zaman aşımı ({timeout} sn)"
    except Exception as e:
        return 0, None, f"{type(e).__name__}: {e}"


def extract_crossref_years(msg: dict[str, Any]) -> set[int]:
    years: set[int] = set()
    fields = [
        msg.get("published-print"),
        msg.get("published-online"),
        msg.get("published"),
        msg.get("issued"),
        (msg.get("journal-issue") or {}).get("published-print"),
        (msg.get("journal-issue") or {}).get("published-online"),
    ]
    for f in fields:
        if isinstance(f, dict):
            parts = f.get("date-parts")
            if isinstance(parts, list) and parts and isinstance(parts[0], list) and parts[0]:
                y = parts[0][0]
                if isinstance(y, int):
                    years.add(y)
    return years


def check_crossref_retraction(msg: dict[str, Any]) -> list[str]:
    """Crossref kaydında geri çekilme (retraction / withdrawal) sinyallerini kontrol eder."""
    reasons: list[str] = []

    relation = msg.get("relation")
    if isinstance(relation, dict):
        for rel_key in ("is-retracted-by", "is-withdrawn-by"):
            items = relation.get(rel_key)
            if isinstance(items, list) and items:
                ids = [str(it.get("id", "")) for it in items if isinstance(it, dict)]
                reasons.append(f"relation.{rel_key}: {', '.join(ids) or 'var'}")

    # Geri çekilen makalenin kendi kaydı: bildirimi "updated-by" alanı gösterir
    bildirimler = {
        (str(u.get("type", "")).lower(), str(u.get("DOI", "")))
        for u in msg.get("updated-by") or []
        if isinstance(u, dict)
    }
    for utype, notice in sorted(bildirimler):
        if any(k in utype for k in ("retract", "withdraw", "removal")):
            reasons.append(f"updated-by ({utype}; bildirim: {notice or 'DOI yok'})")

    # "update-to" ise kaydın kendisinin bir geri çekme bildirimi olduğunu gösterir
    update_to = msg.get("update-to")
    if isinstance(update_to, list):
        for upd in update_to:
            if isinstance(upd, dict):
                utype = str(upd.get("type", "")).lower()
                ulabel = str(upd.get("label", "")).lower()
                if "retract" in utype or "withdraw" in utype or "retract" in ulabel:
                    reasons.append(f"kayıt, {upd.get('DOI', '?')} için yayımlanmış geri çekme bildirimidir")

    titles = msg.get("title") or []
    for t in titles:
        if isinstance(t, str) and re.search(r"^\s*(?:retracted|retraction|withdrawn)\b", t, re.IGNORECASE):
            reasons.append(f"başlıkta geri çekilme ibaresi: {t[:80]}")

    return reasons


def crossref_corrections(msg: dict[str, Any]) -> list[str]:
    """Düzeltme ve endişe bildirimi gibi, geri çekme dışındaki güncellemeleri listeler."""
    return sorted({
        f"{u.get('type', 'güncelleme')}: https://doi.org/{u.get('DOI', '?')}"
        for u in msg.get("updated-by") or []
        if isinstance(u, dict)
        and not any(k in str(u.get("type", "")).lower() for k in ("retract", "withdraw", "removal"))
    })


def clean_crossref_text(text: str) -> str:
    """Crossref başlıklarındaki XML/HTML etiketlerini (ör. <scp>) ve fazla boşlukları temizler."""
    s = re.sub(r"<[^>]+>", "", text)
    return re.sub(r"\s+", " ", s).strip()


def has_turkish_specific_chars(text: str) -> bool:
    return bool(re.search(r"[çğıöşüÇĞİÖŞÜ]", text))


def container_matches_crossref(ref: ReferenceEntry, cr_msg: dict[str, Any]) -> bool:
    """Künyedeki dergi/yayın yerinin Crossref container-title alanıyla örtüşüp örtüşmediğini kontrol eder."""
    containers = [clean_crossref_text(c) for c in (cr_msg.get("container-title") or []) if isinstance(c, str)]
    if not containers:
        return False
    ref_norm = normalize_ascii(ref.clean)
    for c in containers:
        cn = normalize_ascii(c)
        if cn and len(cn) >= 3 and cn in ref_norm:
            return True
    return False


def title_similarity(local_title: str, cr_msg: dict[str, Any]) -> float:
    """Yerel başlık ile Crossref başlığı (+ alt başlık / original-title) arasındaki en yüksek benzerliği hesaplar."""
    t_local = normalize_ascii(local_title)
    if not t_local:
        return 0.0

    cr_titles = [
        clean_crossref_text(t)
        for t in ((cr_msg.get("title") or []) + (cr_msg.get("original-title") or []))
        if isinstance(t, str) and t.strip()
    ]
    cr_subtitles = [
        clean_crossref_text(s)
        for s in (cr_msg.get("subtitle") or [])
        if isinstance(s, str) and s.strip()
    ]
    candidates: list[str] = []
    for t in cr_titles:
        candidates.append(normalize_ascii(t))
        for sub in cr_subtitles:
            candidates.append(normalize_ascii(f"{t} {sub}"))
        # İki nokta öncesi ana başlık kıyaslaması
        if ":" in t:
            candidates.append(normalize_ascii(t.split(":", 1)[0]))

    local_variants = [t_local]
    if ":" in local_title:
        local_variants.append(normalize_ascii(local_title.split(":", 1)[0]))

    best = 0.0
    for lv in local_variants:
        l_toks = {w for w in lv.split() if w not in STOPWORDS and len(w) > 1}
        for cv in candidates:
            if not cv:
                continue
            seq_ratio = difflib.SequenceMatcher(None, lv, cv).ratio()
            c_toks = {w for w in cv.split() if w not in STOPWORDS and len(w) > 1}
            if l_toks and c_toks:
                inter = len(l_toks & c_toks)
                overlap_min = inter / min(len(l_toks), len(c_toks))
                jaccard = inter / len(l_toks | c_toks)
                score = max(seq_ratio, 0.5 * jaccard + 0.5 * overlap_min)
            else:
                score = seq_ratio
            if score > best:
                best = score
    return round(best, 3)


def authors_match_crossref(ref: ReferenceEntry, cr_msg: dict[str, Any]) -> tuple[bool, list[str]]:
    """Yerel yazar soyadlarının Crossref yazar/editör listesiyle örtüşüp örtüşmediğini kontrol eder."""
    cr_people = (cr_msg.get("author") or []) + (cr_msg.get("editor") or [])
    cr_families: list[str] = []
    for p in cr_people:
        if isinstance(p, dict):
            fam = p.get("family") or p.get("name") or ""
            if fam:
                cr_families.append(str(fam))

    if not cr_families or ref.is_corporate_or_legal:
        return True, cr_families

    cr_norm_all = [normalize_ascii(f) for f in cr_families if normalize_ascii(f)]
    cr_tokens = {tok for f in cr_norm_all for tok in f.replace("-", " ").split() if len(tok) >= 2}

    for sn in ref.surnames_norm:
        sn_toks = [tok for tok in sn.replace("-", " ").split() if len(tok) >= 2]
        if sn in cr_norm_all or any(tok in cr_tokens for tok in sn_toks):
            return True, cr_families

    return False, cr_families


def verify_reference_crossref(
    ref: ReferenceEntry,
    user_agent: str,
    timeout: float,
) -> dict[str, Any]:
    """Tek bir kaynakça künyesini Crossref REST API üzerinden doğrular."""
    result: dict[str, Any] = {
        "satir": ref.line,
        "yazar": ref.author_raw,
        "yil": ref.year,
        "baslik": ref.title,
        "doi": ref.doi,
        "sorgu_turu": "doi" if ref.doi else "bibliyografik_arama",
        "durum": "bilinmiyor",
        "kritik_sorunlar": [],
        "uyarilar": [],
        "crossref_bilgi": None,
    }

    if ref.doi:
        encoded_doi = urllib.parse.quote(ref.doi, safe="")
        url = f"https://api.crossref.org/works/{encoded_doi}"
        status, data, err = crossref_get_json(url, user_agent, timeout)

        if status == 404:
            result["durum"] = "doi_bulunamadi"
            result["kritik_sorunlar"].append(
                f"DOI Crossref'te çözümlenemedi (HTTP 404 — olası hatalı veya uydurma DOI): {ref.doi}"
            )
            return result
        if status != 200 or not data or "message" not in data:
            result["durum"] = "ag_hatasi"
            result["uyarilar"].append(f"Crossref sorgusu tamamlanamadı: {err or f'HTTP {status}'}")
            return result

        msg = data["message"]
        cr_years = sorted(extract_crossref_years(msg))
        cr_title = clean_crossref_text((msg.get("title") or [""])[0])
        sim = title_similarity(ref.title, msg)
        author_ok, cr_authors = authors_match_crossref(ref, msg)
        container_ok = container_matches_crossref(ref, msg)
        retractions = check_crossref_retraction(msg)

        result["crossref_bilgi"] = {
            "doi": msg.get("DOI"),
            "baslik": cr_title,
            "yillar": cr_years,
            "yazarlar": cr_authors[:6],
            "baslik_benzerligi": sim,
        }

        if retractions:
            result["kritik_sorunlar"].append(f"GERİ ÇEKİLMİŞ YAYIN tespit edildi: {'; '.join(retractions)}")

        for duzeltme in crossref_corrections(msg):
            result["uyarilar"].append(f"Yayın için düzeltme/bildirim var, alıntılanan bulguyu kontrol et ({duzeltme})")

        year_mismatch = False
        if ref.year_base.isdigit() and cr_years:
            y_int = int(ref.year_base)
            if y_int not in cr_years:
                min_diff = min(abs(y_int - cy) for cy in cr_years)
                if min_diff > 1:
                    year_mismatch = True
                    result["kritik_sorunlar"].append(
                        f"Yıl uyuşmazlığı: künye={y_int}, Crossref={cr_years}"
                    )
                else:
                    result["uyarilar"].append(
                        f"1 yıllık erken çevrimiçi/basım farkı olabilir: künye={y_int}, Crossref={cr_years}"
                    )

        if not author_ok:
            result["kritik_sorunlar"].append(
                f"Yazar uyuşmazlığı: künye soyadları={ref.surnames}, Crossref={cr_authors[:5]}"
            )

        if ref.title:
            bilingual_turkish_deposit = (
                author_ok
                and not year_mismatch
                and container_ok
                and has_turkish_specific_chars(ref.title)
                and not has_turkish_specific_chars(cr_title)
            )
            if sim < 0.45:
                if bilingual_turkish_deposit:
                    result["uyarilar"].append(
                        f"Çift dilli Crossref kaydı (yazar, yıl ve dergi eşleşti; Crossref İngilizce başlık taşıyor): "
                        f"künye='{ref.title}' vs Crossref='{cr_title}'"
                    )
                else:
                    result["kritik_sorunlar"].append(
                        f"Başlık uyuşmazlığı (benzerlik={sim}): künye='{ref.title}' vs Crossref='{cr_title}'"
                    )
            elif sim < 0.65:
                result["uyarilar"].append(
                    f"Kısmi başlık farkı (benzerlik={sim}): künye='{ref.title}' vs Crossref='{cr_title}'"
                )

        if result["kritik_sorunlar"]:
            result["durum"] = "uyusmazlik_veya_hata"
        elif result["uyarilar"]:
            result["durum"] = "dogrulandi_uyarili"
        else:
            result["durum"] = "dogrulandi"
        return result

    # DOI yoksa: başlık + yazar + yıl ile Crossref bibliyografik arama
    yil = ref.year_base if ref.year_base.isdigit() else ""
    query_parts = [p for p in (ref.title, " ".join(ref.surnames[:2]), yil) if p]
    if not query_parts:
        result["durum"] = "crossref_kaydi_yok"
        result["uyarilar"].append("DOI yok ve arama için yeterli alan ayrıştırılamadı (manuel doğrulama gerekir).")
        return result

    query_str = urllib.parse.urlencode({"query.bibliographic": " ".join(query_parts), "rows": "3"})
    url = f"https://api.crossref.org/works?{query_str}"
    status, data, err = crossref_get_json(url, user_agent, timeout)

    if status != 200 or not data or "message" not in data:
        result["durum"] = "ag_hatasi"
        result["uyarilar"].append(f"Crossref bibliyografik araması tamamlanamadı: {err or f'HTTP {status}'}")
        return result

    items = (data["message"] or {}).get("items") or []
    best_item = None
    best_sim = 0.0
    best_author_ok = False

    for item in items:
        sim = title_similarity(ref.title, item)
        a_ok, _ = authors_match_crossref(ref, item)
        if sim > best_sim and (a_ok or sim >= 0.88):
            best_sim = sim
            best_item = item
            best_author_ok = a_ok

    if best_item and best_sim >= 0.72 and best_author_ok:
        cr_years = sorted(extract_crossref_years(best_item))
        cr_title = clean_crossref_text((best_item.get("title") or [""])[0])
        if (
            ref.year_base.isdigit()
            and cr_years
            and min(abs(int(ref.year_base) - cy) for cy in cr_years) > 1
        ):
            result["durum"] = "crossref_kaydi_yok"
            result["uyarilar"].append(
                f"Benzer başlıklı ama yılı farklı bir kayıt bulundu, aynı eser sayılmadı ve DOI önerilmedi: "
                f"'{cr_title}' (künye={ref.year_base}, Crossref={cr_years}). Elle doğrula."
            )
            return result
        _, cr_authors = authors_match_crossref(ref, best_item)
        retractions = check_crossref_retraction(best_item)

        result["crossref_bilgi"] = {
            "onerilen_doi": best_item.get("DOI"),
            "baslik": cr_title,
            "yillar": cr_years,
            "yazarlar": cr_authors[:6],
            "baslik_benzerligi": best_sim,
        }

        if retractions:
            result["kritik_sorunlar"].append(f"GERİ ÇEKİLMİŞ YAYIN tespit edildi: {'; '.join(retractions)}")

        if result["kritik_sorunlar"]:
            result["durum"] = "uyusmazlik_veya_hata"
        else:
            result["durum"] = "doi_olmadan_eslesti"
            if best_item.get("DOI"):
                result["uyarilar"].append(
                    f"Künyede DOI yok. Aday DOI (eklemeden önce yayıncı sayfasından doğrula): "
                    f"https://doi.org/{best_item.get('DOI')} — '{cr_title}', {best_item.get('publisher', 'yayıncı bilinmiyor')}"
                )
        return result

    # Crossref'te eşleşme bulunamadı (mevzuat, tez, rapor, kitap veya yerel dergi olabilir)
    result["durum"] = "crossref_kaydi_yok"
    result["uyarilar"].append(
        "DOI yok ve Crossref'te yüksek güvenilirlikli kayıt bulunamadı (mevzuat, tez, rapor veya yerel yayın olabilir; manuel doğrulama önerilir)."
    )
    return result


# ---------------------------------------------------------------------------
# Ana analiz ve raporlama
# ---------------------------------------------------------------------------
def analyze_document(
    raw_text: str,
    source_name: str,
    offline: bool = False,
    timeout: float = 10.0,
    delay: float = 0.15,
    mailto: str | None = None,
    atif_bicimi: str = "apa7",
) -> dict[str, Any]:
    body_lines, ref_lines, ref_heading_line = split_body_and_references(raw_text)
    references = parse_references(ref_lines)
    acronym_map = extract_acronyms_from_body(body_lines)
    citations, apa_errors, cozulemeyen = extract_citations(body_lines, references, acronym_map, atif_bicimi)
    duplicates = detect_duplicate_references(references)

    # Bire bir eşleştirme
    ref_citation_counts: dict[int, list[int]] = {r.index: [] for r in references}
    unmatched_citations: list[dict[str, Any]] = []

    for cit in citations:
        matched_indices = [
            r.index for r in references if citation_matches_reference(cit, r, acronym_map)
        ]
        if not matched_indices and cit.kind == "narrative" and trim_leading_words(cit, references, acronym_map):
            matched_indices = [
                r.index for r in references if citation_matches_reference(cit, r, acronym_map)
            ]
        if matched_indices:
            for idx in matched_indices:
                ref_citation_counts[idx].append(cit.line)
        else:
            unmatched_citations.append({
                "satir": cit.line,
                "tur": cit.kind,
                "atif": cit.raw,
                "yazar": cit.author_raw,
                "yil": cit.year,
            })

    unused_references: list[dict[str, Any]] = []
    matched_references: list[dict[str, Any]] = []
    for r in references:
        lines_hit = ref_citation_counts[r.index]
        if not lines_hit:
            unused_references.append({
                "satir": r.line,
                "yazar": r.author_raw,
                "yil": r.year,
                "baslik": r.title,
                "kunye": r.clean[:160],
            })
        else:
            matched_references.append({
                "satir": r.line,
                "yazar": r.author_raw,
                "yil": r.year,
                "atif_sayisi": len(lines_hit),
                "satirlar": sorted(set(lines_hit)),
            })

    # Çevrimiçi Crossref doğrulaması
    crossref_results: list[dict[str, Any]] = []
    if not offline and references:
        ua = USER_AGENT_BASE if not mailto else f"akademik-yazim-skill/2.0 (mailto:{mailto})"
        for idx, r in enumerate(references):
            if idx > 0 and delay > 0:
                time.sleep(delay)
            crossref_results.append(verify_reference_crossref(r, user_agent=ua, timeout=timeout))

    # Kritik ihlal özeti (--strict için)
    kritik_ihlaller: list[str] = []
    if ref_heading_line is None:
        kritik_ihlaller.append("Kaynakça / References başlığı bulunamadı.")
    if unmatched_citations:
        kritik_ihlaller.append(
            f"Metinde atıf yapılıp Kaynakça'da bulunmayan {len(unmatched_citations)} atıf örneği var."
        )
    if unused_references:
        kritik_ihlaller.append(
            f"Kaynakça'da yer alıp metinde hiç atıf yapılmayan {len(unused_references)} eser var."
        )
    if duplicates:
        kritik_ihlaller.append(f"Kaynakça'da {len(duplicates)} yinelenen künye tespit edildi.")
    if apa_errors:
        kritik_ihlaller.append(
            f"Metinde APA 7 dışı '(Soyad, yıl: sayfa)' biçimli {len(apa_errors)} hatalı atıf var."
        )

    cr_critical_count = sum(len(item["kritik_sorunlar"]) for item in crossref_results)
    if cr_critical_count > 0:
        kritik_ihlaller.append(
            f"Crossref doğrulamasında {cr_critical_count} kritik sorun (DOI çözümlenmeme, uyuşmazlık veya geri çekilme) tespit edildi."
        )

    cr_summary = {
        "mod": "cevrimdisi" if offline else "cevrimici_crossref",
        "sorgulanan": len(crossref_results),
        "dogrulandi": sum(1 for x in crossref_results if x["durum"] == "dogrulandi"),
        "dogrulandi_uyarili": sum(1 for x in crossref_results if x["durum"] == "dogrulandi_uyarili"),
        "doi_olmadan_eslesti": sum(1 for x in crossref_results if x["durum"] == "doi_olmadan_eslesti"),
        "crossref_kaydi_yok": sum(1 for x in crossref_results if x["durum"] == "crossref_kaydi_yok"),
        "doi_bulunamadi": sum(1 for x in crossref_results if x["durum"] == "doi_bulunamadi"),
        "uyusmazlik_veya_hata": sum(1 for x in crossref_results if x["durum"] == "uyusmazlik_veya_hata"),
        "ag_hatasi": sum(1 for x in crossref_results if x["durum"] == "ag_hatasi"),
    }

    return {
        "dosya": source_name,
        "kaynakca_baslik_satiri": ref_heading_line,
        "ozet": {
            "toplam_kaynakca_eseri": len(references),
            "toplam_metin_ici_atif": len(citations),
            "eslesen_kaynakca_eseri": len(matched_references),
            "metinde_var_kaynakcada_yok_sayisi": len(unmatched_citations),
            "kaynakcada_var_metinde_yok_sayisi": len(unused_references),
            "yinelenen_kunye_sayisi": len(duplicates),
            "apa_hatali_bicim_sayisi": len(apa_errors),
            "bire_bir_eslesme_tam": (
                ref_heading_line is not None
                and len(unmatched_citations) == 0
                and len(unused_references) == 0
                and len(duplicates) == 0
            ),
        },
        "metinde_var_kaynakcada_yok": unmatched_citations,
        "kaynakcada_var_metinde_yok": unused_references,
        "yinelenen_kunyeler": duplicates,
        "apa_hatali_atiflar": apa_errors,
        "cozulemeyen_atiflar": cozulemeyen,
        "eslesen_kaynaklar": matched_references,
        "crossref_ozet": cr_summary,
        "crossref_sonuclari": crossref_results,
        "kritik_ihlaller": kritik_ihlaller,
    }


def format_text_report(report: dict[str, Any]) -> str:
    lines: list[str] = []
    oz = report["ozet"]
    cr_oz = report["crossref_ozet"]

    lines.append(f"=== KAYNAKÇA VE APA 7 DOĞRULAMA RAPORU: {report['dosya']} ===")
    lines.append("")
    lines.append("[1] METİN İÇİ ATIF ↔ KAYNAKÇA BİRE BİR EŞLEŞME ÖZETİ")
    lines.append(f"  - Kaynakça başlık satırı             : {report['kaynakca_baslik_satiri'] or 'BULUNAMADI'}")
    lines.append(f"  - Kaynakça toplam eser sayısı        : {oz['toplam_kaynakca_eseri']}")
    lines.append(f"  - Metin içi tespit edilen atıf       : {oz['toplam_metin_ici_atif']}")
    lines.append(f"  - Eşleşen kaynakça eseri             : {oz['eslesen_kaynakca_eseri']}/{oz['toplam_kaynakca_eseri']}")
    lines.append(f"  - Metinde var, Kaynakça'da YOK       : {oz['metinde_var_kaynakcada_yok_sayisi']}")
    lines.append(f"  - Kaynakça'da var, metinde YOK       : {oz['kaynakcada_var_metinde_yok_sayisi']}")
    lines.append(f"  - Yinelenen künye sayısı             : {oz['yinelenen_kunye_sayisi']}")
    lines.append(f"  - Hatalı APA '(Soyad, yıl: s.)'      : {oz['apa_hatali_bicim_sayisi']}")
    lines.append(f"  - Bire bir eşleşme durumu            : {'TAM EŞLEŞME' if oz['bire_bir_eslesme_tam'] else 'EKSİK / UYUŞMAZLIK VAR'}")

    if report["metinde_var_kaynakcada_yok"]:
        lines.append("")
        lines.append("[2] METİNDE OLUP KAYNAKÇA'DA EKSİK OLAN ATIFLAR")
        for item in report["metinde_var_kaynakcada_yok"]:
            lines.append(f"  - Satır {item['satir']} [{item['tur']}]: {item['atif']} (yazar='{item['yazar']}', yıl='{item['yil']}')")

    if report["kaynakcada_var_metinde_yok"]:
        lines.append("")
        lines.append("[3] KAYNAKÇA'DA OLUP METİNDE KULLANILMAYAN ESERLER")
        for item in report["kaynakcada_var_metinde_yok"]:
            lines.append(f"  - Satır {item['satir']}: {item['kunye']}")

    if report["yinelenen_kunyeler"]:
        lines.append("")
        lines.append("[4] YİNELENEN KÜNYELER")
        for dup in report["yinelenen_kunyeler"]:
            lines.append(f"  - Satır {dup['satir_1']} ↔ Satır {dup['satir_2']} [{dup['sebep']}]: {dup['kunye_1']}")

    if report["apa_hatali_atiflar"]:
        lines.append("")
        lines.append("[5] APA 7 DIŞI HATALI ATIF BİÇİMLERİ")
        for err in report["apa_hatali_atiflar"]:
            lines.append(f"  - Satır {err['satir']}: {err['eslesme']} -> {err['aciklama']}")

    if report["cozulemeyen_atiflar"]:
        lines.append("")
        lines.append("[!] YAZARI ÇÖZÜLEMEYEN YILLI PARANTEZLER (atıf olabilir, elle kontrol et)")
        for item in report["cozulemeyen_atiflar"]:
            lines.append(f"  - Satır {item['satir']}: {item['metin']}")

    lines.append("")
    lines.append(f"[6] CROSSREF REST API DOĞRULAMASI ({cr_oz['mod']})")
    if cr_oz["mod"] == "cevrimdisi":
        lines.append("  - --offline bayrağı etkin; çevrimiçi DOI ve Crossref doğrulaması atlandı.")
    else:
        lines.append(
            f"  - Sorgulanan={cr_oz['sorgulanan']} | Doğrulanan DOI={cr_oz['dogrulandi']} | "
            f"Uyarılı DOI={cr_oz['dogrulandi_uyarili']} | DOI'siz Eşleşen={cr_oz['doi_olmadan_eslesti']} | "
            f"Crossref Kaydı Yok={cr_oz['crossref_kaydi_yok']} | DOI Bulunamadı={cr_oz['doi_bulunamadi']} | "
            f"Uyuşmazlık/Geri Çekilme={cr_oz['uyusmazlik_veya_hata']} | Ağ Hatası={cr_oz['ag_hatasi']}"
        )
        for item in report["crossref_sonuclari"]:
            etiket = item["durum"].upper()
            doi_str = item["doi"] or "DOI yok"
            lines.append(f"  - Satır {item['satir']} [{etiket}] ({item['yazar']}, {item['yil']}) | {doi_str}")
            for ks in item["kritik_sorunlar"]:
                lines.append(f"      ! KRİTİK: {ks}")
            for uy in item["uyarilar"]:
                lines.append(f"      * Bilgi/Uyarı: {uy}")

    lines.append("")
    if report["kritik_ihlaller"]:
        lines.append(f"[SONUÇ] {len(report['kritik_ihlaller'])} KRİTİK İHLAL TESPİT EDİLDİ:")
        for ih in report["kritik_ihlaller"]:
            lines.append(f"  ! {ih}")
    elif cr_oz["ag_hatasi"]:
        lines.append(
            f"[SONUÇ] Kritik ihlal görülmedi, ancak {cr_oz['ag_hatasi']} künye ağ hatası nedeniyle "
            "DOĞRULANAMADI; bağlantı düzelince yeniden çalıştır."
        )
    else:
        lines.append("[SONUÇ] TÜM KRİTİK DENETİMLER BAŞARILI (İhlal yok).")

    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="APA 7 metin içi atıf–kaynakça eşleşme ve Crossref REST API doğrulama aracı."
    )
    parser.add_argument("dosya", help="Denetlenecek .md, .txt veya .docx dosyası")
    parser.add_argument(
        "--atif-bicimi",
        choices=("apa7", "iki-nokta"),
        default="apa7",
        help="iki-nokta: kurumun istediği '(Soyad, yıl: sayfa)' biçimini hata saymaz (varsayılan: apa7)",
    )
    parser.add_argument(
        "--offline",
        action="store_true",
        help="Çevrimiçi Crossref REST API sorgularını atlar",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Çıktıyı saf JSON formatında stdout'a yazdırır",
    )
    parser.add_argument(
        "--json-out",
        type=str,
        default=None,
        help="JSON raporunu ayrıca belirtilen dosya yoluna kaydeder",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Kritik ihlal varsa çıkış kodunu 2 yapar",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=10.0,
        help="Crossref HTTP istek zaman aşımı (saniye, varsayılan: 10)",
    )
    parser.add_argument(
        "--delay",
        type=float,
        default=0.15,
        help="Crossref istekleri arası bekleme süresi (saniye, varsayılan: 0.15)",
    )
    parser.add_argument(
        "--mailto",
        type=str,
        default=None,
        help="Crossref polite pool User-Agent iletişim e-postası",
    )
    args = parser.parse_args(argv)

    path = Path(args.dosya)
    try:
        raw_text, notlar = belge_oku(path)
    except BelgeOkumaHatasi as e:
        print(f"Hata: {e}", file=sys.stderr)
        return 1
    for n in notlar:
        print(f"Not: {n}", file=sys.stderr)
    report = analyze_document(
        raw_text,
        source_name=str(path),
        offline=args.offline,
        timeout=args.timeout,
        delay=args.delay,
        mailto=args.mailto,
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

    if args.strict and report["kritik_ihlaller"]:
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
