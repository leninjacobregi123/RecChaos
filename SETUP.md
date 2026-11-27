# Run RecChaos locally

```bash
git clone https://github.com/leninjacobregi123/RecChaos.git
cd RecChaos
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

## 1. Get the data (about 815 MB download)

```bash
python -m recsys.data --category Video_Games --no-meta
```

Builds `data/processed/Video_Games_5core.parquet`. `data/` is gitignored.

## 2. Run the tests

```bash
pytest
```

## 3. Run the Week 1 experiments

```bash
python -m recsys.evaluate --all
```

Fits every model on the training window, tunes on validation and scores the December 2022 test month (dates in [ADR-002](docs/decisions/ADR-002-time-windows.md)). Each run is written to `artifacts/runs/` as JSON.

## 4. Docs site

```bash
pip install -r requirements-docs.txt
mkdocs serve        # http://127.0.0.1:8000
```

Pushing to `main` deploys the site to GitHub Pages via `.github/workflows/docs.yml`.
