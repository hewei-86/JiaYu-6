import type { FixedNailStyleId } from './data/fixedNailStyles'

export type TabKey = 'nearby' | 'community' | 'ai' | 'studio' | 'profile'
export type Hand = 'left' | 'right'
export type NailShape = 'almond' | 'squoval' | 'square' | 'coffin'
export type Finish = "gloss" | "cat" | "matte" | "french" | "chrome" | "pearl" | "glitter"
export type NailMaterial = "shell-flakes" | "champagne-flakes" | "ice-silver" | "pearl-satin"

export type DecorId = 'none' | 'pearl' | 'gold' | 'star' | 'line'
export type NailLine = 'none' | 'french' | 'sweep' | 'cross' | 'wave'
export type OrnamentKind = keyof typeof import('./data/ornaments').ORNAMENTS

export interface NailOrnament {
  group?: number
  flip?: boolean
  tone?: 'gold' | 'silver' | 'rose'
  kind: OrnamentKind
  x: number
  y: number
  size: number
  angle: number
}
export type StudioScope = 'single' | 'five' | 'ten'
export type SkinToneId = 'porcelain' | 'honey' | 'amber'

export interface Polish {
  isNew?: boolean
  id: string
  code: string
  name: string
  family: string
  hex: string
  finish: Finish
}

export interface NailDesign {
  color: Polish
  finish: Finish
  material?: NailMaterial
  magnet?: import("./utils/magnet").Magnet
  fixedStyle?: FixedNailStyleId
  decor: DecorId
  line?: NailLine
  ornaments?: NailOrnament[]
}

export type Hands = Record<Hand, NailDesign[]>

export interface StudioNailPlacement {
  x: number
  y: number
  size: number
  angle: number
}

export type StudioLayout = Record<Hand, Partial<Record<number, StudioNailPlacement>>>

export interface Look {
  summaryOnly?: boolean
  version?: number
  id: string
  name: string
  subtitle: string
  shape: NailShape
  hands: Hands
  studioLayout?: StudioLayout
  theme: string
  source?: 'curated' | 'user' | 'ai-tryon'
  coverUrl?: string
  status?: 'draft' | 'published'
  publishedPostId?: string
  updatedAt?: string
}

export interface Author {
  id: string
  name: string
  handle: string
  initial: string
  tone: string
  userId?: number
  bio?: string
  avatarUrl?: string
}

export interface PostComment {
  id: string
  author: Author
  text: string
  time: string
}

export interface CommunityPost {
  id: string
  look: Look
  author: Author
  title: string
  caption: string
  tags: string[]
  likes: number
  favorite?: boolean
  comments: PostComment[]
  time: string
  featured?: boolean
  coverUrl?: string
  images?: string[]
  sourceUrl?: string
  sourceLabel?: string
  external?: boolean
  referenceOnly?: boolean
}

export interface ConversationPeer {
  id: number
  name: string
  handle: string
  initial: string
  tone: string
  bio?: string
}

export interface ConversationSummary {
  id: number
  peer: ConversationPeer | null
  lastMessage: string
  lastMessageAt: string
  unreadCount: number
}

export interface ChatPostCard {
  id: number
  title: string
  coverUrl?: string
  images: string[]
  lookId?: number
}

export interface ChatMessage {
  id: number
  conversationId: number
  mine: boolean
  kind: 'text' | 'post'
  content: string
  post: ChatPostCard | null
  createdAt: string
}

export interface AuthorProfile {
  userId: number
  name: string
  handle: string
  initial: string
  tone: string
  bio: string
  avatarUrl?: string
  postCount: number
  followerCount: number
  followingCount: number
  isFollowing: boolean
  isSelf: boolean
  posts: CommunityPost[]
}

export interface AssistantCard {
  postId: string
  reason: string
}

export interface AssistantMessage {
  id: string
  role: 'user' | 'assistant'
  content: string
  cards?: AssistantCard[]
  followups?: string[]
  time: string
}

export interface AssistantThread {
  id: string
  title: string
  messages: AssistantMessage[]
  createdAt: number
  updatedAt?: number
  messageCount?: number
}

export interface TryOnHistoryItem {
  id: string
  lookName: string
  createdAt: string
  status: 'success' | 'failed' | 'processing'
  look: Look
  image?: string
}

export interface ToastState {
  text: string
  visible: boolean
}

export interface NailSalon {
  id: string
  name: string
  area: string
  address: string
  distance: number
  rating: number
  price: number
  tags: string[]
  tel?: string
  lng: number
  lat: number
  tone: string
  cover?: string
  source: 'amap' | 'demo'
  featured?: boolean
  open?: string
}


export type DraftSource = 'manual' | 'ai-tryon' | 'design'

/** 发布草稿：发布弹层里暂存的图片与文案，还没公开。 */
export interface PublishDraft {
  publishKey?: string
  id: string
  remoteId?: number
  title: string
  caption: string
  tags: string[]
  images: string[]
  lookId?: string
  lookRemoteId?: number
  aiJobId?: number
  source: DraftSource
  updatedAt: string
  /** 离线时先存本机，联登后补传 */
  pendingSync?: boolean
}
