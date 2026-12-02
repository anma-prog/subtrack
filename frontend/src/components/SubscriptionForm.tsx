import { useState, useEffect } from 'react'
import { Subscription, SubscriptionFormData } from '../types'
import { X } from 'lucide-react'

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
  const [data, setData] = useState<SubscriptionFormData>({
    name: '',
    service_name: '',
    cost: '',
    currency: 'RUB',
    billing_cycle: 'monthly',
    start_date: new Date().toISOString().slice(0, 16),
    end_date: '',
    status: 'active',
    category: 'Прочее',
  })
  const [setEndDateManually, setSetEndDateManually] = useState(false)

  // Сбрасываем форму при каждом открытии, чтобы подставить данные редактирования
  useEffect(() => {
    if (open && initial) {
      setData({
        name: initial.name,
        service_name: initial.service_name,
        cost: String(initial.cost ?? ''),
        currency: initial.currency,
        billing_cycle: initial.billing_cycle,
        start_date: initial.start_date
          ? new Date(initial.start_date).toISOString().slice(0, 16)
          : new Date().toISOString().slice(0, 16),
        end_date: initial.end_date
          ? new Date(initial.end_date).toISOString().slice(0, 16)
          : '',
        status: initial.status,
        category: initial.category ?? 'Прочее',
      })
      setSetEndDateManually(!!initial.end_date)
    } else if (open && !initial) {
      setData({
        name: '',
        service_name: '',
        cost: '',
        currency: 'RUB',
        billing_cycle: 'monthly',
        start_date: new Date().toISOString().slice(0, 16),
        end_date: '',
        status: 'active',
        category: 'Прочее',
      })
      setSetEndDateManually(false)
    }
  }, [open, initial])

  if (!open) return null

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 backdrop-blur-sm" onClick={onClose}>
      <div className="bg-white w-full max-w-md rounded-2xl shadow-xl p-6 mx-4" onClick={(e) => e.stopPropagation()}>
        <div className="flex items-center justify-between mb-4">
          <h3 className="font-bold text-lg">{initial ? 'Редактировать' : 'Новая подписка'}</h3>
          <button onClick={onClose} className="text-gray-400 hover:text-gray-600">
            <X className="w-5 h-5" />
          </button>
        </div>

        <form onSubmit={(e) => { e.preventDefault(); onSave(data) }} className="space-y-4">
          <div>
            <label className="block text-xs font-medium text-gray-700 mb-1">Название</label>
            <input
              className="w-full border rounded px-3 py-2 focus:ring-2 focus:ring-indigo-500 outline-none"
              value={data.name}
              onChange={(e) => setData({ ...data, name: e.target.value })}
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-gray-700 mb-1">Сервис</label>
            <input
              className="w-full border rounded px-3 py-2 focus:ring-2 focus:ring-indigo-500 outline-none"
              value={data.service_name}
              onChange={(e) => setData({ ...data, service_name: e.target.value })}
            />
          </div>
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-medium text-gray-700 mb-1">Стоимость</label>
              <input
                type="text"
                inputMode="decimal"
                className="w-full border rounded px-3 py-2 focus:ring-2 focus:ring-indigo-500 outline-none"
                value={data.cost}
                onChange={(e) =>
                  setData({
                    ...data,
                    cost: e.target.value.replace(/[^0-9.,]/g, ''),
                  })
                }
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-700 mb-1">Валюта</label>
              <select
                className="w-full border rounded px-3 py-2 focus:ring-2 focus:ring-indigo-500 outline-none"
                value={data.currency}
                onChange={(e) => setData({ ...data, currency: e.target.value })}
              >
                <option>RUB</option>
                <option>USD</option>
                <option>EUR</option>
              </select>
            </div>
          </div>
          <div>
            <label className="block text-xs font-medium text-gray-700 mb-1">Цикл оплаты</label>
            <select
              className="w-full border rounded px-3 py-2 focus:ring-2 focus:ring-indigo-500 outline-none"
              value={data.billing_cycle}
              onChange={(e) => setData({ ...data, billing_cycle: e.target.value })}
            >
              <option value="monthly">Ежемесячно</option>
              <option value="yearly">Ежегодно</option>
            </select>
          </div>
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-medium text-gray-700 mb-1">Дата начала</label>
              <input
                type="datetime-local"
                className="w-full border rounded px-3 py-2 focus:ring-2 focus:ring-indigo-500 outline-none"
                value={data.start_date}
                onChange={(e) => setData({ ...data, start_date: e.target.value })}
              />
            </div>
            <div className="flex items-end">
              <label className="flex items-center gap-2 text-xs font-medium text-gray-700 cursor-pointer">
                <input
                  type="checkbox"
                  checked={setEndDateManually}
                  onChange={(e) => setSetEndDateManually(e.target.checked)}
                  className="rounded text-indigo-600 focus:ring-indigo-500"
                />
                Указать период действия самому
              </label>
            </div>
          </div>
          {setEndDateManually && (
            <div>
              <label className="block text-xs font-medium text-gray-700 mb-1">Дата окончания</label>
              <input
                type="datetime-local"
                className="w-full border rounded px-3 py-2 focus:ring-2 focus:ring-indigo-500 outline-none"
                value={data.end_date}
                onChange={(e) => setData({ ...data, end_date: e.target.value || null })}
              />
            </div>
          )}
          <div>
            <label className="block text-xs font-medium text-gray-700 mb-1">Категория</label>
            <input
              className="w-full border rounded px-3 py-2 focus:ring-2 focus:ring-indigo-500 outline-none"
              value={data.category}
              onChange={(e) => setData({ ...data, category: e.target.value })}
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-gray-700 mb-1">Статус</label>
            <select
              className="w-full border rounded px-3 py-2 focus:ring-2 focus:ring-indigo-500 outline-none"
              value={data.status}
              onChange={(e) => setData({ ...data, status: e.target.value })}
            >
              <option value="active">Активная</option>
              <option value="expired">Истёчная</option>
              <option value="deleted">Удалённая</option>
            </select>
          </div>
          <div className="flex gap-3 pt-4">
            <button type="button" onClick={onClose} className="flex-1 py-2 rounded-lg border border-gray-300 text-gray-700 hover:bg-gray-50 transition">
              Отмена
            </button>
            <button type="submit" className="flex-1 py-2 rounded-lg bg-indigo-600 text-white hover:bg-indigo-700 transition">
              Сохранить
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}

