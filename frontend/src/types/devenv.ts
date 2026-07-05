export type CapabilityStatus = 'available' | 'degraded' | 'unavailable'

export interface ToolInfo {
  status: CapabilityStatus
  version: string | null
  reason: string | null
}

// ── Docker ───────────────────────────────────────────────────────────────────

export interface ContainerInfo {
  id: string
  name: string
  image: string
  status: string
  state: string
}

export interface ImageInfo {
  id: string
  repository: string
  tag: string
  size: string
}

export interface VolumeInfo {
  name: string
  driver: string
}

export interface NetworkInfo {
  id: string
  name: string
  driver: string
}

export interface DockerSnapshot {
  tool: ToolInfo
  containers: ContainerInfo[]
  images: ImageInfo[]
  volumes: VolumeInfo[]
  networks: NetworkInfo[]
  containers_running: number
}

// ── Homebrew ─────────────────────────────────────────────────────────────────

export interface OutdatedPackage {
  name: string
  installed: string
  available: string
}

export interface BrewService {
  name: string
  status: string
}

export interface HomebrewSnapshot {
  tool: ToolInfo
  formulae_count: number
  casks_count: number
  outdated: OutdatedPackage[]
  services: BrewService[]
}

// ── Python ───────────────────────────────────────────────────────────────────

export interface PythonSnapshot {
  tool: ToolInfo
  pyenv: ToolInfo
  uv: ToolInfo
  pip: ToolInfo
  pip_cache_dir: string | null
  uv_cache_dir: string | null
}

// ── Node ─────────────────────────────────────────────────────────────────────

export interface NodeSnapshot {
  tool: ToolInfo
  nvm: ToolInfo
  npm: ToolInfo
  npm_cache_dir: string | null
}

// ── Git ──────────────────────────────────────────────────────────────────────

export interface GitRepoInfo {
  path: string
  name: string
  branch: string | null
  uncommitted_count: number
  ahead: number
  behind: number
  has_remote: boolean
}

export interface GitSnapshot {
  tool: ToolInfo
  repos: GitRepoInfo[]
  scan_paths: string[]
}

// ── Aggregate ────────────────────────────────────────────────────────────────

export interface DevenvSnapshot {
  docker: DockerSnapshot
  homebrew: HomebrewSnapshot
  python: PythonSnapshot
  node: NodeSnapshot
  git: GitSnapshot
}
