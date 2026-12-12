import { COLORS } from '../data/catalog'
import { findFixedNailStyle } from '../data/fixedNailStyles'
import { readNailMaterial } from '../data/nailMaterials'
import { readMagnet } from '../utils/magnet'
import { readOrnaments } from '../data/ornaments'
import type { Author, CommunityPost, DecorId, Finish, Look, NailDesign, PostComment } from '../types'
import { DEFAULT_LOOK } from '../data/looks'
import { readStudioLayout } from '../utils/studioLayout'
import { resolvePostMediaUrl } from '../utils/postMediaUrl'
import { API_BASE } from '../infrastructure/request'
import type { RemoteAuthor, RemoteNail, RemoteLook, RemotePost, RemoteComment } from './contracts'

export const REMOTE_THEMES: Array<{ words: string[]; theme: string }> = [
  { words: ['镜面', '冷调', 'Y2K', '海盐', '冰'], theme: 'ice' },
  { words: ['酒红', '婚礼', '勃艮第', '显白'], theme: 'wine' },
  { words: ['森系', '磨砂', '苔原'], theme: 'sage' },
  { words: ['暗黑', '黑巧', '金箔'], theme: 'cocoa' },
  { words: ['法式', '珍珠', '奶油'], theme: 'blush' },
  { words: ['玫瑰', '珠光', '约会', '春日'], theme: 'lavender' },
  { words: ['琥珀', '贝母'], theme: 'porcelain' },
  { words: ['焦糖', '通勤', '奶咖'], theme: 'sand' },
]

export function pickTheme(post: RemotePost): string {
  const haystack = `${post.title} ${post.caption} ${(post.tags || []).join(' ')}`
  for (const option of REMOTE_THEMES) {
    if (option.words.some((word) => haystack.includes(word))) return option.theme
  }
  return 'blush'
}

export function normalizeFinish(raw?: string): Finish {
  const allowed: Finish[] = ['gloss', 'cat', 'matte', 'french', 'chrome', 'pearl', 'glitter']
  return allowed.includes(raw as Finish) ? (raw as Finish) : 'gloss'
}

export function normalizeDecor(raw?: string): DecorId {
  const allowed: DecorId[] = ['none', 'pearl', 'gold', 'star', 'line']
  return allowed.includes(raw as DecorId) ? (raw as DecorId) : 'none'
}

export function remoteColorToPolish(nail: RemoteNail): NailDesign['color'] {
  const code = nail.color?.code || ''
  const existing = COLORS.find((color) => color.code === code)
  const finish = normalizeFinish(nail.finish)
  return {
    id: nail.color?.id || existing?.id || code || 'remote-color',
    code: code || 'AY-API',
    name: nail.color?.name || existing?.name || '社区色',
    family: nail.color?.family || existing?.family || 'special',
    hex: nail.color?.hex || existing?.hex || '#C9A180',
    finish: nail.color?.finish || existing?.finish || finish,
  }
}

export function mapNail(nail: RemoteNail | undefined): NailDesign {
  const fallback = DEFAULT_LOOK.hands.right[0]
  if (!nail) return { ...fallback, color: { ...fallback.color } }
  return {
    color: remoteColorToPolish(nail),
    finish: normalizeFinish(nail.finish),
    decor: normalizeDecor(nail.decor),
    magnet: readMagnet(nail.magnet),
    fixedStyle: findFixedNailStyle(nail.fixedStyle)?.id,
    material: readNailMaterial(nail.material),
    line: nail.line,
    ornaments: readOrnaments(nail.ornaments),
  }
}

export function mapHands(rawLook: RemoteLook): Look['hands'] {
  const left = (rawLook.nails?.left || []).slice(0, 5).map(mapNail)
  const right = (rawLook.nails?.right || []).slice(0, 5).map(mapNail)
  while (left.length < 5) left.push(mapNail(undefined))
  while (right.length < 5) right.push(mapNail(undefined))
  return { left, right }
}

export function mapRemoteLook(raw: RemoteLook, theme: string): Look {
  const source: Look['source'] =
    raw.source === 'ai-tryon' ? 'ai-tryon' : raw.source === 'user' ? 'user' : 'curated'
  return {
    summaryOnly: !raw.nails,
    version: raw.version,
    id: `remote-look-${raw.id}`,
    name: raw.name,
    subtitle: raw.subtitle,
    shape: raw.shape,
    hands: mapHands(raw),
    studioLayout: readStudioLayout(raw.nails?.studio_layout),
    theme: raw.nails?.theme || theme,
    source,
    status: raw.status === 'published' ? 'published' : raw.status === 'draft' ? 'draft' : undefined,
    coverUrl: raw.cover_url || undefined,
    updatedAt: raw.updated_at,
    publishedPostId: raw.published_post_id ? String(raw.published_post_id) : undefined,
  }
}

export function relativeTime(isoValue?: string): string {
  if (!isoValue) return '刚刚'
  const date = new Date(isoValue)
  const diff = Date.now() - date.getTime()
  if (Number.isNaN(diff)) return '刚刚'
  if (diff < 60_000) return '刚刚'
  if (diff < 3_600_000) return `${Math.floor(diff / 60_000)} 分钟前`
  if (diff < 86_400_000) return `${Math.floor(diff / 3_600_000)} 小时前`
  if (diff < 7 * 86_400_000) return `${Math.floor(diff / 86_400_000)} 天前`
  return `${date.getMonth() + 1}/${date.getDate()}`
}

export function mapRemoteComment(comment: RemoteComment): PostComment {
  return {
    id: `remote-comment-${comment.id}`,
    author: {
      id: `remote-user-${comment.author.id}`,
      userId: comment.author.id,
      name: comment.author.nickname,
      handle: comment.author.handle,
      initial: comment.author.initial,
      tone: comment.author.tone,
    },
    text: comment.content,
    time: relativeTime(comment.created_at),
  }
}

export function mapRemotePost(raw: RemotePost): CommunityPost & { liked: boolean; favorited: boolean } {
  const look = mapRemoteLook(raw.look, pickTheme(raw))
  const comments = (raw.comments || []).map(mapRemoteComment)
  const coverUrl = resolvePostMediaUrl(raw.cover_url, API_BASE)
  const images = (raw.images || []).map((image) => resolvePostMediaUrl(image, API_BASE) || '').filter(Boolean)
  return {
    id: String(raw.id),
    look,
    author: mapRemoteAuthor(raw.author),
    title: raw.title,
    caption: raw.caption,
    tags: raw.tags || [],
    likes: Math.max(0, (raw.like_count || 0) - (raw.liked ? 1 : 0)),
    comments,
    time: relativeTime(raw.created_at),
    featured: raw.featured,
    liked: raw.liked,
    favorited: raw.favorited,
    coverUrl,
    images: images.length ? images : coverUrl ? [coverUrl] : [],
    referenceOnly: !raw.look.nails?.left?.length && !raw.look.nails?.right?.length,
  }
}

export function mapRemoteComments(rawPostsComments: RemoteComment[]): PostComment[] {
  return rawPostsComments.map(mapRemoteComment)
}


export function mapRemoteAuthor(raw: RemoteAuthor): Author {
  return {
    id: `remote-user-${raw.id}`,
    userId: raw.id,
    name: raw.nickname,
    handle: raw.handle,
    initial: raw.initial,
    tone: raw.tone,
    bio: raw.bio,
    avatarUrl: raw.avatar_url || undefined,
  }
}
