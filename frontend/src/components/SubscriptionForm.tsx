import { useState, useEffect } from 'react'
import { Subscription, SubscriptionFormData } from '../types'
import { X } from 'lucide-react'

function toDatetimeLocal(value: string) {
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value.slice(0, 16)
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}T${pad(date.getHours())}:${pad(date.getMinutes())}`
}

const emptyForm = (): SubscriptionFormData => ({
  name: '',
  service_name: '',
  cost: '',
  currency: 'RUB',
  billing_cycle: 'monthly',
  start_date: toDatetimeLocal(new Date().toISOString()),
  end_date: '',
  status: 'active',
  category: 'Прочее',
})

const fieldClass =
  'w-full bg-paper border border-line rounded-xl px-3 py-2 outline-none focus:ring-2 focus:ring-pine/30'

export default function SubscriptionForm({
  open,
  onClose,
  onSave,
  initial,
}: {
  open: boolean
  onClose: () => void
  onSave: (data: SubscriptionFormData) => void
  initial: Subscription | null
}) {
  const [data, setData] = useState<SubscriptionFormData>(emptyForm())
  const [setEndDateManually, setSetEndDateManually] = useState(false)

  useEffect(() => {
    if (!open) return
    if (initial) {
      setData({
        name: initial.name,
        service_name: initial.service_name,
        cost: String(initial.cost ?? ''),
        currency: initial.currency,
        billing_cycle: initial.billing_cycle,
        start_date: initial.start_date
          ? toDatetimeLocal(initial.start_date)
          : toDatetimeLocal(new Date().toISOString()),
        end_date: initial.end_date ? toDatetimeLocal(initial.end_date) : '',
        status: initial.status,
        category: initial.category ?? 'Прочее',
      })
      setSetEndDateManually(!!initial.end_date)
    } else {
      setData(emptyForm())
      setSetEndDateManually(false)
    }
  }, [open, initial])

  if (!open) return null

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-ink/40 p-4" onClick={onClose}>
      <div
        className="bg-card w-full max-w-md rounded-3xl shadow-card p-6 max-h-[90vh] overflow-y-auto"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between mb-5">
          <h3 className="font-display text-2xl">{initial ? 'Редактировать' : 'Новая подписка'}</h3>
          <button onClick={onClose} className="text-ink-faint hover:text-ink" type="button">
            <X className="w-5 h-5" />
          </button>
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault()
            onSave({ ...data, end_date: setEndDateManually ? data.end_date || null : null })
          }}
          className="space-y-4"
        >
          <label className="block">
            <span className="block text-xs font-medium text-ink-soft mb-1">Название</span>
            <input required className={fieldClass} value={data.name} onChange={(e) => setData({ ...data, name: e.target.value })} />
          </label>
          <label className="block">
            <span className="block text-xs font-medium text-ink-soft mb-1">Сервис</span>
            <input required className={fieldClass} value={data.service_name} onChange={(e) => setData({ ...data, service_name: e.target.value })} />
          </label>
          <div className="grid grid-cols-2 gap-3">
            <label className="block">
              <span className="block text-xs font-medium text-ink-soft mb-1">Стоимость</span>
              <input
                required
                type="text"
                inputMode="decimal"
                className={fieldClass}
                value={data.cost}
                onChange={(e) => setData({ ...data, cost: e.target.value.replace(/[^0-9.,]/g, '') })}
              />
            </label>
            <label className="block">
              <span className="block text-xs font-medium text-ink-soft mb-1">Валюта</span>
              <select className={fieldClass} value={data.currency} onChange={(e) => setData({ ...data, currency: e.target.value })}>
                <option>RUB</option>
                <option>USD</option>
                <option>EUR</option>
              </select>
            </label>
          </div>
          <label className="block">
            <span className="block text-xs font-medium text-ink-soft mb-1">Цикл оплаты</span>
            <select
              className={fieldClass}
              value={data.billing_cycle}
              onChange={(e) => setData({ ...data, billing_cycle: e.target.value as SubscriptionFormData['billing_cycle'] })}
            >
              <option value="monthly">Ежемесячно</option>
              <option value="yearly">Ежегодно</option>
            </select>
          </label>
          <label className="block">
            <span className="block text-xs font-medium text-ink-soft mb-1">Дата начала</span>
            <input
              type="datetime-local"
              required
              className={fieldClass}
              value={data.start_date}
              onChange={(e) => setData({ ...data, start_date: e.target.value })}
            />
          </label>
          <label className="flex items-center gap-2 text-sm text-ink-soft">
            <input
              type="checkbox"
              checked={setEndDateManually}
              onChange={(e) => {
                setSetEndDateManually(e.target.checked)
                if (!e.target.checked) setData({ ...data, end_date: '' })
              }}
              className="accent-pine"
            />
            Указать дату окончания
          </label>
          {setEndDateManually && (
            <label className="block">
              <span className="block text-xs font-medium text-ink-soft mb-1">Дата окончания</span>
              <input
                type="datetime-local"
                required
                className={fieldClass}
                value={data.end_date ?? ''}
                onChange={(e) => setData({ ...data, end_date: e.target.value })}
              />
            </label>
          )}
          <label className="block">
            <span className="block text-xs font-medium text-ink-soft mb-1">Категория</span>
            <input className={fieldClass} value={data.category} onChange={(e) => setData({ ...data, category: e.target.value })} />
          </label>
          <label className="block">
            <span className="block text-xs font-medium text-ink-soft mb-1">Статус</span>
            <select
              className={fieldClass}
              value={data.status}
              onChange={(e) => setData({ ...data, status: e.target.value as SubscriptionFormData['status'] })}
            >
              <option value="active">Активная</option>
              <option value="expired">Просроченная</option>
              <option value="deleted">Удалённая</option>
            </select>
          </label>
          <div className="flex gap-3 pt-2">
            <button type="button" onClick={onClose} className="flex-1 py-2.5 rounded-xl border border-line text-ink-soft hover:bg-paper">
              Отмена
            </button>
            <button type="submit" className="flex-1 py-2.5 rounded-xl bg-pine text-white font-semibold hover:bg-pine-dark">
              Сохранить
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}
