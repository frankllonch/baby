from __future__ import annotations

from pydantic import BaseModel

from models.common import CapabilityStatus


class ToolInfo(BaseModel):
    status: CapabilityStatus
    version: str | None = None
    reason: str | None = None


# ── Docker ────────────────────────────────────────────────────────────────────

class ContainerInfo(BaseModel):
    id: str
    name: str
    image: str
    status: str
    state: str   # running | exited | paused | ...


class ImageInfo(BaseModel):
    id: str
    repository: str
    tag: str
    size: str    # raw string from docker ("187MB")


class VolumeInfo(BaseModel):
    name: str
    driver: str


class NetworkInfo(BaseModel):
    id: str
    name: str
    driver: str


class DockerSnapshot(BaseModel):
    tool: ToolInfo
    containers: list[ContainerInfo] = []
    images: list[ImageInfo] = []
    volumes: list[VolumeInfo] = []
    networks: list[NetworkInfo] = []
    containers_running: int = 0


# ── Homebrew ──────────────────────────────────────────────────────────────────

class OutdatedPackage(BaseModel):
    name: str
    installed: str
    available: str


class BrewService(BaseModel):
    name: str
    status: str   # started | stopped | error | none


class HomebrewSnapshot(BaseModel):
    tool: ToolInfo
    formulae_count: int = 0
    casks_count: int = 0
    outdated: list[OutdatedPackage] = []
    services: list[BrewService] = []


# ── Python toolchain ─────────────────────────────────────────────────────────

class PythonSnapshot(BaseModel):
    tool: ToolInfo        # system python3
    pyenv: ToolInfo
    uv: ToolInfo
    pip: ToolInfo
    pip_cache_dir: str | None = None
    uv_cache_dir: str | None = None


# ── Node toolchain ────────────────────────────────────────────────────────────

class NodeSnapshot(BaseModel):
    tool: ToolInfo        # system node
    nvm: ToolInfo
    npm: ToolInfo
    npm_cache_dir: str | None = None


# ── Git ───────────────────────────────────────────────────────────────────────

class GitRepoInfo(BaseModel):
    path: str
    name: str
    branch: str | None
    uncommitted_count: int
    ahead: int
    behind: int
    has_remote: bool


class GitSnapshot(BaseModel):
    tool: ToolInfo
    repos: list[GitRepoInfo] = []
    scan_paths: list[str] = []


# ── Aggregate ─────────────────────────────────────────────────────────────────

class DevenvSnapshot(BaseModel):
    docker: DockerSnapshot
    homebrew: HomebrewSnapshot
    python: PythonSnapshot
    node: NodeSnapshot
    git: GitSnapshot
