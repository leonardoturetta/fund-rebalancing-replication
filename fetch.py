"""Download the prices this study needs into data/."""
from concurrent.futures import ThreadPoolExecutor

from yahoo import fetch

FILES = {"SPY": "SPY", "IEF": "IEF", "ES=F": "ES", "ZN=F": "ZN"}

if __name__ == "__main__":
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(lambda item: fetch(*item), FILES.items()))
