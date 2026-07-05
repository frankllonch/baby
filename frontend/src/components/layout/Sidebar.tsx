import { NavLink } from 'react-router-dom'

const NAV = [
  { path: '/dashboard', label: 'DASHBOARD', glyph: '◈' },
  { path: '/cleanup',   label: 'CLEANUP',   glyph: '◉' },
  { path: '/homebrew',  label: 'HOMEBREW',  glyph: '⬡' },
  { path: '/docker',    label: 'DOCKER',    glyph: '◫' },
  { path: '/health',    label: 'HEALTH',    glyph: '◎' },
]

export default function Sidebar() {
  return (
    <aside className="w-44 flex-shrink-0 bg-baby-surface border-r border-baby-border flex flex-col py-5">
      <div className="px-4 mb-7">
        <div className="text-xs font-medium text-baby-text tracking-[0.2em]">baby</div>
        <div className="text-[9px] text-baby-dim tracking-widest mt-0.5">DEV DASHBOARD</div>
      </div>

      <nav className="flex-1 space-y-0.5 px-2">
        {NAV.map(({ path, label, glyph }) => (
          <NavLink
            key={path}
            to={path}
            className={({ isActive }) =>
              `flex items-center gap-3 px-3 py-2 text-[10px] tracking-widest transition-all duration-150 rounded-sm ${
                isActive
                  ? 'text-baby-accent bg-baby-muted border-l-2 border-white pl-2.5'
                  : 'text-baby-dim hover:text-baby-text hover:bg-baby-muted/50'
              }`
            }
          >
            <span className="text-sm leading-none w-4 text-center">{glyph}</span>
            {label}
          </NavLink>
        ))}
      </nav>

      <div className="px-4 pt-4 border-t border-baby-border">
        <div className="text-[9px] text-baby-dim tracking-widest">v0.1.0</div>
      </div>
    </aside>
  )
}
