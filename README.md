# Trasa drona odwzorowująca przelot satelity

Narzędzia wyznaczają, kiedy i którędy satelita przeleci nad wybranym miejscem, a potem przeliczają ten przelot na trasę drona. Z punktu widzenia anteny naziemnej dron porusza się wtedy po niebie tak samo jak satelita.

Projekt powstał jako część pracy inżynierskiej na Politechnice Poznańskiej, dotyczącej odporności łącza satelitarnego na zakłócenia. Pracę przygotowały dwie osoby, a oba programy i arkusz z tego repozytorium to moja samodzielna część.

![Trasa drona widziana z góry](przyklad/trasa.png)

## Jak to działa

1. `obliczanie_trajektorii.py` czyta plik TLE (parametry orbity) i liczy godziny, azymut i elewację satelity dla podanego miejsca i dnia.
2. `trasa_drona.xlsx` zamienia te kąty na punkty trasy: współrzędne, wysokość i prędkość drona.
3. `ustawienie_anten.py` to narzędzie pomocnicze. Z pozycji odbiornika i nadajnika liczy azymut i elewację, na które trzeba skierować antenę odbiorczą.

Program działa z dowolnym satelitą, dla którego masz plik TLE. W repozytorium jest przykład dla SONATE-2 i stacji naziemnej w Kąkolewie.

**Technologie:** Python, Skyfield (model orbitalny SGP4), Excel, pytest

## Uruchomienie

Potrzebny jest Python 3.12 lub nowszy.

```
pip install -r requirements.txt
python obliczanie_trajektorii.py --tle tle/sonate-2.txt --data 2026-01-07 --lat 52.236966 --lon 16.245605 --alt 92 --przelot 4 --csv przelot.csv
```

Fragment wyniku:

```
Przelot 4: 16:08:27 - 16:13:56, maks. elewacja 25.4°
GODZINA   |   AZYMUT | ELEWACJA |  DYSTANS |
--------------------------------------------------------
16:08:27  |  351.30° |   10.00° |  1525 km | start
16:09:27  |  338.86° |   16.37° |  1191 km |
16:10:27  |  317.06° |   23.12° |   955 km |
16:11:12  |  293.84° |   25.44° |   893 km | górowanie
```

Następnie otwórz `przelot.csv`, skopiuj godziny, azymuty i elewacje do żółtych pól w `trasa_drona.xlsx` i ustaw parametry: współrzędne i wysokość anteny, odległość drona od anteny w linii prostej oraz minimalną prędkość drona. Odległość drona od anteny dobierasz samodzielnie. Ogranicza ona wysokość lotu: dron nigdy nie wzniesie się wyżej niż ta odległość plus wysokość anteny, nawet gdy satelita przelatuje prawie nad głową.

Arkusz oznaczy odcinki, na których wymagana prędkość jest niższa od minimalnej prędkości drona.

Wszystkie opcje pokazuje `python obliczanie_trajektorii.py --help`.

## Dokładność

- Plik TLE szybko się starzeje. Program ostrzega, gdy od dnia obserwacji dzieli go ponad 7 dni.
- Między punktami dron leci po prostej, więc odchyla się od kierunku na satelitę. Dla przelotu o elewacji 63° to maksymalnie 3,9° przy punktach co 60 s i 0,5° przy punktach co 20 s. Odstęp ustawia opcja `--krok`.
- Arkusz zakłada płaski teren: wysokość drona liczy od ziemi przy antenie.

## Testy

```
pip install pytest
python -m pytest
```
