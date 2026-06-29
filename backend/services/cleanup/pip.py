import asyncio
from models.cleanup import CleanupResult


async def run() -> CleanupResult:
    proc = await asyncio.create_subprocess_exec(
        "pip", "cache", "purge",
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout, stderr = await proc.communicate()
    output = (stdout.decode() + stderr.decode()).strip()
    return CleanupResult(
        success=proc.returncode == 0,
        operation="pip cache purge",
        reclaimed_bytes=None,
        message="pip cache purged" if proc.returncode == 0 else "pip cache purge failed",
        output=output,
    )
