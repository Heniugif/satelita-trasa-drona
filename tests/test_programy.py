import sys
from datetime import date, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest
from skyfield.api import load, wgs84

KATALOG = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KATALOG))

from obliczanie_trajektorii import wczytaj_tle, znajdz_przeloty  # noqa: E402
from ustawienie_anten import ustaw_antene  # noqa: E402

TS = load.timescale()
TLE = KATALOG / "tle" / "sonate-2.txt"
WARSZAWA = ZoneInfo("Europe/Warsaw")


def przeloty(dzien, strefa=WARSZAWA, **opcje):
    antena = wgs84.latlon(52.4064, 16.9252, elevation_m=60)
    return znajdz_przeloty(wczytaj_tle(TLE, TS), antena, dzien, strefa, TS, **opcje)


def test_przelot_ma_poczatek_gorowanie_i_koniec():
    for przelot in przeloty(date(2026, 1, 7)):
        assert przelot[0].elewacja == pytest.approx(10, abs=0.05)
        assert przelot[-1].elewacja == pytest.approx(10, abs=0.05)
        szczyt = max(przelot, key=lambda p: p.elewacja)
        assert szczyt.opis == "górowanie"


def test_przelot_przez_polnoc_nie_ginie():
    # Dobieramy strefę czasową tak, żeby północ wypadła w środku znanego przelotu.
    wszystkie = [p for d in (6, 7) for p in przeloty(date(2026, 1, d))]
    pierwszy = next(p for p in wszystkie if p[0].czas.date() == date(2026, 1, 7))
    srodek = pierwszy[len(pierwszy) // 2].czas
    przesuniecie = srodek.utcoffset() - timedelta(hours=srodek.hour, minutes=srodek.minute)
    strefa = timezone(przesuniecie)
    znalezione = przeloty(date(2026, 1, 6), strefa)
    assert znalezione[-1][0].czas.date() == date(2026, 1, 6)
    assert znalezione[-1][-1].czas.date() == date(2026, 1, 7)


def test_uszkodzone_tle_jest_odrzucane(tmp_path):
    plik = tmp_path / "zle.txt"
    plik.write_text(TLE.read_text().replace("97.5340", "97.5341"))
    with pytest.raises(ValueError):
        wczytaj_tle(plik, TS)


@pytest.mark.parametrize(
    "d_lat, d_lon, oczekiwany", [(0.01, 0, 0), (0, 0.01, 90), (-0.01, 0, 180), (0, -0.01, 270)]
)
def test_azymut_z_rx_do_tx(d_lat, d_lon, oczekiwany):
    azymut, elewacja, _ = ustaw_antene(52, 16, 100, 52 + d_lat, 16 + d_lon, 100)
    assert azymut == pytest.approx(oczekiwany)
    assert elewacja == 0


def test_te_same_wspolrzedne_to_blad():
    with pytest.raises(ValueError):
        ustaw_antene(52, 16, 100, 52, 16, 120)
