import { useState, useEffect } from 'react'
import { subAPI } from '../services/api'
import { Subscription, SubscriptionFormData } from '../types'
import { Plus, Trash2, Edit2, Clock } from 'lucide-react'
import SubscriptionForm from './SubscriptionForm'

type Tab = 'active' | 'expired' | 'deleted'

const TAB_LABEL: Record<Tab, string> = {
  active: 'Активные',
  expired: 'Просроченные',
  deleted: 'Удалённые',
}

const TAB_STATUS: Record<Tab, string> = {
  active: 'active',
  expired: 'expired',
  deleted: 'deleted',
}

export default function SubscriptionList() {
  const [subs, setSubs] = useState<Subscription[]>([])
  const [tab, setTab] = useState<Tab>('active')
  const [open, setOpen] = useState(false)
  const [editing, setEditing] = useState<Subscription | null>(null)
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    load()
  }, [tab])

  const load = async () => {
    setLoading(true)
    const res = await subAPI.list(TAB_STATUS[tab])
    setSubs(res.data)
    setLoading(false)
  }

  const isEndingSoon = (s: Subscription) => {
    if (s.status !== 'active' || !s.end_date) return false
    const end = new Date(s.end_date)
    const now = new Date()
    const diff = end.getTime() - now.getTime()
    return diff > 0 && diff <= 7 * 24 * 60 * 60 * 1000
  }

  const handleSave = async (data: SubscriptionFormData) => {
    const payload = {
      ...data,
      cost: parseFloat(data.cost.replace(',', '.')) || 0,
      end_date: data.end_date || null,
    }
    if (editing) {
      await subAPI.update(editing.id, payload)
    } else {
      await subAPI.create(payload)
    }
    setOpen(false)
    setEditing(null)
    load()
  }

  const handleDelete = async (id: number) => {
    if (!confirm('Переместить подписку в удалённые?')) return
    await subAPI.remove(id) // мягкое удаление (статус -> deleted)
    load()
  }

  const handleRestore = async (id: number) => {
    await subAPI.restore(id) // восстановить из удалённых в активные
    load()
  }

  const handleRemovePermanent = async (id: number) => {
    if (!confirm('Полностью удалить подписку без возможности восстановления?')) return
    await subAPI.removePermanent(id) // физическое удаление
    load()
  }

  const handleRenew = async (id: number) => {
    await subAPI.renew(id) // продлить: создаёт новую active с сегодняшней датой, старая остаётся expired
    load()
  }

  const statusMap: Record<string, { label: string; color: string }> = {
    active: { label: 'Активная', color: 'bg-green-100 text-green-700' },
    expired: { label: 'Просроченная', color: 'bg-red-100 text-red-700' },
    deleted: { label: 'Удалённая', color: 'bg-gray-100 text-gray-600' },
  }

  return (
    <div className="flex flex-col lg:flex-row gap-6">
      {/* Левая панель-фильтр (как в почтовом интерфейсе) */}
      <div className="w-full lg:w-72 flex-shrink-0">
        <div className="bg-white rounded-xl border border-gray-200 p-4 shadow-sm">
          <h3 className="font-semibold mb-3">Статус</h3>
          <div className="space-y-2">
            {(['active', 'expired', 'deleted'] as Tab[]).map((t) => (
              <button
                key={t}
                onClick={() => setTab(t)}
                className={`w-full text-left px-3 py-2 rounded-lg text-sm transition ${
                  tab === t
                    ? 'bg-indigo-600 text-white'
                    : 'text-gray-600 hover:bg-gray-50'
                }`}
              >
                {TAB_LABEL[t]}
              </button>
            ))}
          </div>
          <div className="mt-6 pt-4 border-t border-gray-100">
            <p className="text-xs text-gray-500 mb-2">Всего:{' '}
              <span className="font-medium">{subs.length}</span>
            </p>
            <p className="text-xs text-gray-500">
              Активных:{' '}
              <span className="font-medium text-green-600">
                {subs.filter((s) => s.status === 'active').length}
              </span>
            </p>
          </div>
        </div>
      </div>

      {/* Основное содержимое */}
      <div className="flex-1">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-semibold">{TAB_LABEL[tab]}</h2>
          <button
            onClick={() => { setEditing(null); setOpen(true) }}
            className="flex items-center gap-2 px-4 py-2 bg-indigo-600 text-white rounded-lg shadow-sm hover:bg-indigo-700 transition"
          >
            <Plus className="w-4 h-4" /> Добавить подписку
          </button>
        </div>

        {loading ? (
          <div className="text-gray-500">Загрузка...</div>
        ) : subs.length === 0 ? (
          <div className="text-center py-12 text-gray-500">
            Подписок не найдено
          </div>
        ) : (
          <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
            {subs.map((s) => (
              <div
                key={s.id}
                className={`bg-white rounded-xl border p-4 shadow-sm transition ${
                  s.status === 'deleted' ? 'opacity-60' : ''
                }`}
              >
                <div className="flex items-start justify-between mb-2">
                  <h3 className="font-bold text-gray-900">{s.name}</h3>
                  <span className={`px-2 py-1 rounded text-xs font-medium ${statusMap[s.status].color}`}>
                    {statusMap[s.status].label}
                  </span>
                </div>
                <p className="text-sm text-gray-500 mb-2">{s.service_name}</p>
                <div className="text-lg font-semibold mb-1">{s.cost} {s.currency}</div>
                <div className="text-xs text-gray-400 mb-3">
                  {s.billing_cycle === 'monthly' ? 'Ежемесячно' : 'Ежегодно'} ·
                  с {new Date(s.start_date).toLocaleDateString('ru-RU')}
                </div>
                {isEndingSoon(s) && (
                  <div className="flex items-center gap-2 mb-3 text-xs text-yellow-600 font-medium bg-yellow-50 px-2 py-1 rounded">
                    <Clock className="w-3 h-3" /> Завершится скоро
                  </div>
                )}
                <div className="flex flex-wrap gap-1">
                  <button
                    onClick={() => { setEditing(s); setOpen(true) }}
                    className="flex-1 px-2 py-1 text-xs bg-gray-100 text-gray-700 rounded hover:bg-gray-200 transition whitespace-nowrap"
                  >
                    <Edit2 className="w-3 h-3 mr-1" /> Редактировать
                  </button>
                  {s.status === 'deleted' ? (
                    <>
                      <button
                        onClick={() => handleRestore(s.id)}
                        className="px-2 py-1 text-xs bg-green-50 text-green-600 rounded hover:bg-green-100 transition whitespace-nowrap"
                      >
                        Вернуть
                      </button>
                      <button
                        onClick={() => handleRemovePermanent(s.id)}
                        className="px-2 py-1 text-xs bg-red-50 text-red-600 rounded hover:bg-red-100 transition whitespace-nowrap"
                      >
                        Удалить полностью
                      </button>
                    </>
                  ) : (
                    <>
                      <button
                        onClick={() => handleDelete(s.id)}
                        className="px-2 py-1 text-xs bg-gray-100 text-gray-700 rounded hover:bg-gray-200 transition whitespace-nowrap"
                      >
                        <Trash2 className="w-3 h-3" />
                      </button>
                      {s.status === 'active' && (
                        <button
                          onClick={() => handleStatus(s.id, 'expired')}
                          className="px-2 py-1 text-xs bg-red-50 text-red-600 rounded hover:bg-red-100 transition whitespace-nowrap"
                        >
                          Просрочена
                        </button>
                      )}
                      {s.status === 'expired' && (
                        <button
                          onClick={() => handleRenew(s.id)}
                          className="px-2 py-1 text-xs bg-green-50 text-green-600 rounded hover:bg-green-100 transition whitespace-nowrap"
                        >
                          Продлить
                        </button>
                      )}
                    </>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}

        <SubscriptionForm
          open={open}
          onClose={() => setOpen(false)}
          onSave={handleSave}
          initial={editing}
        />
      </div>
    </div>
  )
}

