// ── Providers ──────────────────────────────────────────────────────────────

export interface ModelInfo {
  id: string
  name: string
  family: string | null
  size_bytes: number | null
  context_length: number | null
  quantization: string | null
}

export interface ProviderInfo {
  name: string
  available: boolean
  base_url: string
  models: ModelInfo[]
  reason: string | null
}

// ── Tools ──────────────────────────────────────────────────────────────────

export type ToolAvailability = 'available' | 'degraded' | 'unavailable'

export interface ToolStatus {
  name: string
  description: string
  availability: ToolAvailability
  reason: string | null
}

export interface ToolCallRecord {
  tool: string
  input_summary: string
  output_summary: string
  success: boolean
  duration_ms: number
  error: string | null
}

// ── Chat / orchestration ──────────────────────────────────────────────────

export type ToolName =
  | 'system'
  | 'filesystem'
  | 'developer'
  | 'mail'
  | 'calendar'
  | 'browser'
  | 'terminal'

export interface ChatRequest {
  task: string
  tools: ToolName[]
  provider: string
  model: string
}

export interface ChatResponse {
  id: string
  task: string
  tool_calls: ToolCallRecord[]
  provider: string
  model: string
  response: string
  timestamp: string
  duration_ms: number
}

// ── Audit ─────────────────────────────────────────────────────────────────

export interface AIAuditRecord {
  id: string
  timestamp: string
  task: string
  provider: string
  model: string
  tools_used: string[]
  success: boolean
  duration_ms: number
  error: string | null
}

// ── Memory ────────────────────────────────────────────────────────────────

export interface MemoryData {
  preferred_languages: string[]
  projects: string[]
  common_folders: string[]
  favorite_tools: string[]
  working_hours: string
  recent_tasks: string[]
}

// ── Mail ─────────────────────────────────────────────────────────────────

export type MailLabel =
  | 'Important'
  | 'Invoice'
  | 'Newsletter'
  | 'Spam'
  | 'Personal'
  | 'Work'
  | 'Urgent'
  | 'Other'

export interface MailMessage {
  id: string
  subject: string
  sender: string
  date_received: string
  is_read: boolean
  mailbox: string
  snippet: string
}

export interface MailInboxSummary {
  total: number
  unread: number
  messages: MailMessage[]
  mailboxes: string[]
}

export interface MailClassification {
  message_id: string
  subject: string
  label: MailLabel
  reason: string
}

export interface MailClassifyRequest {
  messages: MailMessage[]
  provider: string
  model: string
}

export interface MailClassifyResponse {
  classifications: MailClassification[]
}

export interface DraftRequest {
  to: string
  subject: string
  body: string
  in_reply_to_id?: string
}

export interface DraftResult {
  created: boolean
  draft_id: string | null
  preview: DraftRequest
  note: string
}

// ── Calendar ──────────────────────────────────────────────────────────────

export interface CalendarEvent {
  title: string
  start: string
  end: string | null
  calendar: string
  location: string | null
}

export interface CalendarSummary {
  calendars: string[]
  upcoming: CalendarEvent[]
  availability: ToolAvailability
  reason: string | null
}

// ── Terminal ──────────────────────────────────────────────────────────────

export interface TerminalResult {
  command: string
  dangerous: boolean
  dangerous_reason: string | null
  requires_confirmation: boolean
  output: string | null
  success: boolean | null
}
