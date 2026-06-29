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
    <aside className="w-44 flex-shrink-0 bg-forge-surface border-r border-forge-border flex flex-col py-5">
      <div className="px-4 mb-7">
        <div className="text-xs font-medium text-forge-text tracking-[0.2em]">FORGE</div>
        <div className="text-[9px] text-forge-dim tracking-widest mt-0.5">DEV DASHBOARD</div>
      </div>

      <nav className="flex-1 space-y-0.5 px-2">
        {NAV.map(({ path, label, glyph }) => (
          <NavLink
            key={path}
            to={path}
            className={({ isActive }) =>
              `flex items-center gap-3 px-3 py-2 text-[10px] tracking-widest transition-all duration-150 rounded-sm ${
                isActive
                  ? 'text-forge-accent bg-forge-muted border-l-2 border-white pl-2.5'
                  : 'text-forge-dim hover:text-forge-text hover:bg-forge-muted/50'
              }`
            }
          >
            <span className="text-sm leading-none w-4 text-center">{glyph}</span>
            {label}
          </NavLink>
        ))}
      </nav>

      <div className="px-4 pt-4 border-t border-forge-border">
        <div className="text-[9px] text-forge-dim tracking-widest">v0.1.0</div>
      </div>
    </aside>
  )
}
