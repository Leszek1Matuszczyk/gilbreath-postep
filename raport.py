#!/usr/bin/env python3
# raport.py - dzienny raport postepu weryfikacji hipotezy Gilbreatha do README.md w repozytorium GitHub.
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
LOG_VER = re.compile(r"^\[[^\]]+\] gilbreath (\d+\.\d+\.\d+) \|")


def read_log(path, max_lines=20000):
    """Zwraca (lista (czas, sprawdzone_do, n, tempo), wersja). Czyta tylko koniec pliku."""
    pts, ver = [], ""
    if not os.path.exists(path):
        return pts, ver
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
    return pts, ver


def sci(x, digits=2):
    """6,20·10¹⁴"""
    if x <= 0:
        return "0"
    e = int(math.floor(math.log10(x)))
    m = x / 10**e
    s = ("%.*f" % (digits, m)).replace(".", ",")
    return "%s·10%s" % (s, str(e).translate(SUP))


def grp(x):
    """18 776 869 040 634 (spacje nierozdzielajace)"""
    return "{:,}".format(int(x)).replace(",", "\u00a0")


def pl_big(n):
    """slownie w przyblizeniu: 18,8 biliona"""
    for v, a, b, c in ((10**15, "biliard", "biliardy", "biliardów"), (10**12, "bilion", "biliony", "bilionów"),
                       (10**9, "miliard", "miliardy", "miliardów"), (10**6, "milion", "miliony", "milionów")):
        if n >= v:
            q = n / v
            s = ("%.1f" % q).replace(".", ",")
            return s + " " + (a + "a" if abs(q - round(q)) > 1e-9 else (a if round(q) == 1 else (b if 2 <= round(q) % 10 <= 4 and not 12 <= round(q) % 100 <= 14 else c)))
    return grp(n)


def fmt_dur(sec):
    if sec < 0 or not math.isfinite(sec):
        return "?"
    h = sec / 3600
    if h < 48:
        return "ok. %d godz." % round(h)
    d = h / 24
    if d < 60:
        return "ok. %d dni" % round(d)
    return "ok. %.1f mies." % (d / 30.44)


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


def build_readme(ck, rows, pts, ver, now):
    v = int(ck["verified_to"]); n = int(ck["prime_count"])
    mk = int(ck["max_k"]); mkp = int(ck["max_k_p"])
    rate_lp = pts[-1][3] if pts else None
    nps = rate_numbers_per_s(pts, now)
    L = []
    L.append("# Weryfikacja hipotezy Gilbreatha na Raspberry Pi 5")
    L.append("")
    L.append("Hipoteza Gilbreatha (Proth 1878, Gilbreath 1958): jeśli zapisać kolejne liczby pierwsze, "
             "a pod nimi wielokrotnie wartości bezwzględne różnic sąsiednich wyrazów, to każdy wiersz "
             "(poza pierwszym) zaczyna się od 1. Nie ma dowodu; sprawdza się ją komputerowo coraz dalej.")
    L.append("")
    L.append("## Stan na %s" % now.strftime("%Y-%m-%d %H:%M"))
    L.append("")
    L.append("| | |")
    L.append("|---|---|")
    L.append("| **Sprawdzone wszystkie liczby pierwsze do** | **%s** (%s) |" % (sci(v), grp(v)))
    L.append("| **Liczba sprawdzonych liczb pierwszych n** | **%s** (%s) |" % (pl_big(n), grp(n)))
    L.append("| **Kontrprzykład** | **brak** – hipoteza zachodzi dla pierwszych n liczb pierwszych |")
    L.append("| Największa potrzebna głębokość | %d (przy p = %s) |" % (mk, grp(mkp)))
    if rate_lp:
        L.append("| Tempo | %s mln liczb pierwszych/s |" % ("%.1f" % rate_lp).replace(".", ","))
    if nps:
        L.append("| Przyrost | ok. %s kolejnych liczb na dobę |" % sci(nps * 86400))
    L.append("| Względem Odlyzki (1993, do 10¹³) | %s× dalej (n: %s× więcej) |" %
             (("%.1f" % (v / ODLYZKO_BOUND)).replace(".", ","), ("%.1f" % (n / ODLYZKO_N)).replace(".", ",")))
    L.append("")
    reached, ahead = milestones(v)
    if nps and ahead:
        L.append("### Następne progi (przy obecnym tempie)")
        L.append("")
        L.append("| próg | za | około |")
        L.append("|---|---|---|")
        for m in ahead[:3]:
            sec = (m - v) / nps
            L.append("| %s | %s | %s |" % (sci(m, 0).replace(",", "") if m == 10**round(math.log10(m)) else sci(m, 0),
                                           fmt_dur(sec), (now + dt.timedelta(seconds=sec)).strftime("%Y-%m-%d")))
        L.append("")
    # kamienie milowe z historii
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
        L.append("### Osiągnięte progi")
        L.append("")
        L.append(", ".join("%s%s" % (sci(m, 0), (" (" + first_dates[m] + ")") if m in first_dates else "") for m in done))
        L.append("")
    if rows:
        L.append("## Historia (ostatnie 14 raportów)")
        L.append("")
        L.append("| data | sprawdzone do | n | maks. głębokość | mln l.p./s |")
        L.append("|---|---|---|---|---|")
        for r in rows[-14:][::-1]:
            try:
                L.append("| %s | %s | %s | %s | %s |" % (r["data"], sci(int(r["sprawdzone_do"])), pl_big(int(r["n"])),
                                                       r["maks_glebokosc"], r.get("mln_lp_s", "").replace(".", ",")))
            except (KeyError, ValueError):
                continue
        L.append("")
        L.append("Pełna historia: [historia.csv](historia.csv).")
        L.append("")
    L.append("## Jak to działa")
    L.append("")
    L.append("- Sprzęt: Raspberry Pi 5 (4× Cortex-A76, 2,4 GHz), 4 wątki, praca ciągła.")
    L.append("- Program: własny weryfikator w C++ (gilbreath %s) z biblioteką primesieve; "
             "start od granicy sprawdzonej przez A. Odlyzkę w 1993 r. (π(10¹³) = %s, głębokość %d)." % (ver or "?", grp(ODLYZKO_N), ODLYZKO_G))
    L.append("- Program pamięta stan („antyprzekątną” trójkąta różnic do głębokości L = %s) i co kilka minut zapisuje "
             "punkt kontrolny; po przerwie wznawia dokładnie od tego miejsca." % ck.get("depth", "?"))
    L.append("- „Głębokość” K liczby pierwszej to numer ostatniego wiersza, w którym pod nią stoi wartość > 2; "
             "dalej są już tylko 0 i 2, więc wiersze zaczynają się od 1.")
    L.append("")
    L.append("_Raport generowany automatycznie raz na dobę przez `raport.py` na Raspberry Pi._")
    L.append("")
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
    pts, ver = read_log(a.log)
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
    with open(os.path.join(a.repo, "README.md"), "w", encoding="utf-8") as f:
        f.write(build_readme(ck, rows, pts, ver, now))
    print("[%s] raport: do %s, n=%s, maks. glebokosc %s" % (now, ck["verified_to"], ck["prime_count"], ck["max_k"]))
    if a.no_push:
        return 0
    git(a.repo, "add", "README.md", "historia.csv")
    if git(a.repo, "diff", "--cached", "--quiet", check=False).returncode == 0:
        print("brak zmian do wyslania")
        return 0
    git(a.repo, "commit", "-q", "-m", "Raport %s: do %s" % (row["data"], sci(int(ck["verified_to"]))))
    git(a.repo, "push", "-q")
    print("wyslano na GitHub")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:  # cron: komunikat do pliku logu
        print("[%s] BLAD: %s" % (dt.datetime.now().replace(microsecond=0), e), file=sys.stderr)
        sys.exit(1)
