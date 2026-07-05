export type MaintenanceCapabilityStatus = 'available' | 'degraded' | 'unavailable'

export interface MaintenanceCapability {
  action_id: string
  label: string
  tool: string
  status: MaintenanceCapabilityStatus
  reason: string | null
  supports_preview: boolean
  is_destructive: boolean
}

export interface ActionPreview {
  action_id: string
  label: string
  command_display: string
  estimated_space_bytes: number | null
  details: string[]
  warning: string | null
}

export interface CleanupMetrics {
  before_bytes: number | null
  after_bytes: number | null
  recovered_bytes: number | null
}

export interface ExecutionResult {
  success: boolean
  action_id: string
  operation: string
  message: string
  output: string
  metrics: CleanupMetrics
  duration_seconds: number
}

export interface AuditRecord {
  id: string
  timestamp: string
  action_id: string
  operation: string
  confirmed: boolean
  success: boolean | null
  preview_shown: boolean
  metrics: CleanupMetrics | null
  error: string | null
}

export interface HugeFolder {
  path: string
  size_bytes: number
  item_count: number | null
}

export interface HugeFolderScan {
  root_path: string
  results: HugeFolder[]
  total_scanned_bytes: number
  min_size_bytes: number
  scan_duration_seconds: number
}

export interface DuplicateGroup {
  size_bytes: number
  files: string[]
  total_wasted_bytes: number
}

export interface DuplicateScan {
  root_path: string
  groups: DuplicateGroup[]
  total_wasted_bytes: number
  files_scanned: number
  scan_duration_seconds: number
}
