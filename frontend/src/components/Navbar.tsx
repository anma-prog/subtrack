import { LayoutDashboard, Bot, PieChart, LogOut } from 'lucide-react'
import { useAuth } from '../store/auth'
import { User } from '../types'

export type AppView = 'subscriptions' | 'ai' | 'analytics'

const ITEMS: Array<{ id: AppView; label: string; hint: string; icon: typeof LayoutDashboard }> = [
  { id: 'subscriptions', label: 'Подписки', hint: 'Список и сроки', icon: LayoutDashboard },
  { id: 'ai', label: 'Алиса', hint: 'Команды словами', icon: Bot },
  { id: 'analytics', label: 'Аналитика', hint: 'Куда уходят деньги', icon: PieChart },
]

export default function Navbar({
  user,
  view,
  onChange,
}: {
  user: User
  view: AppView
  onChange: (view: AppView) => void
}) {
  const { logout } = useAuth()

  return (
    <aside className="md:w-64 md:min-h-screen bg-ink text-paper flex flex-col md:sticky md:top-0">
      <div className="px-5 pt-5 pb-4 flex items-center gap-3">
        <div className="w-9 h-9 rounded-xl bg-clay text-white grid place-items-center font-display font-semibold">
          S
        </div>
        <div>
          <p className="font-display text-xl leading-none">SubTrack</p>
          <p className="text-xs text-white/50 mt-1">учёт подписок</p>
        </div>
      </div>

      <nav className="px-3 pb-3 flex md:flex-col gap-1 overflow-x-auto">
        {ITEMS.map((item) => {
          const Icon = item.icon
          const active = view === item.id
          return (
            <button
              key={item.id}
              onClick={() => onChange(item.id)}
              className={`flex items-center gap-3 rounded-xl px-3 py-2.5 text-left min-w-max md:min-w-0 transition ${
                active ? 'bg-white/10 text-white' : 'text-white/70 hover:bg-white/5 hover:text-white'
              }`}
            >
              <Icon className="w-4 h-4 shrink-0" />
              <span>
                <span className="block text-sm font-semibold">{item.label}</span>
                <span className="hidden md:block text-[11px] text-white/45">{item.hint}</span>
              </span>
            </button>
          )
        })}
      </nav>

      <div className="mt-auto px-4 py-4 border-t border-white/10 flex items-center justify-between gap-3">
        <div className="min-w-0">
          <p className="text-[11px] uppercase tracking-wide text-white/40">Аккаунт</p>
          <p className="text-sm truncate">{user.email}</p>
        </div>
        <button
          onClick={logout}
          className="p-2 rounded-lg text-white/70 hover:bg-white/10 hover:text-white"
          title="Выйти"
        >
          <LogOut className="w-4 h-4" />
        </button>
      </div>
    </aside>
  )
}
