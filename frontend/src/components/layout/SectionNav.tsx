const SECTIONS = [
  { id: 'system',      label: 'SYSTEM'   },
  { id: 'history',     label: 'HISTORY'  },
  { id: 'docker',      label: 'DOCKER'   },
  { id: 'homebrew',    label: 'HOMEBREW' },
  { id: 'python',      label: 'PYTHON'   },
  { id: 'node',        label: 'NODE'     },
  { id: 'git',         label: 'GIT'      },
  { id: 'diagnostics', label: 'DIAG'     },
  { id: 'maintenance', label: 'MAINT'    },
  { id: 'ai',         label: 'AI'       },
]

export default function SectionNav() {
  const scrollTo = (id: string) => {
    document
      .getElementById(id)
      ?.scrollIntoView({ behavior: 'smooth', block: 'start' })
  }

  return (
    <div className="flex-shrink-0 border-b border-baby-border bg-baby-surface/90 backdrop-blur-sm">
      <div className="flex items-center gap-0.5 px-4 py-1.5 overflow-x-auto">
        {SECTIONS.map(({ id, label }) => (
          <button
            key={id}
            onClick={() => scrollTo(id)}
            className="text-[9px] tracking-[0.18em] text-baby-dim hover:text-baby-text px-2.5 py-1 hover:bg-baby-muted/60 rounded-sm transition-colors duration-100 flex-shrink-0 cursor-pointer"
          >
            {label}
          </button>
        ))}
      </div>
    </div>
  )
}
