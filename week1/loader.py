"""Week 1 data loader and checks for Genesis 2.0."""

from pathlib import Path
import pandas as pd


def load_prices(data_dir: str | Path) -> pd.DataFrame:
    raise NotImplementedError("Implement load_prices() in Week 1.")


def check_prices(prices: pd.DataFrame) -> pd.DataFrame:
    raise NotImplementedError("Implement check_prices() in Week 1.")
    
%%writefile week1/loader.py
"""Week 1 data loader and checks for Genesis 2.0."""

from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd


def _normalize_index(idx: pd.Index) -> pd.DatetimeIndex:
    dt = pd.to_datetime(idx, errors="coerce")
    if getattr(dt, "tz", None) is not None:
        dt = dt.tz_localize(None)
    return pd.DatetimeIndex(dt.normalize(), name="Date")


def _build_debt_series(index: pd.DatetimeIndex, annual_rate: float = 0.07, trading_days: int = 252) -> pd.Series:
    if len(index) == 0:
        return pd.Series(dtype="float64", name="DEBT")
    daily_rate = (1.0 + annual_rate) ** (1.0 / trading_days) - 1.0
    values = 100.0 * ((1.0 + daily_rate) ** np.arange(len(index), dtype="float64"))
    return pd.Series(values, index=index, name="DEBT")


def load_prices(data_dir: str | Path, annual_debt_rate: float = 0.07, include_debt: bool = True) -> pd.DataFrame:
    data_path = Path(data_dir)
    csv_files = sorted(data_path.glob("raw_prices_*.csv")) or sorted(data_path.glob("*.csv"))
    if not csv_files:
        raise FileNotFoundError(f"No CSV files found in {data_path}")

    frames: list[pd.DataFrame] = []
    for path in csv_files:
        raw = pd.read_csv(path, header=[0, 1], index_col=0, parse_dates=True)
        if isinstance(raw.columns, pd.MultiIndex):
            level0 = raw.columns.get_level_values(0)
            closes = raw["Close"].copy() if "Close" in level0 else raw.xs(level0[0], axis=1, level=0).copy()
        else:
            closes = raw.copy()
        closes.index = _normalize_index(closes.index)
        closes = closes[~closes.index.isna()].apply(pd.to_numeric, errors="coerce")
        frames.append(closes)

    prices = pd.concat(frames, axis=0).sort_index()
    prices = prices[~prices.index.duplicated(keep="first")]
    if include_debt and "DEBT" not in prices.columns:
        prices["DEBT"] = _build_debt_series(prices.index, annual_rate=annual_debt_rate)
    return prices


def check_prices(prices: pd.DataFrame, jump_threshold: float = 0.20, stale_days: int = 5) -> pd.DataFrame:
    issues: list[dict[str, object]] = []

    for dt in prices.index[prices.index.duplicated(keep="first")]:
        issues.append({"asset": "ALL", "date": dt, "problem": "duplicate_date", "value": None, "action_taken": "flagged"})

    returns = prices.pct_change(fill_method=None)
    for col in prices.columns:
        s = prices[col]
        for dt, val in s[s.isna()].items():
            issues.append({"asset": col, "date": dt, "problem": "missing_price", "value": val, "action_taken": "flagged"})
        for dt, val in s[s.notna() & (s <= 0)].items():
            issues.append({"asset": col, "date": dt, "problem": "non_positive_price", "value": float(val), "action_taken": "flagged"})
        ret = returns[col]
        for dt, val in ret[ret.notna() & (ret.abs() > jump_threshold)].items():
            issues.append({"asset": col, "date": dt, "problem": f"jump_gt_{int(jump_threshold * 100)}pct", "value": round(float(val), 4), "action_taken": "flagged"})
        if col != "DEBT":
            unchanged = (s.diff() == 0) & s.notna()
            run_id = (unchanged != unchanged.shift(fill_value=False)).cumsum()
            for _, grp in s[unchanged].groupby(run_id[unchanged]):
                if len(grp) >= stale_days:
                    issues.append({"asset": col, "date": grp.index[-1], "problem": f"stale_streak_{len(grp)}d", "value": float(grp.iloc[-1]), "action_taken": "flagged"})

    if len(prices.index) > 1:
        missing_bdays = pd.bdate_range(prices.index.min(), prices.index.max()).difference(prices.index)
        for dt in missing_bdays:
            issues.append({"asset": "ALL", "date": dt, "problem": "missing_business_day", "value": None, "action_taken": "flagged"})

    cols = ["asset", "date", "problem", "value", "action_taken"]
    return pd.DataFrame(issues, columns=cols).sort_values(["date", "asset", "problem"]).reset_index(drop=True) if issues else pd.DataFrame(columns=cols)
