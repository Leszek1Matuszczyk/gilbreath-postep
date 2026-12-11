# Weryfikacja hipotezy Gilbreatha na Raspberry Pi 5 / Verifying Gilbreath's conjecture on a Raspberry Pi 5

**[Polski](#polski) · [English](#english)**

<a id="polski"></a>

## Stan weryfikacji (po polsku)

Hipoteza Gilbreatha (Proth 1878, Gilbreath 1958): jeśli zapisać kolejne liczby pierwsze, a pod nimi wielokrotnie wartości bezwzględne różnic sąsiednich wyrazów, to każdy wiersz (poza pierwszym) zaczyna się od 1. Nie ma dowodu; sprawdza się ją komputerowo coraz dalej.

### Stan na 2026-12-11 16:59

| | |
|---|---|
| **Sprawdzone wszystkie liczby pierwsze do** | **1,11·10¹⁵** (1 112 900 644 841 653) |
| **Liczba sprawdzonych liczb pierwszych n** | **33,1 biliona** (33 108 237 678 525) |
| **Kontrprzykład** | **brak** – hipoteza zachodzi dla pierwszych n liczb pierwszych |
| Największa potrzebna głębokość | 806 (przy p = 1 002 155 489 836 703) |
| Tempo | 84,0 mln liczb pierwszych/s |
| Przyrost | ok. 2,27·10¹⁴ kolejnych liczb na dobę |
| Względem Odlyzki (1993, do 10¹³) | 111,3× dalej (n: 95,7× więcej) |

#### Następne progi (przy obecnym tempie)

| próg | za | około |
|---|---|---|
| 2·10¹⁵ | ok. 4 dni | 2026-12-15 |
| 5·10¹⁵ | ok. 17 dni | 2026-12-28 |
| 1·10¹⁶ | ok. 39 dni | 2027-01-19 |

#### Osiągnięte progi

2·10¹³, 5·10¹³, 1·10¹⁴, 2·10¹⁴, 5·10¹⁴, 1·10¹⁵ (2026-12-11)

#### Głębokość G(π(10ᵏ)) – ciąg OEIS [A393110](https://oeis.org/A393110)

G(π(x)) to największa głębokość potrzebna dla wszystkich liczb pierwszych do x. Program zapisuje ją dokładnie w chwili przejścia przez każdą potęgę 10.

| x | G(π(x)) | π(x) | źródło |
|---|---|---|---|
| 10² | 5 | 25 | OEIS (wcześniejsze obliczenia) |
| 10³ | 15 | 168 | OEIS (wcześniejsze obliczenia) |
| 10⁴ | 35 | 1 229 | OEIS (wcześniejsze obliczenia) |
| 10⁵ | 65 | 9 592 | OEIS (wcześniejsze obliczenia) |
| 10⁶ | 95 | 78 498 | OEIS (wcześniejsze obliczenia) |
| 10⁷ | 135 | 664 579 | OEIS (wcześniejsze obliczenia) |
| 10⁸ | 175 | 5 761 455 | OEIS (wcześniejsze obliczenia) |
| 10⁹ | 248 | 50 847 534 | OEIS (wcześniejsze obliczenia) |
| 10¹⁰ | 329 | 455 052 511 | OEIS (wcześniejsze obliczenia) |
| 10¹¹ | 417 | 4 118 054 813 | OEIS (wcześniejsze obliczenia) |
| 10¹² | 481 | 37 607 912 018 | OEIS (wcześniejsze obliczenia) |
| 10¹³ | 635 | 346 065 536 839 | OEIS (wcześniejsze obliczenia) |
| 10¹⁴ | 693 | 3 204 941 750 802 | OEIS (wcześniejsze obliczenia) |
| 10¹⁵ | **800** | 29 844 570 422 669 | ten projekt, 2026-12-11 – zgodne z OEIS |

następny: 10¹⁶ – ok. 39 dni (2027-01-19)

#### Historia (ostatnie 14 raportów)

| data | sprawdzone do | n | maks. głębokość | mln l.p./s |
|---|---|---|---|---|
| 2026-12-11 | 1,11·10¹⁵ | 33,1 biliona | 806 | 84,01 |
| 2026-12-09 | 6,57·10¹⁴ | 19,9 biliona | 800 | 88,23 |

Pełna historia: [historia.csv](historia.csv).

#### Jak to działa

- Sprzęt: Raspberry Pi 5 (4× Cortex-A76, 2,4 GHz), 4 wątki, praca ciągła.
- Program: własny weryfikator w C++ (gilbreath 1.6.1) z biblioteką primesieve; start od granicy sprawdzonej przez A. Odlyzkę w 1993 r. (π(10¹³) = 346 065 536 839, głębokość 635).
- Program pamięta stan („antyprzekątną” trójkąta różnic do głębokości L = 1024) i co kilka minut zapisuje punkt kontrolny; po przerwie wznawia dokładnie od tego miejsca.
- „Głębokość” K liczby pierwszej to numer ostatniego wiersza, w którym pod nią stoi wartość > 2; dalej są już tylko 0 i 2, więc wiersze zaczynają się od 1.

---

<a id="english"></a>

## Verification status (in English)

Gilbreath's conjecture (Proth 1878, Gilbreath 1958): write down the primes, then repeatedly the absolute differences of neighbouring terms; every row after the first starts with 1. There is no proof; it is checked by computer ever further.

### Status as of 2026-12-11 16:59

| | |
|---|---|
| **All primes verified up to** | **1.11·10¹⁵** (1,112,900,644,841,653) |
| **Number of primes verified, n** | **33.1 trillion** (33,108,237,678,525) |
| **Counterexample** | **none** – the conjecture holds for the first n primes |
| Largest depth needed | 806 (at p = 1,002,155,489,836,703) |
| Speed | 84.0 million primes/s |
| Progress | about 2.27·10¹⁴ more integers per day |
| Compared with Odlyzko (1993, up to 10¹³) | 111.3× further (n: 95.7× more) |

#### Next milestones (at the current speed)

| milestone | in | around |
|---|---|---|
| 2·10¹⁵ | about 4 days | 2026-12-15 |
| 5·10¹⁵ | about 17 days | 2026-12-28 |
| 1·10¹⁶ | about 39 days | 2027-01-19 |

#### Milestones reached

2·10¹³, 5·10¹³, 1·10¹⁴, 2·10¹⁴, 5·10¹⁴, 1·10¹⁵ (2026-12-11)

#### Depth G(π(10ᵏ)) – OEIS sequence [A393110](https://oeis.org/A393110)

G(π(x)) is the largest depth needed for all primes up to x. The program records it exactly when it passes each power of 10.

| x | G(π(x)) | π(x) | source |
|---|---|---|---|
| 10² | 5 | 25 | OEIS (earlier computations) |
| 10³ | 15 | 168 | OEIS (earlier computations) |
| 10⁴ | 35 | 1,229 | OEIS (earlier computations) |
| 10⁵ | 65 | 9,592 | OEIS (earlier computations) |
| 10⁶ | 95 | 78,498 | OEIS (earlier computations) |
| 10⁷ | 135 | 664,579 | OEIS (earlier computations) |
| 10⁸ | 175 | 5,761,455 | OEIS (earlier computations) |
| 10⁹ | 248 | 50,847,534 | OEIS (earlier computations) |
| 10¹⁰ | 329 | 455,052,511 | OEIS (earlier computations) |
| 10¹¹ | 417 | 4,118,054,813 | OEIS (earlier computations) |
| 10¹² | 481 | 37,607,912,018 | OEIS (earlier computations) |
| 10¹³ | 635 | 346,065,536,839 | OEIS (earlier computations) |
| 10¹⁴ | 693 | 3,204,941,750,802 | OEIS (earlier computations) |
| 10¹⁵ | **800** | 29,844,570,422,669 | this project, 2026-12-11 – agrees with OEIS |

next: 10¹⁶ – about 39 days (2027-01-19)

#### History (last 14 reports)

| date | verified up to | n | max. depth | M primes/s |
|---|---|---|---|---|
| 2026-12-11 | 1.11·10¹⁵ | 33.1 trillion | 806 | 84.01 |
| 2026-12-09 | 6.57·10¹⁴ | 19.9 trillion | 800 | 88.23 |

Full history: [historia.csv](historia.csv).

#### How it works

- Hardware: Raspberry Pi 5 (4× Cortex-A76, 2.4 GHz), 4 threads, running continuously.
- Software: a custom C++ verifier (gilbreath 1.6.1) using the primesieve library; it starts where A. Odlyzko stopped in 1993 (π(10¹³) = 346,065,536,839, depth 635).
- The program keeps the state (the anti-diagonal of the difference triangle up to depth L = 1024) and saves a checkpoint every few minutes; after an interruption it resumes exactly there.
- The depth K of a prime is the last row in which a value > 2 stands below it; further down there are only 0s and 2s, so those rows start with 1.

---

_Raport generowany automatycznie raz na dobę przez `raport.py` na Raspberry Pi. Report generated automatically once a day by `raport.py` on a Raspberry Pi._
