import { useAuth } from '../store/auth'
import { LogOut, Mail } from 'lucide-react'

export default function Navbar({ user }: { user: any }) {
  const { logout } = useAuth()
  return (
    <nav className="bg-white border-b border-gray-200 sticky top-0 z-20">
      <div className="max-w-6xl mx-auto px-4 py-3 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 bg-indigo-600 rounded flex items-center justify-center text-white font-bold">
            ST
          </div>
          <span className="font-bold text-xl tracking-tight">SubTrack</span>
        </div>
        <div className="flex items-center gap-4">
          <div className="hidden md:flex items-center gap-2 text-sm text-gray-600">
            <Mail className="w-4 h-4" />
            {user.email}
          </div>
          <button
            onClick={logout}
            className="flex items-center gap-2 px-3 py-2 text-sm text-gray-600 hover:text-gray-900 hover:bg-gray-100 rounded-lg transition"
          >
            <LogOut className="w-4 h-4" /> Выйти
          </button>
        </div>
      </div>
    </nav>
  )
}
