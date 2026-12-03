"""Turns raw RAID rows (list of lists, header first) into clean risk dicts."""
from datetime import date, timedelta
from server import config


def _score(v):
    try:
        n = int(float(str(v).strip()))
    except (ValueError, TypeError):
        return None
    return n if 1 <= n <= 5 else None


def _date(v):
    s = str(v or "").strip()
    if not s:
        return ""
    if s.replace(".", "", 1).isdigit() and float(s) > 20000:  # Excel serial date
        return (date(1899, 12, 30) + timedelta(days=int(float(s)))).isoformat()
    return s[:10]


def rows_to_risks(rows):
    if not rows:
        return []
    header = [str(h).strip() for h in rows[0]]
    cols = config.columns()
    idx = {k: header.index(v) if v in header else None for k, v in cols.items()}

    def cell(r, k):
        i = idx[k]
        return str(r[i]).strip() if i is not None and i < len(r) else ""

    risks = []
    for r in rows[1:]:
        impact, prob = _score(cell(r, "impact")), _score(cell(r, "probability"))
        typ = cell(r, "type")
        if impact is None or prob is None or (typ and typ.lower() != "risk"):
            continue  # skip blanks, non-risks, unscored items
        risks.append({
            "id": cell(r, "id"), "description": cell(r, "description"),
            "impact": impact, "probability": prob, "owner": cell(r, "owner"),
            "due": _date(cell(r, "due")), "mitigation": cell(r, "mitigation"),
            "milestone": cell(r, "milestone"), "release": cell(r, "release"),
        })
    return risks
