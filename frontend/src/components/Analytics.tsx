import { useState, useEffect } from 'react'
import { analyticsAPI } from '../services/api'
import { SpendingSummary } from '../types'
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
import { CreditCard, TrendingUp, Calculator } from 'lucide-react'

const COLORS = ['#4f46e5', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6', '#06b6d4']

export default function Analytics() {
  const [summary, setSummary] = useState<SpendingSummary | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    analyticsAPI.summary().then((res) => {
      setSummary(res.data)
      setLoading(false)
    }).catch(() => setLoading(false))
  }, [])

  if (loading) return <div className="text-gray-500">Загрузка аналитики...</div>
  if (!summary) return null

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
    </div>
  )
}
