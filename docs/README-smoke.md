# Smoke Checks

Szybki check po zmianach w live modułach:

## 1. Same smoke testy

```bash
./scripts/smoke_live.sh
```

## 2. Smoke przez `make`

```bash
make smoke-live
make test
```

## 3. Lokalny pakiet przed meczem

To odpala:
- `py_compile` dla `v_asist.py`
- `py_compile` dla `vasist_split/*.py`
- pełny smoke test

```bash
./scripts/ci_local.sh
```

albo:

```bash
make ci-local
```

## Co sprawdzają smoke testy

- loader `play -> row`
- `first SO attack after reception`
- `Attack Read` tylko dla `Rec. #/+`
- `Serve vs Receive` snapshot
- agregacje `Attack Map`
- `Bench` snapshot
- `Interset attack load table`
- `Top command bar snapshot`
- `Serve plan` apply + drift
