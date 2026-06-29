import re
import asyncio
from models.cleanup import CleanupResult


async def run() -> CleanupResult:
    proc = await asyncio.create_subprocess_exec(
        "docker", "system", "prune", "-a", "-f",
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout, stderr = await proc.communicate()
    output = stdout.decode() + stderr.decode()
    return CleanupResult(
        success=proc.returncode == 0,
        operation="Docker cleanup",
        reclaimed_bytes=_parse_reclaimed(output),
        message="Docker cleaned" if proc.returncode == 0 else "Docker cleanup failed",
        output=output.strip(),
    )


def _parse_reclaimed(output: str) -> int | None:
    m = re.search(r"Total reclaimed space:\s+(\d+\.?\d*)\s*(GB|MB|KB|B)", output, re.IGNORECASE)
    if m:
        val = float(m.group(1))
        multipliers = {"GB": 1_073_741_824, "MB": 1_048_576, "KB": 1_024, "B": 1}
        return int(val * multipliers.get(m.group(2).upper(), 1))
    return None
