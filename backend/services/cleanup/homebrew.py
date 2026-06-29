import re
import asyncio
from models.cleanup import CleanupResult


async def run() -> CleanupResult:
    proc = await asyncio.create_subprocess_exec(
        "brew", "cleanup", "-s",
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout, stderr = await proc.communicate()
    output = stdout.decode() + stderr.decode()
    return CleanupResult(
        success=proc.returncode == 0,
        operation="Homebrew cleanup",
        reclaimed_bytes=_parse_reclaimed(output),
        message="Homebrew cache cleaned" if proc.returncode == 0 else "Homebrew cleanup failed",
        output=output.strip(),
    )


def _parse_reclaimed(output: str) -> int | None:
    for line in output.splitlines():
        if "freed" in line.lower() or "reclaim" in line.lower():
            m = re.search(r"(\d+\.?\d*)\s*(GB|MB|KB)", line, re.IGNORECASE)
            if m:
                val = float(m.group(1))
                multipliers = {"GB": 1_073_741_824, "MB": 1_048_576, "KB": 1_024}
                return int(val * multipliers.get(m.group(2).upper(), 1))
    return None
