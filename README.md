# Economic and Financial Data Hub

Local Python and Streamlit application for building and updating a historical economic and financial time-series database.

## What it does

- Stores time-series data in SQLite
- Pulls economic indicators from the World Bank Indicators API
- Pulls selected U.S. Treasury time-series from Fiscal Data
- Pulls U.S. macro series from FRED
- Pulls OECD series through the OECD SDMX API
- Pulls ECB series through the ECB Data API
- Pulls market data from Yahoo Finance via `yfinance`
- Supports idempotent updates so the same sync can be run on a schedule
- Exposes a Streamlit UI for browsing, charting, filtering, and refreshing data

## Project structure

- `src/datahub/`: application package
- `config/catalog.toml`: tracked datasets and tickers
- `data/econ_finance.db`: SQLite database created on first sync
- `streamlit_app.py`: Streamlit entry point

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## Initial load

```powershell
$env:PYTHONPATH="src"
python -m datahub.cli sync
```

That command creates the SQLite database and backfills each configured series as far back as the source provides.

## Run the app

```powershell
$env:PYTHONPATH="src"
streamlit run streamlit_app.py
```

## Regular updates

Run the same sync command on a schedule. It is safe to run repeatedly because inserts are upserts.

For daily scheduling without unnecessary reruns, use:

```powershell
$env:PYTHONPATH="src"
python -m datahub.cli sync-daily
```

Windows Task Scheduler example action:

- Program/script: `C:\Users\james\PycharmProjects\DataProject\.venv\Scripts\python.exe`
- Arguments: `-m datahub.cli sync-daily`
- Start in: `C:\Users\james\PycharmProjects\DataProject`

Set `PYTHONPATH=src` in the task environment or switch to editable install later.

Inside Streamlit, the app now exposes a separate Daily Update route at `pages/1_Daily_Update.py`.

## Git helpers

Use the helper script below to stage, commit, and push the current branch in one step:

```powershell
.\scripts\publish.ps1 -Message "Add new macro series"
```

If you omit `-Message`, the script uses a timestamped default commit message.

## Branch workflow

Use feature branches for Codex work instead of committing directly to `main`:

```powershell
.\scripts\start-codex-branch.ps1 -Name "add-credit-dashboard"
```

That creates a branch like `codex/add-credit-dashboard` from `main` and switches to it. A simple workflow is:

1. Start a branch with `.\scripts\start-codex-branch.ps1`.
2. Ask Codex to make changes on that branch.
3. Publish with `.\scripts\publish.ps1 -Message "..."`
4. Open a pull request from the branch into `main`.

## Notes on sources

- World Bank API is open and does not require an API key.
- U.S. Treasury Fiscal Data API is open and does not require an API key.
- FRED requires `FRED_API_KEY` to be present in the environment.
- OECD SDMX API is open and does not require an API key.
- ECB Data API is open and does not require an API key.
- `yfinance` provides broad market history through Yahoo Finance. Review Yahoo's terms before production or commercial use.

## Extend the catalog

Edit `config/catalog.toml` to add more indicators, Treasury datasets, or market tickers. Then rerun:

```powershell
$env:PYTHONPATH="src"
python -m datahub.cli sync
```
