import { useState, useEffect, useMemo } from 'react'
import { subAPI, errorText } from '../services/api'
import { Subscription, SubscriptionFormData } from '../types'
import { Plus, Trash2, Pencil, Clock } from 'lucide-react'
import SubscriptionForm from './SubscriptionForm'

type Tab = 'active' | 'expired' | 'deleted'

const TAB_LABEL: Record<Tab, string> = {
  active: 'Активные',
  expired: 'Просроченные',
  deleted: 'Удалённые',
}

function money(cost: number, currency: string) {
  try {
    return new Intl.NumberFormat('ru-RU', {
      style: 'currency',
      currency,
      maximumFractionDigits: Number.isInteger(cost) ? 0 : 2,
    }).format(cost)
  } catch {
    return `${cost} ${currency}`
  }
}

export default function SubscriptionList() {
  const [subs, setSubs] = useState<Subscription[]>([])
  const [tab, setTab] = useState<Tab>('active')
  const [open, setOpen] = useState(false)
  const [editing, setEditing] = useState<Subscription | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    load()
  }, [])

  const load = async () => {
    setLoading(true)
    setError('')
    try {
      const res = await subAPI.list()
      setSubs(res.data)
    } catch (err) {
      setError(errorText(err))
    } finally {
      setLoading(false)
    }
  }

  const counts = useMemo(() => {
    return {
      active: subs.filter((s) => s.status === 'active').length,
      expired: subs.filter((s) => s.status === 'expired').length,
      deleted: subs.filter((s) => s.status === 'deleted').length,
    }
  }, [subs])

  const visible = subs.filter((s) => s.status === tab)

  const isEndingSoon = (s: Subscription) => {
    if (s.status !== 'active' || !s.end_date) return false
    const diff = new Date(s.end_date).getTime() - Date.now()
    return diff > 0 && diff <= 7 * 24 * 60 * 60 * 1000
  }

  const handleSave = async (data: SubscriptionFormData) => {
    const payload = {
      ...data,
      cost: parseFloat(data.cost.replace(',', '.')) || 0,
      end_date: data.end_date || null,
    }
    try {
      if (editing) await subAPI.update(editing.id, payload)
      else await subAPI.create(payload)
      setOpen(false)
      setEditing(null)
      await load()
    } catch (err) {
      setError(errorText(err))
    }
  }

  const run = async (action: () => Promise<unknown>) => {
    setError('')
    try {
      await action()
      await load()
    } catch (err) {
      setError(errorText(err))
    }
  }

  return (
    <div className="flex flex-col lg:flex-row gap-6">
      <div className="w-full lg:w-64 shrink-0">
        <div className="bg-card rounded-3xl border border-line p-4 shadow-card">
          <h3 className="font-display text-xl mb-3">Статус</h3>
          <div className="space-y-1">
            {(['active', 'expired', 'deleted'] as Tab[]).map((t) => (
              <button
                key={t}
                onClick={() => setTab(t)}
                className={`w-full flex items-center justify-between px-3 py-2.5 rounded-xl text-sm transition ${
                  tab === t ? 'bg-ink text-paper' : 'text-ink-soft hover:bg-paper'
                }`}
              >
                <span>{TAB_LABEL[t]}</span>
                <span className={tab === t ? 'text-white/70' : 'text-ink-faint'}>{counts[t]}</span>
              </button>
            ))}
          </div>
        </div>
      </div>

      <div className="flex-1 min-w-0">
        <div className="flex items-center justify-between gap-3 mb-4">
          <h2 className="font-display text-2xl">{TAB_LABEL[tab]}</h2>
          <button
            onClick={() => {
              setEditing(null)
              setOpen(true)
            }}
            className="flex items-center gap-2 px-4 py-2.5 bg-pine text-white rounded-xl shadow-sm hover:bg-pine-dark transition text-sm font-semibold"
          >
            <Plus className="w-4 h-4" /> Добавить
          </button>
        </div>

        {error && <div className="mb-4 bg-clay-soft text-clay text-sm px-3 py-2 rounded-xl">{error}</div>}

        {loading ? (
          <div className="flex items-center gap-3 text-ink-soft">
            <div className="spinner" /> Загружаю подписки
          </div>
        ) : visible.length === 0 ? (
          <div className="bg-card border border-dashed border-line rounded-3xl py-16 text-center text-ink-soft">
            В этой полке пока пусто
          </div>
        ) : (
          <div className="grid sm:grid-cols-2 xl:grid-cols-3 gap-4">
            {visible.map((s) => (
              <article
                key={s.id}
                className={`bg-card rounded-3xl border border-line p-4 shadow-card flex flex-col ${
                  s.status === 'deleted' ? 'opacity-70' : ''
                }`}
              >
                <div className="flex items-start justify-between gap-3 mb-3">
                  <div>
                    <h3 className="font-display text-xl leading-tight">{s.name}</h3>
                    <p className="text-sm text-ink-soft">{s.service_name}</p>
                  </div>
                  <span className="text-[11px] uppercase tracking-wide px-2 py-1 rounded-full bg-paper text-ink-soft">
                    {s.category || 'Прочее'}
                  </span>
                </div>
                <p className="text-2xl font-semibold">{money(s.cost, s.currency)}</p>
                <p className="text-xs text-ink-faint mt-1 mb-3">
                  {s.billing_cycle === 'monthly' ? 'Каждый месяц' : 'Раз в год'} · с{' '}
                  {new Date(s.start_date).toLocaleDateString('ru-RU')}
                </p>
                {isEndingSoon(s) && (
                  <div className="flex items-center gap-2 mb-3 text-xs text-clay font-medium bg-clay-soft px-2 py-1 rounded-lg">
                    <Clock className="w-3 h-3" /> Закончится в течение недели
                  </div>
                )}
                <div className="flex flex-wrap gap-1.5 mt-auto">
                  <button
                    onClick={() => {
                      setEditing(s)
                      setOpen(true)
                    }}
                    className="inline-flex items-center gap-1 px-2.5 py-1.5 text-xs bg-paper text-ink rounded-lg hover:bg-line/60"
                  >
                    <Pencil className="w-3 h-3" /> Изменить
                  </button>
                  {s.status === 'deleted' ? (
                    <>
                      <button
                        onClick={() => run(() => subAPI.restore(s.id))}
                        className="px-2.5 py-1.5 text-xs bg-pine-soft text-pine rounded-lg"
                      >
                        Вернуть
                      </button>
                      <button
                        onClick={() => {
                          if (confirm('Удалить подписку без восстановления?')) {
                            run(() => subAPI.removePermanent(s.id))
                          }
                        }}
                        className="px-2.5 py-1.5 text-xs bg-clay-soft text-clay rounded-lg"
                      >
                        Удалить навсегда
                      </button>
                    </>
                  ) : (
                    <>
                      <button
                        onClick={() => {
                          if (confirm('Переместить подписку в удалённые?')) run(() => subAPI.remove(s.id))
                        }}
                        className="px-2.5 py-1.5 text-xs bg-paper text-ink rounded-lg"
                        title="В удалённые"
                      >
                        <Trash2 className="w-3 h-3" />
                      </button>
                      {s.status === 'active' && (
                        <button
                          onClick={() => run(() => subAPI.update(s.id, { status: 'expired' }))}
                          className="px-2.5 py-1.5 text-xs bg-clay-soft text-clay rounded-lg"
                        >
                          Просрочена
                        </button>
                      )}
                      {s.status === 'expired' && (
                        <button
                          onClick={() => run(() => subAPI.renew(s.id))}
                          className="px-2.5 py-1.5 text-xs bg-pine-soft text-pine rounded-lg"
                        >
                          Продлить
                        </button>
                      )}
                    </>
                  )}
                </div>
              </article>
            ))}
          </div>
        )}

        <SubscriptionForm open={open} onClose={() => setOpen(false)} onSave={handleSave} initial={editing} />
      </div>
    </div>
  )
}
