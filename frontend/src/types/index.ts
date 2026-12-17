export interface Subscription {
  id: number
  user_id: number
  name: string
  service_name: string
  cost: number
  currency: string
  billing_cycle: 'monthly' | 'yearly'
  start_date: string
  end_date: string | null
  status: 'active' | 'expired' | 'deleted'
  category: string | null
  created_at: string
  updated_at: string | null
}

export interface SubscriptionFormData {
  name: string
  service_name: string
  cost: string
  currency: string
  billing_cycle: 'monthly' | 'yearly'
  start_date: string
  end_date: string | null
  status: 'active' | 'expired' | 'deleted'
  category: string
}

export interface User {
  id: number
  email: string
  is_active: boolean
  created_at: string
}

export interface Token {
  access_token: string
  token_type: string
}

export interface AIResponse {
  reply: string
  action: string | null
  action_data: any | null
}

export interface MonthlySpending {
  month: string
  total: number
}

export interface SpendingSummary {
  monthly_total: number
  yearly_total: number
  by_month: MonthlySpending[]
  by_category: Array<{ category: string; total: number }>
  by_currency: Array<{ currency: string; monthly_total: number; yearly_total: number }>
}

export interface SubscriptionHistoryItem {
  id: number
  name: string
  cost: number
  currency: string
  status: string
}

export interface MonthlySubscriptionHistory {
  month: string
  subscriptions: SubscriptionHistoryItem[]
}
