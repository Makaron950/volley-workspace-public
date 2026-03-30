# Changelog Live

## 2026-03-28

### Stabilność
- bezpieczniejsze konwersje skalarów i fallbacki `NaN`
- `safe empty states` w modułach live zamiast tracebacków
- inline render figur `matplotlib`, bez problemu `MediaFileHandler`
- szerokie `except Exception` ograniczone w krytycznej ścieżce live

### Dowodzenie Live
- `Top bar dowodzenia` z alertami i kolorami statusów
- nowe kafelki:
  - `Setter on block`
  - `Opposite on block`
- `Attack Read` liczone tylko dla `Rec. #/+`

### Bench / Live Coach
- przebudowany `Strategic Live Bench`
- `Coach call`
- rotacje od bieżącej
- lepsze KPI i momentum
- presety widoku `Coach / Live / Players / Post-match`

### Serve / Rec.
- `Serve vs Receive` przeniesione wyżej w układzie
- kafelki live z:
  - prędkością zagrywki
  - surowym efektem `Rec.`
  - odbierającym i `% +/#`
- tabela zbiorcza pod kafelkami jest zwijana

### Sideout
- lepsza chronologia i osobne paski `My SO / Opp SO`
- kafelki z:
  - realnym efektem `Rec.`
  - podpisem wystawy typu `K1C3B`
- dodatkowe filtry i krótszy odczyt meczowy

### Atak
- przebudowane kafelki `Skuteczność ataku zawodników – Total`
- `AR` zamiast `K1`
- `Kontra` zamiast `K2`
- `Attack Map`:
  - `Flow start→end`
  - `Heat endZone`
  - `AR vs Kontra`

### Rozgrywający
- arkusz `Volleystation-style`
- `VS SETTER / VS OPPOSITE`
- meta panel po lewej
- baza rozegrania `K1C3B`

### Raporty
- `Raport między setami`
- obciążenie atakiem `Top 3`
- efektywność
- krótszy format do szybkiego briefu

### Architektura
- wydzielone moduły w `vasist_split/`:
  - UI
  - snapshoty live
  - model wymiany
  - serve plan
  - setter base
  - attack read
  - attack map
  - bench
  - loader VSM

### Smoke tests
- smoke runner:
  - [smoke_live.sh](./smoke_live.sh)
  - [ci_local.sh](./ci_local.sh)
  - [Makefile](./Makefile)
- aktualny pakiet smoke:
  - loader VSM
  - model wymiany
  - top bar
  - bench
  - serve vs receive
  - attack map
  - serve plan
  - setter base
