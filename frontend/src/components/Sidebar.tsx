import { NavLink } from 'react-router-dom'
import {
  Squares2X2Icon,
  PlusIcon,
  ChatBubbleLeftRightIcon,
  QueueListIcon,
  ExclamationTriangleIcon,
  ChartBarIcon,
  MapIcon,
  CpuChipIcon,
  ShieldExclamationIcon,
  UserGroupIcon,
  ArrowsRightLeftIcon,
} from '@heroicons/react/24/outline'

const navItems = [
  { to: '/', icon: Squares2X2Icon, label: 'Overview' },
  { to: '/interview', icon: PlusIcon, label: 'New Interview' },
  { to: '/sessions', icon: ChatBubbleLeftRightIcon, label: 'Sessions' },
  { to: '/steps', icon: QueueListIcon, label: 'Process Steps' },
  { to: '/gaps', icon: ExclamationTriangleIcon, label: 'Gap Report' },
  { to: '/coverage', icon: ChartBarIcon, label: 'Coverage' },
  { to: '/maps', icon: MapIcon, label: 'Process Maps' },
  { to: '/risk', icon: ShieldExclamationIcon, label: 'Risk Scores' },
  { to: '/sme-map', icon: UserGroupIcon, label: 'SME Coverage' },
  { to: '/compare', icon: ArrowsRightLeftIcon, label: 'Compare' },
  { to: '/bricks', icon: CpuChipIcon, label: 'Agent Bricks' },
]

export default function Sidebar() {
  return (
    <aside className="fixed left-0 top-0 bottom-0 w-60 bg-surface border-r border-border flex flex-col z-50">
      {/* Logo */}
      <div className="px-5 py-5 border-b border-border">
        <a href="/" className="flex items-center gap-2.5">
          <div className="w-8 h-8 rounded-lg bg-primary/20 flex items-center justify-center">
            <svg className="w-4.5 h-4.5 text-primary" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
              <polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2" />
            </svg>
          </div>
          <span className="text-lg font-bold text-text-primary tracking-tight">ProcessIQ</span>
        </a>
      </div>

      {/* Navigation */}
      <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto">
        {navItems.map(item => (
          <NavLink
            key={item.to}
            to={item.to}
            end={item.to === '/'}
            className={({ isActive }) =>
              `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-all duration-150 ${
                isActive
                  ? 'bg-primary/10 text-primary border-l-[3px] border-primary -ml-px'
                  : 'text-text-secondary hover:text-text-primary hover:bg-surface-elevated'
              }`
            }
          >
            <item.icon className="w-[18px] h-[18px] flex-shrink-0" />
            <span>{item.label}</span>
          </NavLink>
        ))}
      </nav>

      {/* Footer */}
      <div className="px-5 py-4 border-t border-border">
        <p className="text-[11px] text-text-muted">Process Intelligence v3.2</p>
      </div>
    </aside>
  )
}
