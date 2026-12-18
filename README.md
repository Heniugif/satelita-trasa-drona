# Drone route that follows a satellite pass

These tools work out when and where a satellite will pass over a chosen location, then turn that pass into a drone route. Seen from the ground antenna, the drone moves across the sky the same way the satellite does.

The project was part of an engineering thesis at Poznan University of Technology on how resilient a satellite link is to interference. Two people worked on the thesis; both programs and the spreadsheet in this repository are my own part.

![Drone route seen from above](przyklad/trasa.png)

## How it works

1. `obliczanie_trajektorii.py` reads a TLE file (orbital parameters) and calculates the satellite's times, azimuth and elevation for a given place and day.
2. `trasa_drona.xlsx` converts those angles into route points: drone coordinates, altitude and speed.
3. `ustawienie_anten.py` is a helper tool. From the receiver and transmitter positions, it calculates the azimuth and elevation at which to point the receiving antenna.

The program works with any satellite you have a TLE file for. The example in this repository uses SONATE-2 and a ground station in Kąkolewo, Poland.

The program messages and the spreadsheet are in Polish.

**Built with:** Python, Skyfield (SGP4 orbital model), Excel, pytest

## Usage

You need Python 3.12 or newer.

```
pip install -r requirements.txt
python obliczanie_trajektorii.py --tle tle/sonate-2.txt --data 2026-01-07 --lat 52.236966 --lon 16.245605 --alt 92 --przelot 4 --csv przelot.csv
```

| Option | Meaning |
| --- | --- |
| `--tle` | satellite TLE file |
| `--data` | observation day, YYYY-MM-DD |
| `--lat`, `--lon`, `--alt` | antenna position: degrees, degrees, metres |
| `--min-elewacja` | minimum elevation in degrees, 10 by default |
| `--krok` | time between points in seconds, 60 by default |
| `--strefa` | time zone, `Europe/Warsaw` by default |
| `--csv` | save one pass to a CSV file |
| `--przelot` | number of the pass to save, 1 by default |

Part of the output (columns: time, azimuth, elevation, distance; "górowanie" marks the highest point):

```
Przelot 4: 16:08:27 - 16:13:56, maks. elewacja 25.4°
GODZINA   |   AZYMUT | ELEWACJA |  DYSTANS |
--------------------------------------------------------
16:08:27  |  351.30° |   10.00° |  1525 km | start
16:09:27  |  338.86° |   16.37° |  1191 km |
16:10:27  |  317.06° |   23.12° |   955 km |
16:11:12  |  293.84° |   25.44° |   893 km | górowanie
```

Next, open `przelot.csv` and copy the times, azimuths and elevations into the yellow cells in `trasa_drona.xlsx`. Then set the antenna coordinates and height, the straight-line distance between the drone and the antenna, and the drone's minimum speed.

You choose the distance yourself. It limits the flight altitude: the drone never climbs higher than that distance plus the antenna height, even when the satellite passes almost directly overhead.

The spreadsheet marks the segments where the required speed is below the drone's minimum.

## Accuracy

- TLE data goes out of date quickly. The program warns you when it is more than 7 days away from the observation day.
- The drone flies in a straight line between points, so it drifts from the satellite's direction. For a pass with a maximum elevation of 63°, the error reaches 3.9° with points every 60 s and 0.5° with points every 20 s. Use `--krok` to change the interval.
- The spreadsheet assumes flat terrain: drone altitude is measured from the ground at the antenna.

## Tests

```
pip install pytest
python -m pytest
```
