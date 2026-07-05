import { useCallback, useEffect, useState } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { api } from '@/lib/api'
import type {
  DraftRequest,
  DraftResult,
  MailClassification,
  MailClassifyRequest,
  MailClassifyResponse,
  MailInboxSummary,
  MailLabel,
  MailMessage,
} from '@/types/ai'

// ── Label styling ──────────────────────────────────────────────────────────────

const LABEL_STYLE: Record<MailLabel | string, string> = {
  Important:  'text-baby-red   border-baby-red/30',
  Invoice:    'text-baby-amber border-baby-amber/30',
  Newsletter: 'text-white/40    border-white/15',
  Spam:       'text-white/25    border-white/10',
  Personal:   'text-baby-blue  border-baby-blue/30',
  Work:       'text-baby-green border-baby-green/30',
  Urgent:     'text-baby-red   border-baby-red/50',
  Other:      'text-white/40    border-white/15',
}

// ── Draft Compose ──────────────────────────────────────────────────────────────

function DraftCompose({ onClose }: { onClose: () => void }) {
  const [to, setTo]           = useState('')
  const [subject, setSubject] = useState('')
  const [body, setBody]       = useState('')
  const [result, setResult]   = useState<DraftResult | null>(null)
  const [loading, setLoading] = useState(false)

  const createDraft = async () => {
    if (!to.trim() || !subject.trim() || !body.trim()) return
    setLoading(true)
    try {
      const res = await api.post<DraftResult>('/api/ai/mail/draft', {
        to, subject, body,
      } satisfies DraftRequest)
      setResult(res)
    } finally {
      setLoading(false)
    }
  }

  if (result) {
    return (
      <div className="border border-white/20 rounded-sm p-3 space-y-2">
        <div className={`text-[9px] tracking-widest uppercase ${result.created ? 'text-baby-green' : 'text-baby-red'}`}>
          {result.created ? 'DRAFT CREATED IN MAIL.APP' : 'DRAFT FAILED'}
        </div>
        <p className="text-[9px] text-white/50">{result.note}</p>
        <button onClick={onClose} className="baby-btn">CLOSE</button>
      </div>
    )
  }

  return (
    <div className="border border-white/20 rounded-sm p-3 space-y-2">
      <div className="text-[9px] tracking-widest text-white/40 uppercase mb-2">
        New Draft — opens in Mail.app for review
      </div>
      <input
        value={to}
        onChange={e => setTo(e.target.value)}
        placeholder="To"
        className="w-full bg-black border border-white/20 rounded-sm px-2 py-1.5 text-[10px] text-white placeholder:text-white/25 focus:outline-none focus:border-white/50"
      />
      <input
        value={subject}
        onChange={e => setSubject(e.target.value)}
        placeholder="Subject"
        className="w-full bg-black border border-white/20 rounded-sm px-2 py-1.5 text-[10px] text-white placeholder:text-white/25 focus:outline-none focus:border-white/50"
      />
      <textarea
        value={body}
        onChange={e => setBody(e.target.value)}
        rows={4}
        placeholder="Message body..."
        className="w-full bg-black border border-white/20 rounded-sm px-2 py-1.5 text-[10px] text-white placeholder:text-white/25 focus:outline-none focus:border-white/50 resize-none"
      />
      <div className="flex gap-2">
        <button
          onClick={createDraft}
          disabled={loading || !to.trim() || !subject.trim()}
          className="baby-btn"
        >
          {loading ? 'CREATING...' : 'CREATE DRAFT IN MAIL'}
        </button>
        <button onClick={onClose} className="baby-btn">CANCEL</button>
      </div>
      <p className="text-[8px] text-white/25">
        Draft will open in Mail.app. You must send it manually — baby never sends automatically.
      </p>
    </div>
  )
}

// ── Message row ───────────────────────────────────────────────────────────────

function MsgRow({ m, label }: { m: MailMessage; label?: MailClassification }) {
  return (
    <div className={[
      'flex items-start gap-2 py-1.5 border-b border-white/10 last:border-0',
      !m.is_read ? 'opacity-100' : 'opacity-50',
    ].join(' ')}>
      {/* Unread dot */}
      <span className={`w-1 h-1 rounded-full mt-2 shrink-0 ${!m.is_read ? 'bg-baby-blue' : 'invisible'}`} />

      <div className="flex-1 min-w-0">
        <div className="flex items-center gap-2 flex-wrap">
          <span className="text-[10px] text-white font-medium truncate">{m.subject}</span>
          {label && (
            <span className={`text-[8px] px-1 border rounded-sm tracking-widest shrink-0 ${LABEL_STYLE[label.label] ?? LABEL_STYLE.Other}`}>
              {label.label}
            </span>
          )}
        </div>
        <div className="flex items-center gap-2">
          <span className="text-[9px] text-white/50 truncate">{m.sender}</span>
          {m.mailbox && m.mailbox !== 'inbox' && (
            <span className="text-[8px] text-white/25 shrink-0 border border-white/10 px-1 rounded-sm">{m.mailbox}</span>
          )}
        </div>
        {label?.reason && (
          <div className="text-[8px] text-white/30 truncate">{label.reason}</div>
        )}
      </div>
      <span className="text-[8px] text-white/30 shrink-0">{m.date_received.slice(0, 10)}</span>
    </div>
  )
}

// ── Main component ────────────────────────────────────────────────────────────

interface Props {
  provider?: string
  model?: string
}

export default function MailSummary({ provider = '', model = '' }: Props) {
  const [inbox, setInbox]               = useState<MailInboxSummary | null>(null)
  const [loading, setLoading]           = useState(true)
  const [error, setError]               = useState<string | null>(null)
  const [composing, setComposing]       = useState(false)
  const [classifying, setClassifying]   = useState(false)
  const [classifications, setClassifications] = useState<MailClassification[]>([])
  const [classifyError, setClassifyError]     = useState<string | null>(null)
  const [showAll, setShowAll]           = useState(false)

  const load = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const data = await api.get<MailInboxSummary>('/api/ai/mail/inbox?limit=50')
      setInbox(data)
    } catch (e: any) {
      setError(String(e))
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => { load() }, [load])

  const classify = useCallback(async () => {
    if (!inbox?.messages.length || !model) return
    setClassifying(true)
    setClassifyError(null)
    try {
      const res = await api.post<MailClassifyResponse>('/api/ai/mail/classify', {
        messages: inbox.messages,
        provider,
        model,
      } satisfies MailClassifyRequest)
      setClassifications(res.classifications)
    } catch (e: any) {
      setClassifyError(String(e))
    } finally {
      setClassifying(false)
    }
  }, [inbox, provider, model])

  const labelFor = (id: string) => classifications.find(c => c.message_id === id)
  const canClassify = !!model && !!inbox?.messages.length && !classifying
  const visibleMsgs = inbox ? (showAll ? inbox.messages : inbox.messages.slice(0, 15)) : []

  return (
    <div className="baby-card space-y-3">
      {/* Header */}
      <div className="flex items-center justify-between gap-2 flex-wrap">
        <div className="flex items-center gap-3">
          <span className="baby-label">Mail</span>
          {inbox && inbox.unread > 0 && (
            <span className="text-[9px] text-baby-blue font-medium">{inbox.unread} unread</span>
          )}
          {inbox && inbox.total > 0 && (
            <span className="text-[9px] text-white/30">{inbox.total.toLocaleString()} total</span>
          )}
          {inbox && inbox.mailboxes.length > 0 && (
            <span className="text-[9px] text-white/25">{inbox.mailboxes.join(', ')}</span>
          )}
        </div>
        <div className="flex items-center gap-1.5 flex-wrap">
          {inbox && inbox.messages.length > 0 && (
            <button
              onClick={classify}
              disabled={!canClassify}
              title={!model ? 'Select a model in the AI section first' : ''}
              className="baby-btn"
            >
              {classifying ? 'CLASSIFYING...' : 'CLASSIFY'}
            </button>
          )}
          <button onClick={load} disabled={loading} className="baby-btn">
            {loading ? 'LOADING...' : 'REFRESH'}
          </button>
          <button onClick={() => setComposing(c => !c)} className="baby-btn">
            {composing ? 'CANCEL' : 'DRAFT'}
          </button>
        </div>
      </div>

      {/* Errors */}
      {error && <div className="text-[9px] text-baby-red">{error}</div>}
      {classifyError && <div className="text-[9px] text-baby-red">{classifyError}</div>}

      {/* No model notice */}
      {!model && inbox && inbox.messages.length > 0 && (
        <p className="text-[9px] text-baby-amber/70">
          Select a model below to classify these messages.
        </p>
      )}

      {/* Classification count */}
      {classifications.length > 0 && (
        <div className="text-[9px] text-white/40">
          {classifications.length} message{classifications.length !== 1 ? 's' : ''} classified
        </div>
      )}

      {/* Draft compose */}
      <AnimatePresence>
        {composing && (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: 'auto' }}
            exit={{ opacity: 0, height: 0 }}
          >
            <DraftCompose onClose={() => setComposing(false)} />
          </motion.div>
        )}
      </AnimatePresence>

      {/* Loading */}
      {loading && (
        <div className="text-[9px] text-white/30 animate-pulse">Reading Mail accounts...</div>
      )}

      {/* Message list */}
      {!loading && visibleMsgs.length > 0 && (
        <div>
          {visibleMsgs.map(m => (
            <MsgRow key={m.id} m={m} label={labelFor(m.id)} />
          ))}
          {inbox && inbox.messages.length > 15 && (
            <button
              onClick={() => setShowAll(s => !s)}
              className="mt-2 text-[9px] text-white/30 hover:text-white/60 transition-colors"
            >
              {showAll
                ? 'Show fewer'
                : `Show ${inbox.messages.length - 15} more recent messages`}
            </button>
          )}
        </div>
      )}

      {/* Empty state */}
      {!loading && !error && inbox && inbox.messages.length === 0 && !composing && (
        <div className="text-[9px] text-white/30 py-2 text-center">
          {inbox.total > 0
            ? 'Messages found but could not be read — try REFRESH'
            : 'No messages in inbox'}
        </div>
      )}

      {/* Safety notice */}
      <p className="text-[8px] text-white/20">
        Drafts open in Mail.app for review. baby never sends email automatically.
      </p>
    </div>
  )
}
