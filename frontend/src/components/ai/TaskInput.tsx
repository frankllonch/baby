import { useRef, type KeyboardEvent } from 'react'

interface Props {
  value: string
  onChange: (v: string) => void
  onSubmit: () => void
  disabled: boolean
  placeholder?: string
}

export default function TaskInput({ value, onChange, onSubmit, disabled, placeholder }: Props) {
  const ref = useRef<HTMLTextAreaElement>(null)

  const handleKey = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && (e.metaKey || e.ctrlKey)) {
      e.preventDefault()
      if (!disabled && value.trim()) onSubmit()
    }
  }

  return (
    <div className="relative">
      <div className="absolute top-2.5 left-3 text-baby-dim/60 text-[10px] select-none pointer-events-none">
        &gt;
      </div>
      <textarea
        ref={ref}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        onKeyDown={handleKey}
        disabled={disabled}
        rows={3}
        placeholder={placeholder ?? "Describe a task — the AI will use real tool data to answer..."}
        className={[
          'w-full bg-baby-bg border border-baby-border rounded-sm',
          'pl-7 pr-3 py-2.5 resize-none text-[11px] text-baby-text',
          'placeholder:text-baby-dim/40 focus:outline-none focus:border-baby-dim',
          'transition-colors duration-100 font-mono',
          disabled ? 'opacity-50 cursor-not-allowed' : '',
        ].join(' ')}
      />
      <div className="absolute bottom-2 right-3 text-[8px] text-baby-dim/40 select-none pointer-events-none">
        ⌘↵ to run
      </div>
    </div>
  )
}
