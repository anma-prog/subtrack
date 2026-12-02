import { useState } from 'react'
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import { AuthProvider, useAuth } from './store/auth'
import Navbar from './components/Navbar'
import SubscriptionList from './components/SubscriptionList'
import AIChat from './components/AIChat'
import Analytics from './components/Analytics'
import LoginPage from './pages/Login'

function AppWithAuth() {
  const { user } = useAuth()
  const [view, setView] = useState<'subscriptions' | 'ai' | 'analytics'>(
    'subscriptions'
  )


  if (!user) {
    return <Navigate to="/login" replace />
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <Navbar user={user} onLogoutView={() => setView('subscriptions')} />
      <div className="max-w-6xl mx-auto px-4 py-6">
        <div className="flex gap-3 mb-6">
          <button
            onClick={() => setView('subscriptions')}
            className={`px-5 py-2.5 rounded-xl font-medium text-sm transition ${
              view === 'subscriptions'
                ? 'bg-indigo-600 text-white shadow-lg'
                : 'bg-white border border-gray-200 text-gray-700 hover:bg-gray-50'
            }`}
          >
            📋 Подписки
          </button>
          <button
            onClick={() => setView('ai')}
            className={`px-5 py-2.5 rounded-xl font-medium text-sm transition ${
              view === 'ai'
                ? 'bg-indigo-600 text-white shadow-lg'
                : 'bg-white border border-gray-200 text-gray-700 hover:bg-gray-50'
            }`}
          >
            🤖 ИИ (Алиса)
          </button>
          <button
            onClick={() => setView('analytics')}
            className={`px-5 py-2.5 rounded-xl font-medium text-sm transition ${
              view === 'analytics'
                ? 'bg-indigo-600 text-white shadow-lg'
                : 'bg-white border border-gray-200 text-gray-700 hover:bg-gray-50'
            }`}
          >
            📊 Аналитика
          </button>
        </div>

        {view === 'subscriptions' && <SubscriptionList />}
        {view === 'ai' && <AIChat />}
        {view === 'analytics' && <Analytics />}
      </div>
    </div>
  )
}

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route path="*" element={<AppWithAuth />} />
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  )
}
