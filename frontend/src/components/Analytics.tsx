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
  Legend,
} from 'recharts'
import { CreditCard, TrendingUp, Calculator, List } from 'lucide-react'

const COLORS = ['#4f46e5', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6', '#06b6d4']

export default function Analytics() {
  const [summary, setSummary] = useState<SpendingSummary | null>(null)
  const [history, setHistory] = useState<MonthlySubscriptionHistory[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    analyticsAPI.summary().then((res) => {
      setSummary(res.data)
    }).catch(() => setSummary(null))
    analyticsAPI.history().then((res) => {
      setHistory(res.data)
    }).catch(() => setHistory([]))
    .finally(() => setLoading(false))
  }, [])

  if (loading) return <div className="text-gray-500">Загрузка аналитики...</div>
  if (!summary) return null

  const MONTH_NAMES: Record<string, string> = {
    '01': 'Январь', '02': 'Февраль', '03': 'Март', '04': 'Апрель',
    '05': 'Май', '06': 'Июнь', '07': 'Июль', '08': 'Август',
    '09': 'Сентябрь', '10': 'Октябрь', '11': 'Ноябрь', '12': 'Декабрь',
  }

  const formatMonth = (month: string) => {
    const [year, monthNum] = month.split('-')
    return `${MONTH_NAMES[monthNum] || monthNum} ${year}`
  }

  return (
    <div className="grid sm:grid-cols-3 gap-6">
      <div className="bg-white p-5 rounded-xl border border-gray-200 shadow-sm">
        <div className="flex items-center justify-between">
          <div>
            <p className="text-sm text-gray-500">В месяц (активные)</p>
            <p className="text-2xl font-bold">{summary.monthly_total} RUB</p>
          </div>
          <CreditCard className="w-8 h-8 text-gray-400" />
        </div>
      </div>
      <div className="bg-white p-5 rounded-xl border border-gray-200 shadow-sm">
        <div className="flex items-center justify-between">
          <div>
            <p className="text-sm text-gray-500">В год</p>
            <p className="text-2xl font-bold">{summary.yearly_total} RUB</p>
          </div>
          <TrendingUp className="w-8 h-8 text-gray-400" />
        </div>
      </div>
      <div className="bg-white p-5 rounded-xl border border-gray-200 shadow-sm">
        <div className="flex items-center justify-between">
          <div>
            <p className="text-sm text-gray-500">Категорий</p>
            <p className="text-2xl font-bold">{summary.by_category.length}</p>
          </div>
          <Calculator className="w-8 h-8 text-gray-400" />
        </div>
      </div>

      <div className="sm:col-span-3 bg-white p-5 rounded-xl border border-gray-200 shadow-sm">
        <h3 className="font-semibold mb-4">Расходы по категориям</h3>
        <div className="h-64">
          <ResponsiveContainer width="100%" height="100%">
            <PieChart>
              <Pie
                data={summary.by_category}
                dataKey="total"
                nameKey="category"
                cx="50%"
                cy="50%"
                innerRadius={80}
                label
              >
                {summary.by_category.map((_entry, index) => (
                  <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                ))}
              </Pie>
              <Tooltip />
              <Legend />
            </PieChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="sm:col-span-3 bg-white p-5 rounded-xl border border-gray-200 shadow-sm">
        <h3 className="font-semibold mb-4">Расходы по месяцам</h3>
        <div className="h-64">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={summary.by_month}>
              <XAxis dataKey="month" />
              <YAxis />
              <Tooltip />
              <Bar dataKey="total" fill="#4f46e5" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Новый раздел: история подписок по месяцам */}
      <div className="sm:col-span-3 bg-white p-5 rounded-xl border border-gray-200 shadow-sm">
        <div className="flex items-center justify-between mb-4">
          <h3 className="font-semibold">
            <List className="w-4 h-4 mr-2" /> История подписок по месяцам
          </h3>
          <p className="text-xs text-gray-500">Какие подписки были активны в каждый месяц</p>
        </div>
        <div className="space-y-3 max-h-96 overflow-y-auto">
          {history.length === 0 ? (
            <div className="text-center py-8 text-gray-500">
              История пуста
            </div>
          ) : (
            history.map((entry) => (
              <div key={entry.month} className="border border-gray-200 rounded-lg p-3">
                <div className="flex justify-between items-start mb-2">
                  <span className="font-medium text-gray-900">{formatMonth(entry.month)}</span>
                  <span className="text-xs text-gray-500">
                    {entry.subscriptions.length} подпис{'а'}{entry.subscriptions.length !== 1 ? 'ок' : ''}
                  </span>
                </div>
                <div className="space-y-1">
                  {entry.subscriptions.map((sub) => (
                    <div key={sub.id} className="flex justify-between items-center text-sm">
                      <span className={`
                        truncate max-w-[70%] 
                        ${sub.status === 'active' ? 'text-green-600' : 'text-red-600'}
                      `}>
                        {sub.name}
                      </span>
                      <span className="text-xs font-mono text-gray-400">
                        {sub.cost} {sub.currency}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  )
}
