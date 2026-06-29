import asyncio
from models.cleanup import CleanupResult


async def run() -> CleanupResult:
    proc = await asyncio.create_subprocess_exec(
        "npm", "cache", "clean", "--force",
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout, stderr = await proc.communicate()
    output = (stdout.decode() + stderr.decode()).strip()
    return CleanupResult(
        success=proc.returncode == 0,
        operation="npm cache clean",
        reclaimed_bytes=None,
        message="npm cache cleaned" if proc.returncode == 0 else "npm cache clean failed",
        output=output,
    )
