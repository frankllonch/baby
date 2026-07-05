import { motion } from 'framer-motion'
import type { ReactNode } from 'react'
import type { CapabilityStatus } from '@/types/devenv'

interface Props {
  id: string
  title: string
  status?: CapabilityStatus
  delay?: number
  isPinned?: boolean
  onPin?: () => void
  children: ReactNode
}

const STATUS_DOT: Record<CapabilityStatus, string> = {
  available:   'bg-baby-green',
  degraded:    'bg-baby-amber',
  unavailable: 'bg-white/20',
}

function PinIcon({ active }: { active: boolean }) {
  return (
    <svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      {active ? (
        /* filled pin = pinned */
        <>
          <line x1="12" y1="17" x2="12" y2="22" />
          <path d="M5 17h14" />
          <path d="M15 5h1a2 2 0 0 1 0 4h-1" />
          <path d="M9 5H8a2 2 0 0 0 0 4h1" />
          <rect x="9" y="2" width="6" height="3" rx="1" />
          <path d="M9 9v6" />
          <path d="M15 9v6" />
        </>
      ) : (
        /* outline = unpinned */
        <>
          <line x1="12" y1="17" x2="12" y2="22" />
          <path d="M5 17h14" />
          <path d="M15 5h1a2 2 0 0 1 0 4h-1" />
          <path d="M9 5H8a2 2 0 0 0 0 4h1" />
          <rect x="9" y="2" width="6" height="3" rx="1" />
          <path d="M9 9v6" />
          <path d="M15 9v6" />
        </>
      )}
    </svg>
  )
}

export default function SectionWrapper({ id, title, status, delay = 0, isPinned, onPin, children }: Props) {
  return (
    <motion.section
      id={id}
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.35, delay, ease: 'easeOut' }}
    >
      {/* Section divider header */}
      <div className="flex items-center gap-3 mb-4">
        <span className="text-[10px] tracking-[0.25em] text-white font-semibold uppercase shrink-0">
          {title}
        </span>
        {status && (
          <span className={`w-1.5 h-1.5 rounded-full shrink-0 ${STATUS_DOT[status]}`} />
        )}
        <div className="flex-1 h-px bg-white/15" />
        {onPin && (
          <button
            onClick={onPin}
            title={isPinned ? 'Unpin section' : 'Pin to top'}
            className={[
              'shrink-0 transition-colors duration-150 cursor-pointer',
              isPinned ? 'text-white' : 'text-white/25 hover:text-white/70',
            ].join(' ')}
          >
            <PinIcon active={!!isPinned} />
          </button>
        )}
      </div>

      {children}
    </motion.section>
  )
}
