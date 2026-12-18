"""Wyznacza przeloty satelity nad wybranym miejscem na podstawie pliku TLE.

Przykład:
    python obliczanie_trajektorii.py --tle tle/sonate-2.txt --data 2026-01-07 --lat 52.236966 --lon 16.245605 --alt 92
"""

import argparse
import csv
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from skyfield.api import EarthSatellite, load, wgs84

WSCHOD, GOROWANIE, ZACHOD = 0, 1, 2  # typy zdarzeń zwracane przez find_events
MAKS_WIEK_TLE_DNI = 7


@dataclass
class Punkt:
    czas: datetime
    azymut: float  # stopnie
    elewacja: float  # stopnie
    dystans_km: float
    opis: str = ""


def suma_kontrolna_ok(linia):
    """Ostatnia cyfra linii TLE to suma cyfr modulo 10, gdzie minus liczy się jako 1."""
    suma = sum(int(z) if z.isdigit() else z == "-" for z in linia[:68])
    return len(linia) == 69 and linia[68] == str(suma % 10)


def wczytaj_tle(sciezka, ts):
    """Wczytuje plik TLE: dwie linie danych, opcjonalnie poprzedzone nazwą satelity."""
    linie = [l.rstrip() for l in Path(sciezka).read_text(encoding="utf-8-sig").splitlines() if l.strip()]
    if len(linie) not in (2, 3):
        raise ValueError("Plik TLE musi zawierać 2 linie danych i opcjonalnie nazwę satelity.")
    nazwa = linie[0].strip() if len(linie) == 3 else Path(sciezka).stem
    linia1, linia2 = linie[-2:]
    for numer, linia in (("1", linia1), ("2", linia2)):
        if not linia.startswith(numer + " ") or not suma_kontrolna_ok(linia):
            raise ValueError(f"Linia {numer} pliku TLE jest uszkodzona (zły format lub suma kontrolna).")
    return EarthSatellite(linia1, linia2, nazwa, ts)


def znajdz_przeloty(satelita, antena, dzien, strefa, ts, min_elewacja=10.0, krok_s=60):
    """Zwraca listę przelotów, które zaczynają się podanego dnia. Przelot to lista punktów."""
    poczatek = datetime(dzien.year, dzien.month, dzien.day, tzinfo=strefa)
    koniec = poczatek + timedelta(days=1)
    # Zapas po północy, żeby nie zgubić przelotu, który kończy się już następnego dnia.
    t0, t1 = ts.from_datetime(poczatek), ts.from_datetime(koniec + timedelta(hours=12))
    czasy, zdarzenia = satelita.find_events(antena, t0, t1, altitude_degrees=min_elewacja)

    wektor = satelita - antena  # wektor od anteny do satelity

    def punkt(czas_utc, opis=""):
        elewacja, azymut, dystans = wektor.at(ts.from_datetime(czas_utc)).altaz()
        return Punkt(czas_utc.astimezone(strefa), azymut.degrees, elewacja.degrees, dystans.km, opis)

    przeloty, start, gorowania = [], None, []
    for t, zdarzenie in zip(czasy, zdarzenia):
        czas = t.utc_datetime()
        if zdarzenie == WSCHOD:
            start, gorowania = czas, []
        elif zdarzenie == GOROWANIE:
            gorowania.append(czas)
        elif zdarzenie == ZACHOD and start is not None:
            if start < koniec.astimezone(timezone.utc):
                # Słownik łączy punkty co krok_s z punktami charakterystycznymi.
                opisy = {}
                biezacy = start
                while biezacy < czas:
                    opisy[biezacy] = ""
                    biezacy += timedelta(seconds=krok_s)
                opisy.update({g: "górowanie" for g in gorowania})
                opisy[start], opisy[czas] = "start", "koniec"
                przeloty.append([punkt(c, opisy[c]) for c in sorted(opisy)])
            start = None
    return przeloty


def wypisz(przeloty):
    for numer, przelot in enumerate(przeloty, 1):
        maks = max(p.elewacja for p in przelot)
        print(f"\nPrzelot {numer}: {przelot[0].czas:%H:%M:%S} - {przelot[-1].czas:%H:%M:%S}, maks. elewacja {maks:.1f}°")
        print(f"{'GODZINA':<9} | {'AZYMUT':>8} | {'ELEWACJA':>8} | {'DYSTANS':>8} |")
        print("-" * 56)
        for p in przelot:
            print(f"{p.czas:%H:%M:%S}  | {p.azymut:>7.2f}° | {p.elewacja:>7.2f}° | {p.dystans_km:>5.0f} km | {p.opis}")


def zapisz_csv(sciezka, przelot):
    """Zapisuje przelot w formacie polskiego Excela (średnik, przecinek dziesiętny)."""
    with open(sciezka, "w", newline="", encoding="utf-8-sig") as plik:
        pisarz = csv.writer(plik, delimiter=";")
        pisarz.writerow(["Godzina", "Azymut", "Elewacja"])
        for p in przelot:
            pisarz.writerow([f"{p.czas:%H:%M:%S}", *(f"{x:.2f}".replace(".", ",") for x in (p.azymut, p.elewacja))])


def main():
    parser = argparse.ArgumentParser(description="Przeloty satelity nad wybranym miejscem na podstawie TLE.")
    parser.add_argument("--tle", required=True, help="plik TLE satelity")
    parser.add_argument("--data", required=True, type=date.fromisoformat, help="dzień obserwacji, RRRR-MM-DD")
    parser.add_argument("--lat", required=True, type=float, help="szerokość geograficzna anteny [°]")
    parser.add_argument("--lon", required=True, type=float, help="długość geograficzna anteny [°]")
    parser.add_argument("--alt", type=float, default=0.0, help="wysokość anteny [m], domyślnie 0")
    parser.add_argument("--min-elewacja", type=float, default=10.0, help="minimalna elewacja [°], domyślnie 10")
    parser.add_argument("--krok", type=int, default=60, help="odstęp między punktami [s], domyślnie 60")
    parser.add_argument("--strefa", default="Europe/Warsaw", help="strefa czasowa, domyślnie Europe/Warsaw")
    parser.add_argument("--csv", help="zapisz wybrany przelot do pliku CSV")
    parser.add_argument("--przelot", type=int, default=1, help="numer przelotu do zapisu w CSV, domyślnie 1")
    args = parser.parse_args()
    if args.krok <= 0:
        parser.error("--krok musi być większy od zera")

    ts = load.timescale()
    try:
        satelita = wczytaj_tle(args.tle, ts)
    except (OSError, ValueError) as blad:
        parser.error(str(blad))
    antena = wgs84.latlon(args.lat, args.lon, elevation_m=args.alt)

    print(f"Satelita: {satelita.name}, dzień: {args.data}")
    wiek = abs((args.data - satelita.epoch.utc_datetime().date()).days)
    if wiek > MAKS_WIEK_TLE_DNI:
        print(f"UWAGA: TLE i dzień obserwacji dzieli {wiek} dni. Pobierz nowsze dane, wynik może być niedokładny.")

    przeloty = znajdz_przeloty(
        satelita, antena, args.data, ZoneInfo(args.strefa), ts, args.min_elewacja, args.krok
    )
    if not przeloty:
        print(f"Brak przelotów powyżej {args.min_elewacja:g}° w tym dniu.")
        return
    wypisz(przeloty)

    if args.csv:
        if not 1 <= args.przelot <= len(przeloty):
            parser.error(f"--przelot musi być z zakresu 1-{len(przeloty)}")
        zapisz_csv(args.csv, przeloty[args.przelot - 1])
        print(f"\nZapisano przelot {args.przelot} do pliku {args.csv}")


if __name__ == "__main__":
    main()
