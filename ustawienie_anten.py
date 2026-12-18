"""Podaje azymut i elewację, na które trzeba skierować antenę odbiorczą (RX), aby celowała w nadajnik (TX).

Używa płaskiego przybliżenia Ziemi, więc nadaje się do odległości rzędu kilku kilometrów.
"""

import math

# Parametry elipsoidy WGS84
PROMIEN_ROWNIKOWY = 6378137.0
E2 = 0.00669437999014


def metry_na_stopien(lat):
    """Długość jednego stopnia szerokości i długości geograficznej [m] na danej szerokości."""
    fi = math.radians(lat)
    w = 1 - E2 * math.sin(fi) ** 2
    na_stopien_lat = math.radians(PROMIEN_ROWNIKOWY * (1 - E2) / w**1.5)
    na_stopien_lon = math.radians(PROMIEN_ROWNIKOWY / math.sqrt(w) * math.cos(fi))
    return na_stopien_lat, na_stopien_lon


def ustaw_antene(rx_lat, rx_lon, rx_alt, tx_lat, tx_lon, tx_alt):
    """Zwraca azymut [°], elewację [°] i odległość [m] z punktu RX do punktu TX."""
    m_lat, m_lon = metry_na_stopien((rx_lat + tx_lat) / 2)
    polnoc = (tx_lat - rx_lat) * m_lat
    wschod = (tx_lon - rx_lon) * m_lon
    gora = tx_alt - rx_alt

    poziomo = math.hypot(polnoc, wschod)
    if poziomo == 0:
        raise ValueError("RX i TX mają te same współrzędne, azymut jest nieokreślony.")

    # Azymut liczy się od północy zgodnie z ruchem wskazówek zegara, stąd kolejność (wschód, północ).
    azymut = math.degrees(math.atan2(wschod, polnoc)) % 360
    elewacja = math.degrees(math.atan2(gora, poziomo))
    return azymut, elewacja, math.hypot(poziomo, gora)


def wczytaj_liczbe(opis, minimum=-math.inf, maksimum=math.inf):
    while True:
        try:
            liczba = float(input(opis).strip().replace(",", "."))
        except ValueError:
            print("Błąd. Podaj liczbę.")
            continue
        if minimum <= liczba <= maksimum:
            return liczba
        print(f"Błąd. Podaj liczbę z zakresu od {minimum:g} do {maksimum:g}.")


def wczytaj_punkt(nazwa):
    print(f"\n{nazwa}")
    return (
        wczytaj_liczbe("Szerokość (lat) [°]: ", -90, 90),
        wczytaj_liczbe("Długość (lon) [°]: ", -180, 180),
        wczytaj_liczbe("Wysokość anteny n.p.m. [m]: "),
    )


def main():
    rx = wczytaj_punkt("ODBIORNIK RX (tę antenę ustawiamy)")
    tx = wczytaj_punkt("NADAJNIK TX (w niego celujemy)")
    try:
        azymut, elewacja, dystans = ustaw_antene(*rx, *tx)
    except ValueError as blad:
        print(f"\nBłąd. {blad}")
        return

    print("\n" + "=" * 30)
    print(f"AZYMUT:    {azymut:.1f}°")
    print(f"ELEWACJA:  {elewacja:.1f}°")
    print(f"DYSTANS:   {dystans:.1f} m")
    print("=" * 30)


if __name__ == "__main__":
    main()
