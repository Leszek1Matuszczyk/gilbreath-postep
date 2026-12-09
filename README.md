# Weryfikacja hipotezy Gilbreatha na Raspberry Pi 5

Hipoteza Gilbreatha (Proth 1878, Gilbreath 1958): jeśli zapisać kolejne liczby pierwsze, a pod nimi wielokrotnie wartości bezwzględne różnic sąsiednich wyrazów, to każdy wiersz (poza pierwszym) zaczyna się od 1. Nie ma dowodu; sprawdza się ją komputerowo coraz dalej.

## Stan na 2026-12-09 19:19

| | |
|---|---|
| **Sprawdzone wszystkie liczby pierwsze do** | **6,55·10¹⁴** (655 098 694 256 605) |
| **Liczba sprawdzonych liczb pierwszych n** | **19,8 biliona** (19 801 356 593 652) |
| **Kontrprzykład** | **brak** – hipoteza zachodzi dla pierwszych n liczb pierwszych |
| Największa potrzebna głębokość | 800 (przy p = 613 247 327 907 691) |
| Tempo | 88,8 mln liczb pierwszych/s |
| Przyrost | ok. 2,55·10¹⁴ kolejnych liczb na dobę |
| Względem Odlyzki (1993, do 10¹³) | 65,5× dalej (n: 57,2× więcej) |

### Następne progi (przy obecnym tempie)

| próg | za | około |
|---|---|---|
| 1·10¹⁵ | ok. 32 godz. | 2026-12-11 |
| 2·10¹⁵ | ok. 5 dni | 2026-12-15 |
| 5·10¹⁵ | ok. 17 dni | 2026-12-26 |

### Osiągnięte progi

2·10¹³, 5·10¹³, 1·10¹⁴, 2·10¹⁴, 5·10¹⁴

## Historia (ostatnie 14 raportów)

| data | sprawdzone do | n | maks. głębokość | mln l.p./s |
|---|---|---|---|---|
| 2026-12-09 | 6,55·10¹⁴ | 19,8 biliona | 800 | 88,77 |

Pełna historia: [historia.csv](historia.csv).

## Jak to działa

- Sprzęt: Raspberry Pi 5 (4× Cortex-A76, 2,4 GHz), 4 wątki, praca ciągła.
- Program: własny weryfikator w C++ (gilbreath 1.4.0) z biblioteką primesieve; start od granicy sprawdzonej przez A. Odlyzkę w 1993 r. (π(10¹³) = 346 065 536 839, głębokość 635).
- Program pamięta stan („antyprzekątną” trójkąta różnic do głębokości L = 1024) i co kilka minut zapisuje punkt kontrolny; po przerwie wznawia dokładnie od tego miejsca.
- „Głębokość” K liczby pierwszej to numer ostatniego wiersza, w którym pod nią stoi wartość > 2; dalej są już tylko 0 i 2, więc wiersze zaczynają się od 1.

_Raport generowany automatycznie raz na dobę przez `raport.py` na Raspberry Pi._
