#!/usr/bin/env python3
# raport.py - dzienny raport postepu weryfikacji hipotezy Gilbreatha do README.md (po polsku i angielsku)
# w repozytorium GitHub. / Daily progress report (Polish + English) for a GitHub README.
#
# Czyta (tylko czyta) punkt kontrolny i log programu gilbreath, dopisuje wiersz do historia.csv,
# generuje README.md i wysyla zmiany (git commit + push). Niczego nie zmienia w obliczeniach.
#
# Uzycie:   python3 raport.py [--repo ~/gilbreath-postep] [--ckpt ...] [--log ...] [--no-push]
# Cron:     0 20 * * * /usr/bin/python3 $HOME/gilbreath-postep/raport.py >> $HOME/gilbreath-data/raport.log 2>&1
# Wymaga tylko Pythona 3 (biblioteka standardowa) i gita skonfigurowanego do repozytorium.

import argparse
import csv
import datetime as dt
import math
import os
import re
import subprocess
import sys

HOME = os.path.expanduser("~")
ODLYZKO_BOUND = 10**13
ODLYZKO_N = 346065536839          # pi(10^13)
ODLYZKO_G = 635                   # najwieksza glebokosc do 10^13 (Odlyzko 1993)
# OEIS A393110: G(pi(10^k)) dla k = 2..15 (znane przed tym projektem)
OEIS_G = {2: 5, 3: 15, 4: 35, 5: 65, 6: 95, 7: 135, 8: 175, 9: 248, 10: 329, 11: 417, 12: 481, 13: 635, 14: 693, 15: 800}
# pi(10^k) (OEIS A006880), do porownania z programem
PI10 = {2: 25, 3: 168, 4: 1229, 5: 9592, 6: 78498, 7: 664579, 8: 5761455, 9: 50847534, 10: 455052511,
        11: 4118054813, 12: 37607912018, 13: 346065536839, 14: 3204941750802, 15: 29844570422669, 16: 279238341033925,
        17: 2623557157654233, 18: 24739954287740860}
PKT_HEAD = ["k", "G", "pi", "data", "wersja"]
CSV_HEAD = ["data", "sprawdzone_do", "n", "maks_glebokosc", "maks_glebokosc_p", "mln_lp_s", "wersja"]
SUP = str.maketrans("0123456789-", "⁰¹²³⁴⁵⁶⁷⁸⁹⁻")


def read_checkpoint(path):
    kv = {}
    with open(path, encoding="utf-8") as f:
        lines = f.read().splitlines()
    if not lines or not lines[0].startswith("gilbreath-checkpoint"):
        raise ValueError("to nie jest punkt kontrolny gilbreath: " + path)
    for ln in lines[1:]:
        if "=" in ln:
            k, v = ln.split("=", 1)
            kv[k.strip()] = v.strip()
    for k in ("verified_to", "prime_count", "max_k", "max_k_p"):
        if k not in kv:
            raise ValueError("brak pola %s w punkcie kontrolnym" % k)
    return kv


LOG_OK = re.compile(r"^\[(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)\] (?:KONIEC: |Przerwano.*?\. )?OK do (\d+) \| n=(\d+) .*?\| ([\d.]+) mln l\.p\./s")
LOG_PKT = re.compile(r"^\[(\d{4}-\d\d-\d\d) [^\]]*\] PUNKT 10\^(\d+): G\(pi\(10\^\d+\)\) = (\d+) \| pi\(10\^\d+\) = (\d+)")
LOG_REK = re.compile(r"^\[(\d{4}-\d\d-\d\d) [^\]]*\] REKORD glebokosci: K=(\d+) \| p=(\d+) \| n=(\d+)")
LOG_MAX = re.compile(r"^\[(\d{4}-\d\d-\d\d) [^\]]*\] (?:KONIEC: |Przerwano.*?\. )?OK do (\d+) \| n=\d+ \| maks\. glebokosc (\d+)")
REK_HEAD = ["K", "p", "n", "data", "od", "do"]
# rekordy opublikowane przez innych (do porownania w README)
COLONNA = [(788, "2,8·10¹⁴"), (800, "6,15·10¹⁴"), (806, "1,0025·10¹⁵"), (809, "1,2075·10¹⁵"), (811, "1,2125·10¹⁵")]
LOG_VER = re.compile(r"^\[[^\]]+\] gilbreath (\d+\.\d+\.\d+) \|")


def read_log(path, max_lines=20000):
    """Zwraca (lista (czas, sprawdzone_do, n, tempo), wersja, punkty 10^k). Czyta tylko koniec pliku."""
    pts, ver, pkt, rek = [], "", {}, {}
    if not os.path.exists(path):
        return pts, ver, pkt, rek
    prev = None                           # (sprawdzone_do, maks) z poprzedniej linii OK
    with open(path, "rb") as f:
        f.seek(0, 2)
        size = f.tell()
        f.seek(max(0, size - 4_000_000))
        tail = f.read().decode("utf-8", "replace").splitlines()[-max_lines:]
    for ln in tail:
        m = LOG_OK.match(ln)
        if m and "w tym przebiegu" not in ln:
            t = dt.datetime.strptime(m.group(1), "%Y-%m-%d %H:%M:%S")
            pts.append((t, int(m.group(2)), int(m.group(3)), float(m.group(4))))
        m = LOG_VER.match(ln)
        if m:
            ver = m.group(1)
        m = LOG_PKT.match(ln)
        if m:
            pkt[int(m.group(2))] = {"k": m.group(2), "G": m.group(3), "pi": m.group(4), "data": m.group(1), "wersja": ver}
        m = LOG_REK.match(ln)
        if m:                             # dokladny rekord (program >= 1.6.1)
            rek[int(m.group(2))] = {"K": m.group(2), "p": m.group(3), "n": m.group(4), "data": m.group(1), "od": "", "do": ""}
        m = LOG_MAX.match(ln)
        if m and "w tym przebiegu" not in ln:
            v, k = int(m.group(2)), int(m.group(3))
            if prev and k > prev[1] and k not in rek:
                # starsze wersje: wiadomo tylko, ze rekord padl miedzy dwoma liniami OK
                rek[k] = {"K": str(k), "p": "", "n": "", "data": m.group(1), "od": str(prev[0]), "do": str(v)}
            prev = (v, k)
    return pts, ver, pkt, rek


def load_rek(path):
    out = {}
    if os.path.exists(path):
        with open(path, newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                try:
                    out[int(r["K"])] = r
                except (KeyError, ValueError):
                    pass
    return out


def save_rek(path, rek):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=REK_HEAD)
        w.writeheader()
        for k in sorted(rek):
            w.writerow({h: rek[k].get(h, "") for h in REK_HEAD})


def load_pkt(path):
    out = {}
    if os.path.exists(path):
        with open(path, newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                try:
                    out[int(r["k"])] = r
                except (KeyError, ValueError):
                    pass
    return out


def save_pkt(path, pkt):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=PKT_HEAD)
        w.writeheader()
        for k in sorted(pkt):
            w.writerow({h: pkt[k].get(h, "") for h in PKT_HEAD})


def sci(x, digits=2, lang="pl"):
    """6,20·10¹⁴ (pl) / 6.20·10¹⁴ (en)"""
    if x <= 0:
        return "0"
    e = int(math.floor(math.log10(x)))
    m = x / 10**e
    s = "%.*f" % (digits, m)
    if lang == "pl":
        s = s.replace(".", ",")
    return "%s·10%s" % (s, str(e).translate(SUP))


def grp(x, lang="pl"):
    """18 776 869 040 634 (pl, spacje nierozdzielajace) / 18,776,869,040,634 (en)"""
    s = "{:,}".format(int(x))
    return s.replace(",", " ") if lang == "pl" else s


def dec(x, nd=1, lang="pl"):
    s = "%.*f" % (nd, x)
    return s.replace(".", ",") if lang == "pl" else s


def big_words(n, lang="pl"):
    """slownie w przyblizeniu: 18,8 biliona / 18.8 trillion"""
    if lang == "en":
        for v, w in ((10**15, "quadrillion"), (10**12, "trillion"), (10**9, "billion"), (10**6, "million")):
            if n >= v:
                return "%s %s" % (dec(n / v, 1, "en"), w)
        return grp(n, "en")
    for v, a, b, c in ((10**15, "biliard", "biliardy", "biliardów"), (10**12, "bilion", "biliony", "bilionów"),
                       (10**9, "miliard", "miliardy", "miliardów"), (10**6, "milion", "miliony", "milionów")):
        if n >= v:
            q = n / v
            r = round(q)
            if abs(q - r) > 1e-9:
                word = a + "a"                       # 18,8 biliona
            elif r == 1:
                word = a
            elif 2 <= r % 10 <= 4 and not 12 <= r % 100 <= 14:
                word = b
            else:
                word = c
            return dec(q, 1, "pl") + " " + word
    return grp(n, "pl")


def fmt_dur(sec, lang="pl"):
    if sec < 0 or not math.isfinite(sec):
        return "?"
    h = sec / 3600
    d = h / 24
    if lang == "en":
        if h < 48:
            return "about %d h" % round(h)
        if d < 60:
            return "about %d days" % round(d)
        return "about %s months" % dec(d / 30.44, 1, "en")
    if h < 48:
        return "ok. %d godz." % round(h)
    if d < 60:
        return "ok. %d dni" % round(d)
    return "ok. %s mies." % dec(d / 30.44, 1, "pl")


def rate_numbers_per_s(pts, now):
    """Tempo (kolejnych liczb na sekunde) z logu: ostatnie ~24 h, a gdy brak - cala dostepna historia."""
    if len(pts) < 2:
        return None
    last = pts[-1]
    first = None
    for p in pts:
        if (last[0] - p[0]).total_seconds() <= 26 * 3600:
            first = p
            break
    if first is None or first is last:
        first = pts[0]
    dtt = (last[0] - first[0]).total_seconds()
    if dtt <= 0 or last[1] <= first[1]:
        return None
    return (last[1] - first[1]) / dtt


def milestones(v):
    out = []
    for e in range(13, 20):
        for k in (1, 2, 5):
            out.append(k * 10**e)
    return [m for m in out if m > ODLYZKO_BOUND], [m for m in out if m > v]


def load_hist(path):
    rows = []
    if os.path.exists(path):
        with open(path, newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                rows.append(r)
    return rows


def save_hist(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=CSV_HEAD)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in CSV_HEAD})


TXT = {
    "pl": {
        "anchor": "polski",
        "title": "Stan weryfikacji (po polsku)",
        "intro": "Hipoteza Gilbreatha (Proth 1878, Gilbreath 1958): jeśli zapisać kolejne liczby pierwsze, "
                 "a pod nimi wielokrotnie wartości bezwzględne różnic sąsiednich wyrazów, to każdy wiersz "
                 "(poza pierwszym) zaczyna się od 1. Nie ma dowodu; sprawdza się ją komputerowo coraz dalej.",
        "state": "Stan na",
        "verified": "Sprawdzone wszystkie liczby pierwsze do",
        "count": "Liczba sprawdzonych liczb pierwszych n",
        "counter": "Kontrprzykład",
        "none": "**brak** – hipoteza zachodzi dla pierwszych n liczb pierwszych",
        "depth": "Największa potrzebna głębokość",
        "at": "przy p =",
        "rate": "Tempo",
        "rate_u": "mln liczb pierwszych/s",
        "growth": "Przyrost",
        "growth_u": "ok. %s kolejnych liczb na dobę",
        "odl": "Względem Odlyzki (1993, do 10¹³)",
        "odl_v": "%s× dalej (n: %s× więcej)",
        "next": "Następne progi (przy obecnym tempie)",
        "next_h": "| próg | za | około |",
        "reached": "Osiągnięte progi",
        "rek": "Rekordowe głębokości",
        "rek_i": "Każda nowa największa głębokość K (liczba wierszy trójkąta, w których przy tej liczbie pierwszej stoi coś "
                 "większego niż 2). Przy rekordach sprzed wersji 1.6.1 wiadomo tylko, między którymi granicami padły.",
        "rek_h": "| K | p | n | data |",
        "rek_between": "między %s a %s",
        "rek_more": "Wszystkie (%d) w pliku [rekordy.csv](rekordy.csv).",
        "rek_cmp": "Dla porównania – J.-F. Colonna ([strona](https://www.lactamme.polytechnique.fr/descripteurs/GilbreathConjecture.01.Ang.html)), "
                   "G(π(x)): %s. Odlyzko (1993): 635 do 10¹³.",
        "rek_at": "%d przy %s",
        "pkt": "Głębokość G(π(10ᵏ)) – ciąg OEIS [A393110](https://oeis.org/A393110)",
        "pkt_i": "G(π(x)) to największa głębokość potrzebna dla wszystkich liczb pierwszych do x. Program zapisuje ją "
                 "dokładnie w chwili przejścia przez każdą potęgę 10.",
        "pkt_h": "| x | G(π(x)) | π(x) | źródło |",
        "src_oeis": "OEIS (wcześniejsze obliczenia)",
        "src_ok": "ten projekt, %s – zgodne z OEIS",
        "src_bad": "ten projekt, %s – **inne niż w OEIS (%s)**",
        "src_new": "ten projekt, %s – **nowy wyraz**",
        "pi_bad": " (π inne niż znane: %s)",
        "pkt_next": "następny: 10%s",
        "hist": "Historia (ostatnie 14 raportów)",
        "hist_h": "| data | sprawdzone do | n | maks. głębokość | mln l.p./s |",
        "full": "Pełna historia: [historia.csv](historia.csv).",
        "how": "Jak to działa",
        "how1": "Sprzęt: Raspberry Pi 5 (4× Cortex-A76, 2,4 GHz), 4 wątki, praca ciągła.",
        "how2": "Program: własny weryfikator w C++ (gilbreath %s) z biblioteką primesieve; start od granicy "
                "sprawdzonej przez A. Odlyzkę w 1993 r. (π(10¹³) = %s, głębokość %d).",
        "how3": "Program pamięta stan („antyprzekątną” trójkąta różnic do głębokości L = %s) i co kilka minut "
                "zapisuje punkt kontrolny; po przerwie wznawia dokładnie od tego miejsca.",
        "how4": "„Głębokość” K liczby pierwszej to numer ostatniego wiersza, w którym pod nią stoi wartość > 2; "
                "dalej są już tylko 0 i 2, więc wiersze zaczynają się od 1.",
    },
    "en": {
        "anchor": "english",
        "title": "Verification status (in English)",
        "intro": "Gilbreath's conjecture (Proth 1878, Gilbreath 1958): write down the primes, then repeatedly "
                 "the absolute differences of neighbouring terms; every row after the first starts with 1. "
                 "There is no proof; it is checked by computer ever further.",
        "state": "Status as of",
        "verified": "All primes verified up to",
        "count": "Number of primes verified, n",
        "counter": "Counterexample",
        "none": "**none** – the conjecture holds for the first n primes",
        "depth": "Largest depth needed",
        "at": "at p =",
        "rate": "Speed",
        "rate_u": "million primes/s",
        "growth": "Progress",
        "growth_u": "about %s more integers per day",
        "odl": "Compared with Odlyzko (1993, up to 10¹³)",
        "odl_v": "%s× further (n: %s× more)",
        "next": "Next milestones (at the current speed)",
        "next_h": "| milestone | in | around |",
        "reached": "Milestones reached",
        "rek": "Record depths",
        "rek_i": "Every new largest depth K (number of triangle rows with a value greater than 2 at that prime). "
                 "For records before version 1.6.1 only the bounds between which they occurred are known.",
        "rek_h": "| K | p | n | date |",
        "rek_between": "between %s and %s",
        "rek_more": "All (%d) in [rekordy.csv](rekordy.csv).",
        "rek_cmp": "For comparison – J.-F. Colonna ([page](https://www.lactamme.polytechnique.fr/descripteurs/GilbreathConjecture.01.Ang.html)), "
                   "G(π(x)): %s. Odlyzko (1993): 635 up to 10¹³.",
        "rek_at": "%d at %s",
        "pkt": "Depth G(π(10ᵏ)) – OEIS sequence [A393110](https://oeis.org/A393110)",
        "pkt_i": "G(π(x)) is the largest depth needed for all primes up to x. The program records it exactly "
                 "when it passes each power of 10.",
        "pkt_h": "| x | G(π(x)) | π(x) | source |",
        "src_oeis": "OEIS (earlier computations)",
        "src_ok": "this project, %s – agrees with OEIS",
        "src_bad": "this project, %s – **differs from OEIS (%s)**",
        "src_new": "this project, %s – **new term**",
        "pi_bad": " (π differs from the known value: %s)",
        "pkt_next": "next: 10%s",
        "hist": "History (last 14 reports)",
        "hist_h": "| date | verified up to | n | max. depth | M primes/s |",
        "full": "Full history: [historia.csv](historia.csv).",
        "how": "How it works",
        "how1": "Hardware: Raspberry Pi 5 (4× Cortex-A76, 2.4 GHz), 4 threads, running continuously.",
        "how2": "Software: a custom C++ verifier (gilbreath %s) using the primesieve library; it starts where "
                "A. Odlyzko stopped in 1993 (π(10¹³) = %s, depth %d).",
        "how3": "The program keeps the state (the anti-diagonal of the difference triangle up to depth L = %s) "
                "and saves a checkpoint every few minutes; after an interruption it resumes exactly there.",
        "how4": "The depth K of a prime is the last row in which a value > 2 stands below it; further down there "
                "are only 0s and 2s, so those rows start with 1.",
    },
}


def rek_table(lang, rek):
    T = TXT[lang]
    if not rek:
        return []
    L = ["#### " + T["rek"], "", T["rek_i"], "", T["rek_h"], "|---|---|---|---|"]
    ks = sorted(rek, reverse=True)
    for k in ks[:20]:
        r = rek[k]
        p = grp(int(r["p"]), lang) if r.get("p") else (T["rek_between"] % (sci(int(r["od"]), 4, lang), sci(int(r["do"]), 4, lang)) if r.get("od") else "")
        n = grp(int(r["n"]), lang) if r.get("n") else ""
        L.append("| **%d** | %s | %s | %s |" % (k, p, n, r.get("data", "")))
    L += [""]
    if len(ks) > 20:
        L += [T["rek_more"] % len(ks), ""]
    L += [T["rek_cmp"] % ", ".join(T["rek_at"] % (k, x) for k, x in COLONNA), ""]
    return L


def pkt_table(lang, pkt, v, nps, now):
    T = TXT[lang]
    L = ["#### " + T["pkt"], "", T["pkt_i"], "", T["pkt_h"], "|---|---|---|---|"]
    for k in sorted(set(OEIS_G) | set(pkt)):
        x = "10%s" % str(k).translate(SUP)
        if k in pkt:
            r = pkt[k]
            G = int(r["G"]); d = r.get("data", "")
            if k in OEIS_G:
                src = T["src_ok"] % d if OEIS_G[k] == G else T["src_bad"] % (d, OEIS_G[k])
            else:
                src = T["src_new"] % d
            pi = int(r["pi"])
            if k in PI10 and PI10[k] != pi:
                src += T["pi_bad"] % grp(PI10[k], lang)
            L.append("| %s | **%d** | %s | %s |" % (x, G, grp(pi, lang), src))
        else:
            L.append("| %s | %d | %s | %s |" % (x, OEIS_G[k], grp(PI10[k], lang) if k in PI10 else "", T["src_oeis"]))
    k = len(str(v))                      # nastepna potega 10 powyzej v
    nxt = 10**k
    line = T["pkt_next"] % str(k).translate(SUP)
    if nps:
        sec = (nxt - v) / nps
        line += " – %s (%s)" % (fmt_dur(sec, lang), (now + dt.timedelta(seconds=sec)).strftime("%Y-%m-%d"))
    L += ["", line, ""]
    return L


def build_section(lang, ck, rows, pts, ver, now, nps, pkt, rek):
    T = TXT[lang]
    v = int(ck["verified_to"]); n = int(ck["prime_count"])
    mk = int(ck["max_k"]); mkp = int(ck["max_k_p"])
    rate_lp = pts[-1][3] if pts else None
    L = ['<a id="%s"></a>' % T["anchor"], "", "## " + T["title"], "", T["intro"], "",
         "### %s %s" % (T["state"], now.strftime("%Y-%m-%d %H:%M")), "", "| | |", "|---|---|"]
    L.append("| **%s** | **%s** (%s) |" % (T["verified"], sci(v, 2, lang), grp(v, lang)))
    L.append("| **%s** | **%s** (%s) |" % (T["count"], big_words(n, lang), grp(n, lang)))
    L.append("| **%s** | %s |" % (T["counter"], T["none"]))
    L.append("| %s | %d (%s %s) |" % (T["depth"], mk, T["at"], grp(mkp, lang)))
    if rate_lp:
        L.append("| %s | %s %s |" % (T["rate"], dec(rate_lp, 1, lang), T["rate_u"]))
    if nps:
        L.append("| %s | %s |" % (T["growth"], T["growth_u"] % sci(nps * 86400, 2, lang)))
    L.append("| %s | %s |" % (T["odl"], T["odl_v"] % (dec(v / ODLYZKO_BOUND, 1, lang), dec(n / ODLYZKO_N, 1, lang))))
    L.append("")
    reached, ahead = milestones(v)
    if nps and ahead:
        L += ["#### " + T["next"], "", T["next_h"], "|---|---|---|"]
        for m in ahead[:3]:
            sec = (m - v) / nps
            L.append("| %s | %s | %s |" % (sci(m, 0, lang), fmt_dur(sec, lang),
                                           (now + dt.timedelta(seconds=sec)).strftime("%Y-%m-%d")))
        L.append("")
    # data przy progu tylko, gdy przekroczono go miedzy dwoma raportami (wczesniejsze: bez daty)
    first_dates = {}
    prev = None
    for r in rows:
        try:
            rv = int(r["sprawdzone_do"])
        except (KeyError, ValueError):
            continue
        if prev is not None:
            for m in reached:
                if prev < m <= rv and m not in first_dates:
                    first_dates[m] = r["data"]
        prev = rv
    done = [m for m in reached if m <= v]
    if done:
        L += ["#### " + T["reached"], "",
              ", ".join("%s%s" % (sci(m, 0, lang), (" (" + first_dates[m] + ")") if m in first_dates else "") for m in done), ""]
    L += rek_table(lang, rek)
    L += pkt_table(lang, pkt, v, nps, now)
    if rows:
        L += ["#### " + T["hist"], "", T["hist_h"], "|---|---|---|---|---|"]
        for r in rows[-14:][::-1]:
            try:
                rate = r.get("mln_lp_s", "")
                L.append("| %s | %s | %s | %s | %s |" % (r["data"], sci(int(r["sprawdzone_do"]), 2, lang),
                                                       big_words(int(r["n"]), lang), r["maks_glebokosc"],
                                                       rate.replace(".", ",") if lang == "pl" else rate))
            except (KeyError, ValueError):
                continue
        L += ["", T["full"], ""]
    L += ["#### " + T["how"], "", "- " + T["how1"], "- " + T["how2"] % (ver or "?", grp(ODLYZKO_N, lang), ODLYZKO_G),
          "- " + T["how3"] % ck.get("depth", "?"), "- " + T["how4"], ""]
    return L


def build_readme(ck, rows, pts, ver, now, pkt, rek):
    nps = rate_numbers_per_s(pts, now)
    L = ["# Weryfikacja hipotezy Gilbreatha na Raspberry Pi 5 / Verifying Gilbreath's conjecture on a Raspberry Pi 5",
         "", "**[Polski](#polski) · [English](#english)**", ""]
    L += build_section("pl", ck, rows, pts, ver, now, nps, pkt, rek)
    L += ["---", ""]
    L += build_section("en", ck, rows, pts, ver, now, nps, pkt, rek)
    L += ["---", "",
          "_Raport generowany automatycznie raz na dobę przez `raport.py` na Raspberry Pi. "
          "Report generated automatically once a day by `raport.py` on a Raspberry Pi._", ""]
    return "\n".join(L)


def git(repo, *args, check=True):
    r = subprocess.run(["git", "-C", repo] + list(args), capture_output=True, text=True)
    if check and r.returncode != 0:
        raise RuntimeError("git %s: %s" % (" ".join(args), (r.stderr or r.stdout).strip()))
    return r


def main():
    ap = argparse.ArgumentParser(description="Dzienny raport Gilbreatha do README.md (GitHub)")
    ap.add_argument("--repo", default=os.path.join(HOME, "gilbreath-postep"))
    ap.add_argument("--ckpt", default=os.path.join(HOME, "gilbreath-data", "checkpoint.txt"))
    ap.add_argument("--log", default=os.path.join(HOME, "gilbreath-data", "gilbreath.log"))
    ap.add_argument("--no-push", action="store_true", help="tylko zapisz pliki, bez commit/push")
    a = ap.parse_args()

    now = dt.datetime.now().replace(microsecond=0)
    ck = read_checkpoint(a.ckpt)
    pts, ver, pkt_log, rek_log = read_log(a.log)
    if not a.no_push:
        git(a.repo, "pull", "--rebase", "--autostash", "-q", check=False)
    hist_path = os.path.join(a.repo, "historia.csv")
    rows = load_hist(hist_path)
    row = {"data": now.strftime("%Y-%m-%d"), "sprawdzone_do": ck["verified_to"], "n": ck["prime_count"],
           "maks_glebokosc": ck["max_k"], "maks_glebokosc_p": ck["max_k_p"],
           "mln_lp_s": ("%.2f" % pts[-1][3]) if pts else "", "wersja": ver}
    if rows and rows[-1].get("data") == row["data"]:
        rows[-1] = row                    # drugi raport tego samego dnia zastepuje pierwszy
    else:
        rows.append(row)
    save_hist(hist_path, rows)
    pkt_path = os.path.join(a.repo, "punkty.csv")
    pkt = load_pkt(pkt_path)
    for k, r in pkt_log.items():
        if k not in pkt:                  # pierwszy zapis zostaje (ta sama potega po restarcie nie nadpisuje)
            pkt[k] = r
    if pkt:
        save_pkt(pkt_path, pkt)
    rek_path = os.path.join(a.repo, "rekordy.csv")
    rek = load_rek(rek_path)
    for k, r in rek_log.items():
        if k not in rek or (r.get("p") and not rek[k].get("p")):   # dokladny zastepuje przyblizony
            rek[k] = r
    for hr in rows:                       # maksima z historii dziennych raportow (dokladne p, bez n)
        try:
            hk = int(hr["maks_glebokosc"])
        except (KeyError, ValueError):
            continue
        if hr.get("maks_glebokosc_p") and (hk not in rek or not rek[hk].get("p")):
            rek[hk] = {"K": str(hk), "p": hr["maks_glebokosc_p"], "n": "", "data": rek.get(hk, {}).get("data", hr["data"]), "od": "", "do": ""}
    mk = int(ck["max_k"])                 # obecne maksimum z punktu kontrolnego (zawsze dokladne p)
    if mk not in rek or not rek[mk].get("p"):
        old = rek.get(mk, {})
        rek[mk] = {"K": str(mk), "p": ck["max_k_p"], "n": ck.get("max_k_n", ""), "data": old.get("data", now.strftime("%Y-%m-%d")),
                   "od": "", "do": ""}
    save_rek(rek_path, rek)
    with open(os.path.join(a.repo, "README.md"), "w", encoding="utf-8") as f:
        f.write(build_readme(ck, rows, pts, ver, now, pkt, rek))
    print("[%s] raport: do %s, n=%s, maks. glebokosc %s" % (now, ck["verified_to"], ck["prime_count"], ck["max_k"]))
    if a.no_push:
        return 0
    git(a.repo, "add", "README.md", "historia.csv")
    if pkt:
        git(a.repo, "add", "punkty.csv")
    git(a.repo, "add", "rekordy.csv")
    if git(a.repo, "diff", "--cached", "--quiet", check=False).returncode == 0:
        print("brak zmian do wyslania")
        return 0
    git(a.repo, "commit", "-q", "-m", "Raport %s: do %s / verified to %s" % (row["data"], sci(int(ck["verified_to"])), sci(int(ck["verified_to"]), 2, "en")))
    git(a.repo, "push", "-q")
    print("wyslano na GitHub")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:  # cron: komunikat do pliku logu
        print("[%s] BLAD: %s" % (dt.datetime.now().replace(microsecond=0), e), file=sys.stderr)
        sys.exit(1)
