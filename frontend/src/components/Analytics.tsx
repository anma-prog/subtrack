import { useState, useEffect } from 'react'
import { analyticsAPI } from '../services/api'
import { SpendingSummary, MonthlySubscriptionHistory } from '../types'
import {
  PieChart,
  Pie,
  Cell,
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
} from 'recharts'
import { CreditCard, TrendingUp } from 'lucide-react'

const COLORS = ['#1f6b4a', '#c4622d', '#1c1915', '#8d6a3f', '#3d7ea6', '#a33b4a']

function money(amount: number, currency: string) {
  try {
    return new Intl.NumberFormat('ru-RU', {
      style: 'currency',
      currency,
      maximumFractionDigits: 0,
    }).format(amount)
  } catch {
    return `${amount} ${currency}`
  }
}

function ruSubs(count: number) {
  const mod10 = count % 10
  const mod100 = count % 100
  if (mod10 === 1 && mod100 !== 11) return `${count} подписка`
  if (mod10 >= 2 && mod10 <= 4 && (mod100 < 12 || mod100 > 14)) return `${count} подписки`
  return `${count} подписок`
}

const MONTH_NAMES: Record<string, string> = {
  '01': 'Январь', '02': 'Февраль', '03': 'Март', '04': 'Апрель',
  '05': 'Май', '06': 'Июнь', '07': 'Июль', '08': 'Август',
  '09': 'Сентябрь', '10': 'Октябрь', '11': 'Ноябрь', '12': 'Декабрь',
}

export default function Analytics() {
  const [summary, setSummary] = useState<SpendingSummary | null>(null)
  const [history, setHistory] = useState<MonthlySubscriptionHistory[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    Promise.all([analyticsAPI.summary(), analyticsAPI.history()])
      .then(([summaryRes, historyRes]) => {
        setSummary(summaryRes.data)
        setHistory([...historyRes.data].reverse())
      })
      .catch(() => setError('Не удалось загрузить аналитику'))
      .finally(() => setLoading(false))
  }, [])

  if (loading) {
    return (
      <div className="flex items-center gap-3 text-ink-soft">
        <div className="spinner" /> Считаю расходы
      </div>
    )
  }
  if (error || !summary) {
    return <div className="bg-clay-soft text-clay rounded-2xl px-4 py-3">{error || 'Нет данных'}</div>
  }

  const currencies = summary.by_currency?.length
    ? summary.by_currency
    : [{ currency: 'RUB', monthly_total: summary.monthly_total, yearly_total: summary.yearly_total }]
  const headline = currencies.length === 1 ? currencies[0].currency : 'RUB'

  const formatMonth = (month: string) => {
    const [year, monthNum] = month.split('-')
    return `${MONTH_NAMES[monthNum] || monthNum} ${year}`
  }

  return (
    <div className="space-y-5">
      <div className="grid sm:grid-cols-2 gap-4">
        <div className="bg-ink text-paper p-5 rounded-3xl shadow-card">
          <div className="flex items-start justify-between">
            <div>
              <p className="text-sm text-white/60">В месяц, активные</p>
              <p className="font-display text-4xl mt-2">{money(summary.monthly_total, headline)}</p>
              {currencies.length > 1 && (
                <p className="text-xs text-white/50 mt-2">
                  {currencies.map((item) => money(item.monthly_total, item.currency)).join(' · ')}
                </p>
              )}
            </div>
            <CreditCard className="w-6 h-6 text-white/40" />
          </div>
        </div>
        <div className="bg-card p-5 rounded-3xl border border-line shadow-card">
          <div className="flex items-start justify-between">
            <div>
              <p className="text-sm text-ink-soft">За год тем же темпом</p>
              <p className="font-display text-4xl mt-2">{money(summary.yearly_total, headline)}</p>
            </div>
            <TrendingUp className="w-6 h-6 text-ink-faint" />
          </div>
        </div>
      </div>

      <div className="grid lg:grid-cols-2 gap-4">
        <section className="bg-card p-5 rounded-3xl border border-line shadow-card">
          <h3 className="font-display text-2xl mb-4">По категориям</h3>
          {summary.by_category.length === 0 ? (
            <p className="text-ink-soft py-10 text-center">Нет активных подписок</p>
          ) : (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie data={summary.by_category} dataKey="total" nameKey="category" cx="50%" cy="50%" innerRadius={68} outerRadius={96}>
                    {summary.by_category.map((_entry, index) => (
                      <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip formatter={(value: number) => money(value, headline)} />
                </PieChart>
              </ResponsiveContainer>
            </div>
          )}
          <ul className="mt-2 space-y-1">
            {summary.by_category.map((item, index) => (
              <li key={item.category} className="flex items-center justify-between text-sm">
                <span className="flex items-center gap-2 text-ink-soft">
                  <span className="w-2.5 h-2.5 rounded-full" style={{ background: COLORS[index % COLORS.length] }} />
                  {item.category}
                </span>
                <span className="font-medium">{money(item.total, headline)}</span>
              </li>
            ))}
          </ul>
        </section>

        <section className="bg-card p-5 rounded-3xl border border-line shadow-card">
          <h3 className="font-display text-2xl mb-1">По месяцам</h3>
          <p className="text-xs text-ink-faint mb-4">
            {currencies.length > 1 ? 'На графике только рубли, без конвертации' : 'Сумма в валюте подписок'}
          </p>
          {summary.by_month.length === 0 ? (
            <p className="text-ink-soft py-10 text-center">История ещё не накопилась</p>
          ) : (
            <div className="h-72">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={summary.by_month}>
                  <XAxis dataKey="month" tick={{ fontSize: 12 }} />
                  <YAxis tick={{ fontSize: 12 }} />
                  <Tooltip formatter={(value: number) => money(value, headline)} />
                  <Bar dataKey="total" fill="#1f6b4a" radius={[8, 8, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </section>
      </div>

      <section className="bg-card p-5 rounded-3xl border border-line shadow-card">
        <h3 className="font-display text-2xl">Какие подписки были в каждом месяце</h3>
        <div className="mt-4 space-y-3 max-h-[28rem] overflow-y-auto pr-1">
          {history.length === 0 ? (
            <p className="text-center py-8 text-ink-soft">История пуста</p>
          ) : (
            history.map((entry) => (
              <div key={entry.month} className="border border-line rounded-2xl p-3">
                <div className="flex justify-between items-start mb-2">
                  <span className="font-medium">{formatMonth(entry.month)}</span>
                  <span className="text-xs text-ink-faint">{ruSubs(entry.subscriptions.length)}</span>
                </div>
                <div className="space-y-1">
                  {entry.subscriptions.map((sub) => (
                    <div key={`${entry.month}-${sub.id}`} className="flex justify-between items-center text-sm gap-3">
                      <span className={`truncate ${sub.status === 'active' ? 'text-pine' : 'text-clay'}`}>{sub.name}</span>
                      <span className="text-xs text-ink-faint shrink-0">{money(sub.cost, sub.currency)}</span>
                    </div>
                  ))}
                </div>
              </div>
            ))
          )}
        </div>
      </section>
    </div>
  )
}
