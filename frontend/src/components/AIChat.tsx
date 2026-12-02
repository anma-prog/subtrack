import { useState, useEffect, useRef } from 'react'
import { aiAPI } from '../services/api'
import { Send, Bot } from 'lucide-react'

export default function AIChat() {
  const [messages, setMessages] = useState<Array<{ role: 'user' | 'bot'; text: string }>>([
    {
      role: 'bot',
      text: 'Привет! Я помощник SubTrack (Алиса). Я могу добавлять, редактировать и удалять ваши подписки, а также давать аналитику по расходам.\n\nПримеры:\n• «добавь подписку Кинопоиск 299 рублей в месяц»\n• «удали подписку Spotify»\n• «на что я трачу впустую?»\n• «сколько я трачу на подписки в месяц?»',
    },
  ])
  const [input, setInput] = useState('')
  const [sending, setSending] = useState(false)
  const endRef = useRef<HTMLDivElement>(null)

  const send = async () => {
    if (!input.trim()) return
    const userMsg = input
    setInput('')
    setSending(true)
    setMessages([...messages, { role: 'user', text: userMsg }])
    try {
      const res = await aiAPI.message(userMsg)
      const reply: string = res.data?.reply || 'Не удалось получить ответ.'
      setMessages((prev) => [...prev, { role: 'bot', text: reply }])
    } catch (e: any) {
      setMessages((prev) => [
        ...prev,
        {
          role: 'bot',
          text: 'Ошибка: ' + (e.response?.data?.detail || e.message || 'неизвестная ошибка'),
        },
      ])
    } finally {
      setSending(false)
    }
  }

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  return (
    <div className="bg-white rounded-xl border border-gray-200 shadow-sm flex flex-col h-[600px]">
      <div className="p-4 border-b border-gray-100 flex items-center gap-2">
        <Bot className="w-5 h-5 text-indigo-600" />
        <h3 className="font-semibold">ИИ-ассистент (Алиса)</h3>
      </div>
      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        {messages.map((m, i) => (
          <div key={i} className={`flex gap-3 ${m.role === 'user' ? 'flex-row-reverse' : ''}`}>
            <div className={`p-3 rounded-xl max-w-[80%] ${
              m.role === 'user' ? 'bg-indigo-600 text-white ml-auto' : 'bg-gray-100 text-gray-900'
            }`}>
              {m.text}
            </div>
          </div>
        ))}
        {sending && (
          <div className="flex gap-3">
            <div className="bg-gray-100 text-gray-900 p-3 rounded-xl animate-pulse">
              Бот печатает…
            </div>
          </div>
        )}
        <div ref={endRef} />
      </div>
      <div className="p-3 border-t border-gray-100 bg-white">
        <form onSubmit={(e) => { e.preventDefault(); send() }} className="flex gap-2">
          <input
            className="flex-1 border rounded-lg px-4 py-2 focus:ring-2 focus:ring-indigo-500 outline-none"
            placeholder="Напишите запрос…"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            disabled={sending}
          />
          <button type="submit" disabled={sending} className="bg-indigo-600 text-white px-4 py-2 rounded-lg disabled:opacity-50 hover:bg-indigo-700 transition">
            <Send className="w-4 h-4" />
          </button>
        </form>
        <p className="text-xs text-gray-500 mt-1">
          Я отвечаю только по функциям приложения: управление подписками и аналитика расходов.
        </p>
      </div>
    </div>
  )
}
