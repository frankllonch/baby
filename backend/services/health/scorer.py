import psutil
from pathlib import Path


async def compute_health_score() -> dict:
    score = 100
    penalties: list[dict] = []

    score, penalties = _check_disk(score, penalties)
    score, penalties = _check_downloads(score, penalties)
    score, penalties = _check_caches(score, penalties)

    return {
        "score": max(0, score),
        "penalties": penalties,
        "grade": _grade(score),
    }


def _grade(score: int) -> str:
    if score >= 90:
        return "A"
    if score >= 75:
        return "B"
    if score >= 60:
        return "C"
    if score >= 40:
        return "D"
    return "F"


def _dir_size_gb(path: str) -> float:
    p = Path(path).expanduser()
    if not p.exists():
        return 0.0
    try:
        total = sum(f.stat().st_size for f in p.rglob("*") if f.is_file())
        return total / 1_073_741_824
    except Exception:
        return 0.0


def _check_disk(score: int, penalties: list) -> tuple[int, list]:
    pct = psutil.disk_usage("/").percent
    if pct > 95:
        score -= 30
        penalties.append({"reason": "Disk almost full (>95%)", "penalty": 30})
    elif pct > 85:
        score -= 15
        penalties.append({"reason": "Disk over 85% full", "penalty": 15})
    elif pct > 75:
        score -= 5
        penalties.append({"reason": "Disk over 75% full", "penalty": 5})
    return score, penalties


def _check_downloads(score: int, penalties: list) -> tuple[int, list]:
    size = _dir_size_gb("~/Downloads")
    if size > 10:
        penalty = min(20, int(size))
        score -= penalty
        penalties.append({"reason": f"Downloads folder is {size:.1f} GB", "penalty": penalty})
    return score, penalties


def _check_caches(score: int, penalties: list) -> tuple[int, list]:
    total = sum(_dir_size_gb(d) for d in ["~/Library/Caches", "~/.cache"])
    if total > 20:
        penalty = min(25, int(total - 20) + 10)
        score -= penalty
        penalties.append({"reason": f"Caches total {total:.1f} GB", "penalty": penalty})
    return score, penalties
