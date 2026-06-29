import time
import psutil
from models.processes import ProcessInfo

ICON_MAP: dict[str, str] = {
    "docker": "🐳",
    "python": "🐍",
    "python3": "🐍",
    "node": "💚",
    "chrome": "🌐",
    "cursor": "🖱️",
    "code": "💙",
    "claude": "🤖",
    "git": "🔀",
    "postgres": "🐘",
    "mongod": "🍃",
    "redis": "🔴",
    "npm": "📦",
    "yarn": "🧶",
    "pnpm": "📦",
    "nginx": "🟢",
    "uvicorn": "🦄",
    "gunicorn": "🦄",
}


def get_top_processes(limit: int = 20) -> list[ProcessInfo]:
    procs: list[ProcessInfo] = []
    for proc in psutil.process_iter(["pid", "name", "cpu_percent", "memory_info", "status", "username", "create_time"]):
        try:
            info = proc.info
            mem_mb = info["memory_info"].rss / (1024 * 1024) if info["memory_info"] else 0.0
            runtime = time.time() - info["create_time"] if info["create_time"] else None
            name_lower = (info["name"] or "").lower()
            icon = next((v for k, v in ICON_MAP.items() if k in name_lower), None)
            procs.append(ProcessInfo(
                pid=info["pid"],
                name=info["name"] or "",
                cpu_percent=info["cpu_percent"] or 0.0,
                memory_mb=round(mem_mb, 1),
                status=info["status"] or "",
                username=info["username"] or "",
                runtime_seconds=runtime,
                icon=icon,
            ))
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue

    return sorted(procs, key=lambda p: p.cpu_percent, reverse=True)[:limit]
