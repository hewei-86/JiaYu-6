import type { AssistantCard, CommunityPost, Finish } from '../types'

export interface AssistantReply {
  content: string
  cards: AssistantCard[]
  followups: string[]
}

const CARD_POSITION = /第\s*([一二三123])\s*[款套个张]/
const ALTERNATIVE = /更(?:浅|淡|深|短|长|日常|显白|温柔|简单|低调)|类似|相似|换|其他|别的|同风格/
const NAIL_TOPIC = /美甲|甲片|甲型|甲形|甲油|指甲|款式|同款|猫眼|镜面|法式|磨砂|哑光|贝母|短甲|长甲|黄皮|显白|显手长|手黄|手黑|肤色|通勤|婚礼|新娘|约会|秋冬|配色|色号/
const CHOICE = /找|搜|看看|给我看|推荐|挑|选|适合|显手长|做什么|做哪|做哪种|能做|能不能做|哪个好|搭配|想要|想做|想试|想换|流行/
const REFINEMENT = /换(?:一批|几套|别的)|再(?:换|来(?:几|一)[套款]|推荐)|类似的|相似的|还有(?:别的|其他|类似的)|(?:浅|淡|深|短|长|温柔|日常|显白|低调|简单)(?:一?点|一些)|更(?:显白|显手长)|想要显手长|(?:别带|不要|不想要|不喜欢)(?:太)?(?:红|闪|亮片|碎钻)/
const STYLE = /美甲|甲片|甲型|甲形|指甲|款式|猫眼|镜面|法式|磨砂|哑光|贝母|短甲|长甲/
const PREFERENCE = /通勤|婚礼|新娘|约会|秋冬|温柔|清透|低调|显白|显手长|低饱和|裸色|奶咖|[粉红蓝绿紫白黑橙]色|酒红/
const EXPLANATION = /区别|是什么|原理|怎么做|教程|怎么卸|怎么保养|多少钱/
const NO_CARDS = /只(?:用文字|给建议|要文字|回答问题)|(?:不要|不用|别)(?:发|给|推荐|显示|放)?(?:推荐)?(?:卡片|图片|图)/
const SHOW_REFERENCE = /试戴|打开|再看|链接/
const GENERIC_WORDS = /换一批|换几套|换别的|再换|还有别的|还有其他|帮我|给我|想看|看看|推荐|款式|美甲|甲片|什么|好看|最近|流行|[请找挑选几一款套个有吗吧看些点？?！!。\s]/g
const MY_PUBLISHED_POSTS = /^(?:请)?(?:能不能|能否)?(?:帮我|给我)?(?:找一下|找|搜一下|搜索|搜|打开|看一下|看看|想看|看)\s*(?:我(?:自己|之前|刚才|刚刚)?(?:发布|发过|发|上传)的|我的(?:社区)?(?:帖子|作品))/

export function recommendationIntent(query: string, hasRecentCards: boolean): 'text' | 'reference' | 'recommend' {
  if (NO_CARDS.test(query)) return 'text'
  if (CARD_POSITION.test(query)) return ALTERNATIVE.test(query) || SHOW_REFERENCE.test(query) ? 'recommend' : 'reference'
  if (hasRecentCards && REFINEMENT.test(query)) return 'recommend'
  if (/^(?:奶茶|裸粉|酒红|豆沙|奶白|蓝色|红色|粉色|猫眼|法式|镜面|磨砂)(?:通勤|日常|婚礼|约会|短甲|长甲)(?:款)?$/.test(query.trim())) return 'recommend'
  if (NAIL_TOPIC.test(query) && CHOICE.test(query)) return 'recommend'
  return STYLE.test(query) && PREFERENCE.test(query) && !EXPLANATION.test(query) ? 'recommend' : 'text'
}

export function recentRecommendationPreferences(userQueries: string[]): string {
  const preferences: string[] = []
  for (const query of [...userQueries].reverse()) {
    if (recommendationIntent(query, true) !== 'recommend') continue
    preferences.push(query)
    if (!REFINEMENT.test(query) && !CARD_POSITION.test(query)) break
  }
  return preferences.reverse().join(' ')
}

interface Preferences {
  fairSkin: boolean
  short: boolean
  long: boolean
  commute: boolean
  wedding: boolean
  autumn: boolean
  coolTone: boolean
  warmTone: boolean
  green: boolean
  red: boolean
  catEye: boolean
  french: boolean
  matte: boolean
  chrome: boolean
  noGlitter: boolean
  everyday: boolean
  dark: boolean
}

const FINISH_KEYWORDS: Array<[keyof Preferences, Finish[]]> = [
  ['catEye', ['cat']],
  ['french', ['french']],
  ['matte', ['matte']],
  ['chrome', ['chrome']],
]

function parse(query: string): Preferences {
  const has = (...words: string[]) => words.some((word) => query.includes(word))
  return {
    fairSkin: has('黄皮', '显白', '肤色', '手黄', '暗沉'),
    short: has('短甲', '短一点', '短短的', '短款'),
    long: has('长甲', '显手长', '修长', '长一点'),
    commute: has('通勤', '上班', '日常', '低调', '简单'),
    wedding: has('婚礼', '新娘', '约会', '温柔', '浪漫'),
    autumn: has('秋冬', '秋天', '冬天', '秋季', '冬季'),
    coolTone: has('冷调', '冷色', '海盐', '冰', '蓝', '银', '灰'),
    warmTone: has('暖调', '暖色', '焦糖', '奶咖', '棕色', '咖色'),
    green: has('绿', '森系', '苔藓'),
    red: has('红', '酒红', '显气色'),
    catEye: has('猫眼'),
    french: has('法式'),
    matte: has('磨砂', '哑光'),
    chrome: has('镜面', '金属', '银'),
    noGlitter: has('不要亮片', '别带亮片', '不喜欢亮片', '不要闪', '不要碎钻', '别带碎钻', '不要太闪'),
    everyday: has('日常', '百搭', '自然'),
    dark: has('暗黑', '酷', '黑色', '黑巧', '黑'),
  }
}

function postScore(post: CommunityPost, p: Preferences, query: string): number {
  const haystack = `${post.title} ${post.caption} ${post.tags.join(' ')}`
  const colors = post.look.hands.right.map((n) => n.color)
  const finishes = post.look.hands.right.map((n) => n.finish)
  const families = colors.map((c) => c.family)
  const shape = post.look.shape

  let score = 0
  if (p.fairSkin) {
    if (families.some((f) => ['red', 'caramel', 'earth'].includes(f))) score += 5
    if (haystack.includes('显白')) score += 3
  }
  if (p.short && (shape === 'squoval' || shape === 'square')) score += 4
  if (p.long && (shape === 'almond' || shape === 'coffin')) score += 4
  if (p.commute && (post.tags.includes('通勤') || post.tags.includes('法式'))) score += 5
  if (p.everyday && (families.some((f) => ['nude', 'rose'].includes(f)) || finishes.includes('gloss'))) score += 2
  if (p.wedding && (post.tags.includes('婚礼') || finishes.includes('pearl') || finishes.includes('french'))) score += 5
  if (p.autumn && (post.tags.includes('秋冬') || families.some((f) => ['caramel', 'earth', 'red'].includes(f)))) score += 4
  if (p.coolTone && families.some((f) => ['cool', 'dark', 'special'].includes(f))) score += 4
  if (p.warmTone && families.some((f) => ['caramel', 'earth'].includes(f))) score += 4
  if (p.green && families.includes('green')) score += 6
  if (p.red && families.includes('red')) score += 5
  if (p.catEye) {
    if (finishes.includes('cat')) score += 6
    if (haystack.includes('猫眼')) score += 2
  }
  if (p.french) {
    if (finishes.includes('french')) score += 6
    if (haystack.includes('法式')) score += 2
  }
  if (p.matte && finishes.includes('matte')) score += 6
  if (p.chrome && finishes.includes('chrome')) score += 6
  if (p.dark && (families.includes('dark') || haystack.includes('暗'))) score += 4
  if (post.tags.some((tag) => tag.length >= 2 && query.includes(tag))) score += 3
  if (/淡|浅色|浅一点/.test(query) && /淡|浅|裸|奶白/.test(`${haystack} ${post.look.name}`)) score += 5
  return score
}

function cardReason(post: CommunityPost, p: Preferences): string {
  const colors = Array.from(new Set(post.look.hands.right.map((n) => n.color.family)))
  const finishes = Array.from(new Set(post.look.hands.right.map((n) => n.finish)))
  const pieces: string[] = []
  if (p.fairSkin && (colors.includes('red') || colors.includes('caramel'))) pieces.push('暖调显白')
  if (p.commute && post.tags.includes('通勤')) pieces.push('通勤不夸张')
  if (p.wedding && (post.tags.includes('婚礼') || finishes.includes('pearl'))) pieces.push('温柔有光泽')
  if (p.autumn && post.tags.includes('秋冬')) pieces.push('秋冬氛围')
  if (p.short && post.tags.includes('短甲')) pieces.push('适合短甲')
  if (p.long && (post.look.shape === 'almond' || post.look.shape === 'coffin')) pieces.push('显手长')
  if (p.catEye && finishes.includes('cat')) pieces.push('猫眼流线')
  if (p.french && finishes.includes('french')) pieces.push('柔和法式')
  if (p.matte && finishes.includes('matte')) pieces.push('磨砂质感')
  if (!pieces.length) {
    pieces.push(post.tags.slice(0, 2).join('、') || '日常耐看')
  }
  return `${pieces.slice(0, 2).join('，')}，和你的描述很贴合。`
}

export function buildLocalAssistantReply(
  query: string,
  posts: CommunityPost[],
  previousIds: string[] = [],
  contextQuery = '',
  lastCardIds = previousIds,
  hasRecentCards = lastCardIds.length > 0,
): AssistantReply {
  if (MY_PUBLISHED_POSTS.test(query.trim())) {
    return { content: '暂时无法联网查找你发布的帖子。请稍后重试，或在「我的」里查看作品。', cards: [], followups: [] }
  }
  const intent = recommendationIntent(query, hasRecentCards)
  const ordinal = CARD_POSITION.exec(query)
  const position = ordinal ? '一二三'.indexOf(ordinal[1]) + 1 || Number(ordinal[1]) : 0
  if (intent === 'reference' || (intent === 'recommend' && ordinal && !ALTERNATIVE.test(query))) {
    const post = posts.find((item) => item.id === lastCardIds[position - 1])
    if (!post) return { content: '我暂时找不到你提到的那一款。', cards: [], followups: [] }
    const traits = post.tags.join('、')
    return {
      content: `你说的是「${post.look.name}」。${traits ? `作品标注了：${traits}。` : '可以打开原帖看细节。'}`,
      cards: intent === 'recommend' ? [{ postId: post.id, reason: '你刚才选中的款式' }] : [],
      followups: [],
    }
  }
  if (intent === 'recommend' && ordinal && !lastCardIds[position - 1]) {
    return { content: '我暂时找不到你提到的那一款。', cards: [], followups: [] }
  }
  const refinement = intent === 'recommend' && (ordinal !== null || REFINEMENT.test(query))
  const preferences = refinement ? `${contextQuery} ${query}` : query
  const p = parse(preferences)
  const generic = !preferences.replace(GENERIC_WORDS, '')
  const comparison = query.includes('猫眼') && query.includes('镜面')
    ? '猫眼胶靠磁铁形成随角度变化的光带；镜面通常用镜面粉做出均匀的金属反光。'
    : ''
  if (intent === 'text') {
    let content = comparison || '暂时无法连接 AI 顾问。你可以稍后重试。'
    if (/^(你好|您好|嗨|哈喽|hello|hi)[！!。\s]*$/i.test(query)) content = '你好，我是甲语 AI 美甲顾问。你可以问我配色、甲型和不同材质的效果。'
    if (/^(谢谢|多谢|感谢)(你|啦|了)?[！!。\s]*$/.test(query)) content = '不客气，有其他美甲问题也可以随时问我。'
    return { content, cards: [], followups: [] }
  }
  const ranked = posts
    .filter((post) => (!refinement || !previousIds.includes(post.id))
      && (!p.noGlitter || !/亮片|碎钻|glitter/.test(`${post.title} ${post.tags.join(' ')} ${JSON.stringify(post.look.hands)}`)))
    .map((post) => ({ post, score: postScore(post, p, preferences) }))
    .filter(({ score }) => score > 0 || generic)
    .sort((a, b) => b.score - a.score || b.post.likes - a.post.likes)

  const selected = ranked.slice(0, 3).map(({ post }) => ({
    postId: post.id,
    reason: cardReason(post, p),
  }))

  const names = selected
    .map((card) => posts.find((post) => post.id === card.postId)?.look.name)
    .filter(Boolean)
    .join('、')

  const introParts: string[] = comparison ? [comparison + (p.commute ? '通勤可以先考虑低饱和的细光猫眼。' : '')] : []
  if (p.fairSkin) introParts.push('偏黄的肤色更适合带一点暖调的奶咖、酒红和低饱和红棕，亮度过高的冷白反而容易显得手暗。')
  if (p.short) introParts.push('短甲建议落在方圆或柔和杏仁形上，指尖不要修得太尖，日常会更干净。')
  if (p.long) introParts.push('想显手长可以优先考虑杏仁形或芭蕾形，保留一点长度，手部线条会更舒展。')
  if (p.commute) introParts.push('通勤场景可以把重点放在低饱和和细腻光泽上，比大面积装饰更耐看。')
  if (p.wedding) introParts.push('婚礼或约会可以选带珠光、法式微笑线的款式，近看有细节，远看又很干净。')
  if (p.autumn) introParts.push('秋冬很适合焦糖、酒红、深烘咖啡这类有重量感的颜色，和针织、羊毛也会更协调。')
  const closing = selected.length
    ? `可以看看社区里的「${names}」。`
    : '暂时没找到符合条件的社区作品，可以放宽一个筛选条件再试。'

  return {
    content: [introParts[0], closing].filter(Boolean).join(''),
    cards: selected,
    followups: !selected.length ? [] : p.fairSkin
      ? ['再深一点', '不要太红', '换一批']
      : p.commute
        ? ['更日常一点', '想要显手长', '换一批']
        : ['再温柔一点', '想更显白', '换一批'],
  }
}
