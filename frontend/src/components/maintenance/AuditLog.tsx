import { useAuditLog } from '@/hooks/useMaintenance'
import type { AuditRecord } from '@/types/maintenance'

function fmtBytes(b: number): string {
  if (b >= 1_073_741_824) return `${(b / 1_073_741_824).toFixed(2)} GB`
  if (b >= 1_048_576)     return `${(b / 1_048_576).toFixed(1)} MB`
  if (b >= 1_024)         return `${(b / 1_024).toFixed(0)} KB`
  return `${b} B`
}

function fmtTime(iso: string): string {
  try {
    return new Date(iso).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' })
  } catch {
    return iso
  }
}

function AuditRow({ record }: { record: AuditRecord }) {
  const recovered = record.metrics?.recovered_bytes
  return (
    <div className="flex items-center gap-3 py-2 border-b border-baby-border/20 last:border-0 min-w-0">
      <span className="text-[9px] text-baby-dim tabular-nums shrink-0">
        {fmtTime(record.timestamp)}
      </span>
      <span className="text-[10px] text-baby-text truncate flex-1">
        {record.operation}
      </span>
      {recovered != null && recovered > 0 && (
        <span className="text-[9px] text-baby-green tabular-nums shrink-0">
          -{fmtBytes(recovered)}
        </span>
      )}
      <span className={`text-[10px] shrink-0 ${
        record.success === true  ? 'text-baby-green' :
        record.success === false ? 'text-baby-red'   :
        'text-baby-dim'
      }`}>
        {record.success === true ? '✓' : record.success === false ? '✗' : '—'}
      </span>
    </div>
  )
}

interface Props {
  refreshKey: number
}

export default function AuditLog({ refreshKey }: Props) {
  const { records, loading } = useAuditLog(refreshKey)

  if (loading) {
    return (
      <div className="baby-card text-[10px] text-baby-dim tracking-widest animate-pulse">
        LOADING AUDIT LOG...
      </div>
    )
  }

  return (
    <div className="baby-card">
      <div className="baby-label mb-3">OPERATION HISTORY</div>
      {records.length === 0 ? (
        <div className="text-[10px] text-baby-dim tracking-widest text-center py-6">
          NO OPERATIONS YET
        </div>
      ) : (
        <div className="max-h-48 overflow-auto">
          {records.map((r) => (
            <AuditRow key={r.id} record={r} />
          ))}
        </div>
      )}
    </div>
  )
}
