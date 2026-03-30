# Volleyball Dataset Template

Szablon struktury danych pod MVP do korekty `effect` przyjecia.

Struktura:

- `dataset/matches/M001/video.mp4` - placeholder na pelne wideo meczu
- `dataset/matches/M001/scout_raw.csv` - eksport przed korekta
- `dataset/matches/M001/scout_corrected.csv` - eksport po korekcie
- `dataset/matches/M001/metadata.json` - metadane meczu
- `dataset/clips/M001/R0001_recv.mp4` - placeholder na wyciety klip przyjecia
- `dataset/clips/M001/R0002_recv.mp4` - placeholder na wyciety klip przyjecia
- `dataset/manifests/receptions.parquet` - glowny manifest treningowy

Uwagi:

- Pliki `*.mp4` w tym szablonie sa puste i sluza tylko jako placeholdery.
- `receptions.parquet` ma juz zdefiniowany schemat kolumn, ale nie zawiera rekordow.
- Klasy `effect` sa na razie przykladowe i mozna je pozniej dopasowac do Twojej notacji.

## Pierwszy skrypt

Skrypt `scripts/extract_receptions.py` robi pierwszy praktyczny krok:

- czyta eksport CSV albo TSV z programu scoutingowego,
- czyta bezposrednio plik `VSM` ze Scouty,
- filtruje tylko przyjecia,
- zapisuje kanoniczny `scout_raw.csv`,
- opcjonalnie wycina klipy przyjec z pelnego wideo,
- opcjonalnie buduje albo aktualizuje `receptions.parquet`.

Wazne dla `VSM`:

- skrypt wybiera `time` albo `originalTime` podobnie jak `vsm_clips.py`,
- skrypt probuje wykryc jednostke czasu `ms/cs/ds/s`,
- jesli zna sciezke do wideo z `VSM`, porownuje tez timeline z realna dlugoscia pliku,
- w razie stalego przesuniecia mozna podac `--time-offset-s`.
- domyslnie klipy maja teraz `5 s` lacznie.

Skrypt `scripts/compare_vsm_receptions.py` robi drugi krok:

- porownuje `raw.vsm` i `corrected.vsm` tego samego meczu,
- buduje `scout_corrected.csv`,
- wpisuje `final_effect` oraz `was_corrected` do `receptions.parquet`.

Przyklad bez wycinania klipow:

```bash
python3 scripts/extract_receptions.py \
  --input /sciezka/do/export.csv \
  --output-csv dataset/matches/M001/scout_raw.csv \
  --match-id M001
```

Przyklad z wycinaniem klipow i zapisem manifestu:

```bash
python3 scripts/extract_receptions.py \
  --input /sciezka/do/export.csv \
  --output-csv dataset/matches/M001/scout_raw.csv \
  --match-id M001 \
  --video dataset/matches/M001/video.mp4 \
  --clips-dir dataset/clips/M001 \
  --manifest-parquet dataset/manifests/receptions.parquet \
  --append-manifest
```

Przyklad bezposrednio z pliku `VSM`:

```bash
python3 scripts/extract_receptions.py \
  --input "/sciezka/do/meczu.vsm" \
  --output-csv dataset/matches/PLS_24K_2526_ALU-OLS/scout_raw.csv \
  --match-id PLS_24K_2526_ALU-OLS
```

Przyklad `VSM` z automatycznym pobraniem sciezki do wideo zapisanej w pliku:

```bash
python3 scripts/extract_receptions.py \
  --input "/sciezka/do/meczu.vsm" \
  --output-csv dataset/matches/PLS_24K_2526_ALU-OLS/scout_raw.csv \
  --match-id PLS_24K_2526_ALU-OLS \
  --clips-dir dataset/clips/PLS_24K_2526_ALU-OLS \
  --manifest-parquet dataset/manifests/receptions.parquet \
  --append-manifest
```

Jesli trzeba wymusic kalibracje czasu:

```bash
python3 scripts/extract_receptions.py \
  --input "/sciezka/do/meczu.vsm" \
  --output-csv dataset/matches/MATCH_ID/scout_raw.csv \
  --match-id MATCH_ID \
  --clips-dir dataset/clips/MATCH_ID \
  --manifest-parquet dataset/manifests/receptions.parquet \
  --time-field time \
  --time-unit ds \
  --time-offset-s 0.0
```

Jesli chcesz dluzsze klipy, np. `6 s`, wystarczy:

```bash
python3 scripts/extract_receptions.py \
  --input "/sciezka/do/meczu.vsm" \
  --output-csv dataset/matches/MATCH_ID/scout_raw.csv \
  --match-id MATCH_ID \
  --clips-dir dataset/clips/MATCH_ID \
  --manifest-parquet dataset/manifests/receptions.parquet \
  --clip-total-ms 6000
```

## Workflow raw -> corrected

Od kolejnych meczow warto trzymac dwie wersje pliku:

1. `raw.vsm` - stan przed poprawkami
2. `corrected.vsm` - stan po Twojej korekcie

Krok 1. Zbuduj dane bazowe z `raw.vsm`:

```bash
python3 scripts/extract_receptions.py \
  --input "/sciezka/do/raw.vsm" \
  --output-csv dataset/matches/MATCH_ID/scout_raw.csv \
  --match-id MATCH_ID \
  --clips-dir dataset/clips/MATCH_ID \
  --manifest-parquet dataset/manifests/receptions.parquet \
  --append-manifest
```

Krok 2. Po korekcie porownaj `raw.vsm` i `corrected.vsm`:

```bash
python3 scripts/compare_vsm_receptions.py \
  --raw-vsm "/sciezka/do/raw.vsm" \
  --corrected-vsm "/sciezka/do/corrected.vsm" \
  --output-csv dataset/matches/MATCH_ID/scout_corrected.csv \
  --match-id MATCH_ID \
  --manifest-parquet dataset/manifests/receptions.parquet
```

Efekt:

- `scout_raw.csv` zawiera stan przed korekta,
- `scout_corrected.csv` zawiera finalny `effect`,
- `receptions.parquet` ma jednoczesnie `current_effect`, `final_effect` i `was_corrected`.

Jesli eksport ma inne nazwy kolumn, mozna je nadpisac parametrami, np.:

```bash
python3 scripts/extract_receptions.py \
  --input /sciezka/do/export.tsv \
  --output-csv dataset/matches/M001/scout_raw.csv \
  --event-column skill \
  --time-column contact_ms \
  --end-time-column action_end_ms \
  --effect-column effect \
  --team-column receiving_team \
  --player-column player_number
```
