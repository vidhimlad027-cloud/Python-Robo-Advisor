"""Week 1 data loader and checks for Genesis 2.0."""

from pathlib import Path
import pandas as pd


def load_prices(data_dir: str | Path) -> pd.DataFrame:
    raise NotImplementedError("Implement load_prices() in Week 1.")


def check_prices(prices: pd.DataFrame) -> pd.DataFrame:
    raise NotImplementedError("Implement check_prices() in Week 1.")
