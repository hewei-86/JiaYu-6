import type { Finish, Look, NailDesign } from '../types'

export interface RemoteAuthor {
  id: number
  nickname: string
  handle: string
  initial: string
  tone: string
  bio?: string
  avatar_url?: string | null
}

export interface RemoteNail {
  magnet?: unknown
  fixedStyle?: unknown
  material?: unknown
  ornaments?: unknown
  line?: NailDesign['line']
  color?: {
    id?: string
    code?: string
    name?: string
    hex?: string
    family?: string
    finish?: Finish
  }
  finish?: Finish
  decor?: string
}

export interface RemoteLook {
  version?: number
  id: number
  name: string
  subtitle: string
  shape: Look['shape']
  nails: {
    theme?: string
    studio_layout?: unknown
    left?: RemoteNail[]
    right?: RemoteNail[]
  }
  status?: string
  source?: string
  cover_url?: string | null
  created_at?: string
  updated_at?: string
  client_key?: string | null
  published_post_id?: number | null
}

export interface RemotePost {
  id: number
  title: string
  caption: string
  tags: string[]
  status: string
  featured: boolean
  cover_url?: string | null
  images?: string[]
  like_count: number
  comment_count: number
  favorite_count: number
  liked: boolean
  favorited: boolean
  author: RemoteAuthor
  look: RemoteLook
  created_at: string
  comments?: RemoteComment[]
}

export interface RemoteComment {
  id: number | string
  content: string
  created_at: string
  author: RemoteAuthor
}

export interface RemotePostPage {
  posts: RemotePost[]
}

export interface RemoteColor {
  is_new?: boolean
  id: number
  brand: string
  code: string
  name: string
  hex: string
  family: string
  finish: Finish
  sort_order: number
}

export interface RemoteColorPage {
  colors: RemoteColor[]
}

export interface RemoteLikeResult {
  liked: boolean
  like_count: number
}

export interface RemoteFavoriteResult {
  favorited: boolean
  favorite_count: number
}

export interface RemoteAssistantCard {
  post_id: number
  reason: string
}

export interface RemoteAssistantMessage {
  id: number
  role: string
  content: string
  cards: RemoteAssistantCard[]
  sources: number[]
  created_at: string
}

export interface RemoteAssistantReply {
  thread_id: number
  title: string
  user_message: RemoteAssistantMessage
  assistant_message: RemoteAssistantMessage
}

export interface RemoteAssistantThreadSummary {
  id: number
  title: string
  message_count: number
  created_at: string
  updated_at: string
}

export interface RemoteAssistantThread {
  id: number
  title: string
  created_at: string
  messages: RemoteAssistantMessage[]
}

export interface RemoteLookResponse {
  id: number
  name: string
  subtitle: string
  shape: Look['shape']
  nails: Look['hands'] | {
    left?: RemoteNail[]
    right?: RemoteNail[]
  }
}

export interface RemoteTryonJob {
  id: number
  status: string
  provider: string
  result_asset_url: string | null
  remaining_quota: number
  created_at: string
  note?: string
}

export interface MembershipOrder {
  id: string
  status: 'pending' | 'paid' | 'closed'
  lifecycle?: 'awaiting_payment' | 'active' | 'expired' | 'closed'
  price_cents: number
  created_at: string
  paid_at: string | null
  expires_at: string | null
  payment_method: 'simulation' | 'alipay_sandbox'
}

export interface MembershipSummary {
  plan: { price_cents: number; duration_days: number; tryons: number }
  active: boolean
  expires_at: string | null
  free_remaining: number
  member_remaining: number
  remaining_quota: number
  simulation_enabled: boolean
  alipay_sandbox_enabled?: boolean
  orders: MembershipOrder[]
}
