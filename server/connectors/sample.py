import csv
from server import config


def fetch_rows():
    with open(config.ROOT / "data" / "sample_raid_log.csv", newline="", encoding="utf-8") as f:
        return list(csv.reader(f))
