import asyncio
from models.cleanup import CleanupResult


async def run() -> CleanupResult:
    proc = await asyncio.create_subprocess_exec(
        "uv", "cache", "clean",
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout, stderr = await proc.communicate()
    output = (stdout.decode() + stderr.decode()).strip()
    return CleanupResult(
        success=proc.returncode == 0,
        operation="uv cache clean",
        reclaimed_bytes=None,
        message="uv cache cleaned" if proc.returncode == 0 else "uv cache clean failed",
        output=output,
    )
