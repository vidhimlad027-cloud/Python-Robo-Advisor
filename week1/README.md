# Week 1 Data Loader
- Assets: `^NSEI`, `GOLDBEES.NS`, `DEBT` (7% annual rate, synthetic baseline), and NSE stocks across 5+ sectors.
- Source: `yfinance` daily data (adjusted close); raw files are kept untouched.
- Checks: `load_prices()` and `check_prices()` report missing days, >±20% jumps, bad values, stale runs (5+ days), and duplicate dates.
- Limitations: Survivorship bias from picking current NIFTY 50 members; ETF proxy differs from physical spot/debt.
