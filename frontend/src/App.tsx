import { useState } from 'react'
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import { AuthProvider, useAuth } from './store/auth'
import Navbar, { AppView } from './components/Navbar'
import SubscriptionList from './components/SubscriptionList'
import AIChat from './components/AIChat'
import Analytics from './components/Analytics'
import LoginPage from './pages/Login'

const TITLES: Record<AppView, { title: string; text: string }> = {
  subscriptions: {
    title: 'Подписки',
    text: 'Активные сервисы, сроки и то, что уже пора закрыть.',
  },
  ai: {
    title: 'Алиса',
    text: 'Добавляйте и правьте подписки обычными фразами.',
  },
  analytics: {
    title: 'Аналитика',
    text: 'Месячный ритм расходов и история по периодам.',
  },
}

function AppWithAuth() {
  const { user } = useAuth()
  const [view, setView] = useState<AppView>('subscriptions')

  if (!user) {
    return <Navigate to="/login" replace />
  }

  const heading = TITLES[view]

  return (
    <div className="min-h-screen md:flex">
      <Navbar user={user} view={view} onChange={setView} />
      <main className="flex-1 min-w-0">
        <header className="px-5 md:px-8 pt-6 pb-2">
          <h1 className="font-display text-3xl md:text-4xl text-ink">{heading.title}</h1>
          <p className="text-ink-soft mt-1 max-w-xl">{heading.text}</p>
        </header>
        <div className="px-5 md:px-8 py-5">
          {view === 'subscriptions' && <SubscriptionList />}
          {view === 'ai' && <AIChat />}
          {view === 'analytics' && <Analytics />}
        </div>
      </main>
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
