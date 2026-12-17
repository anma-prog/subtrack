import { useState, useEffect, useRef } from 'react'
import { aiAPI, errorText } from '../services/api'
import { Send, Bot } from 'lucide-react'

const EXAMPLES = [
  'привет, помоги с подписками',
  'добавь Кинопоиск',
  'удали кинопоиск',
]

const GREETING =
  'Привет! Я веду подписки в SubTrack: могу добавить, изменить, удалить или показать расходы.'

export default function AIChat() {
  const [messages, setMessages] = useState<Array<{ role: 'user' | 'bot'; text: string }>>([
    { role: 'bot', text: GREETING },
  ])
  const [input, setInput] = useState('')
  const [sending, setSending] = useState(false)
  const endRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    aiAPI.history().then((res) => {
      const items = res.data?.messages
      if (!Array.isArray(items) || items.length === 0) return
      setMessages(
        items.map((item: { role: string; text: string }) => ({
          role: item.role === 'user' ? 'user' : 'bot',
          text: item.text,
        }))
      )
    }).catch(() => {})
  }, [])

  const send = async (text?: string) => {
    const userMsg = (text ?? input).trim()
    if (!userMsg || sending) return
    const history = messages.slice(-12).map((item) => ({
      role: item.role === 'user' ? 'user' : 'assistant',
      text: item.text,
    }))
    setInput('')
    setSending(true)
    setMessages((prev) => [...prev, { role: 'user', text: userMsg }])
    try {
      const res = await aiAPI.message(userMsg, history)
      const reply: string = res.data?.reply || 'Не удалось получить ответ.'
      setMessages((prev) => [...prev, { role: 'bot', text: reply }])
    } catch (err) {
      setMessages((prev) => [...prev, { role: 'bot', text: errorText(err) }])
    } finally {
      setSending(false)
    }
  }

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, sending])

  return (
    <div className="bg-card rounded-3xl border border-line shadow-card flex flex-col h-[min(680px,calc(100vh-11rem))]">
      <div className="px-5 py-4 border-b border-line flex items-center gap-3">
        <div className="w-9 h-9 rounded-full bg-pine-soft text-pine grid place-items-center">
          <Bot className="w-4 h-4" />
        </div>
        <div>
          <h3 className="font-semibold">Алиса</h3>
          <p className="text-xs text-ink-faint">Помнит диалог и добирает недостающие данные</p>
        </div>
      </div>
      <div className="flex-1 overflow-y-auto p-5 space-y-3">
        {messages.map((m, i) => (
          <div key={i} className={`flex ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}>
            <div
              className={`px-4 py-3 rounded-2xl max-w-[85%] whitespace-pre-wrap text-sm leading-relaxed ${
                m.role === 'user' ? 'bg-ink text-paper rounded-br-md' : 'bg-paper text-ink rounded-bl-md'
              }`}
            >
              {m.text}
            </div>
          </div>
        ))}
        {sending && <div className="text-sm text-ink-faint">Алиса печатает…</div>}
        <div ref={endRef} />
      </div>
      <div className="p-4 border-t border-line">
        <div className="flex flex-wrap gap-2 mb-3">
          {EXAMPLES.map((example) => (
            <button
              key={example}
              type="button"
              onClick={() => send(example)}
              disabled={sending}
              className="text-xs px-3 py-1.5 rounded-full bg-paper text-ink-soft hover:text-ink disabled:opacity-50"
            >
              {example}
            </button>
          ))}
        </div>
        <form
          onSubmit={(e) => {
            e.preventDefault()
            send()
          }}
          className="flex gap-2"
        >
          <input
            className="flex-1 bg-paper border border-line rounded-xl px-4 py-2.5 outline-none focus:ring-2 focus:ring-pine/30"
            placeholder="Напишите, что сделать с подпиской"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            disabled={sending}
          />
          <button
            type="submit"
            disabled={sending}
            className="bg-pine text-white px-4 rounded-xl disabled:opacity-50 hover:bg-pine-dark"
          >
            <Send className="w-4 h-4" />
          </button>
        </form>
      </div>
    </div>
  )
}
