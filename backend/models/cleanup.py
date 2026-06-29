from pydantic import BaseModel


class CleanupResult(BaseModel):
    success: bool
    operation: str
    reclaimed_bytes: int | None
    message: str
    output: str
