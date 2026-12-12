import type { NailOrnament, OrnamentKind } from '../types'

export const ORNAMENT_LIMIT = 12
export const ORNAMENT_EDGE = 8
export const ORNAMENTS = {"crystal": "圆切钻", "drop": "水滴钻", "marquise": "马眼钻", "gem": "公主方钻", "emerald": "祖母绿切钻", "heart": "粉心钻", "chips": "冰晶碎钻", "champagne": "香槟钻", "sapphire": "蓝宝石", "aurora": "极光钻", "bead": "奶白珍珠", "pink": "樱粉珠", "black": "黑珍珠", "baroque": "巴洛克珠", "pearl-drop": "水滴珠", "framed": "金边珠", "cluster": "珍珠簇", "necklace": "珍珠链", "mother": "贝母珠", "twin": "双生珠", "stud": "金铆钉", "cross": "银十字", "brass-bow": "金属结", "brass-heart": "金属心", "moon": "月牙", "outline": "镂空星", "chain": "细金链", "links": "粗银链", "ring": "圆环", "melt": "熔金", "flower": "山茶花", "rose": "白玫瑰", "sakura": "樱花", "frost": "冰花", "daisy": "雏菊", "lily": "铃兰", "wing": "金蝶", "butterfly": "珠光蝴蝶", "moth": "水晶蝶", "orchid": "兰花", "bow": "丝绸蝴蝶结", "ice-bow": "水晶结", "candy-heart": "糖心", "glass-heart": "冰心", "bear": "小熊", "bunny": "兔耳", "cherry": "樱桃", "berry": "草莓", "candy": "糖果", "paw": "猫爪", "shell": "贝壳", "nacre": "碎贝母", "starfish": "海星", "dew": "凝露", "bubble": "气泡", "ice": "冰块", "scales": "人鱼鳞", "conch": "海螺", "coral": "珊瑚", "prism": "极光片", "star": "四芒星", "six": "六芒星", "rays": "八芒金星", "comet": "流星", "orbit": "星轨", "crescent": "弯月", "sun": "太阳", "zodiac": "星座", "snow": "雪花", "nova": "水晶星", "gold-foil": "香槟金箔", "silver": "碎银箔", "copper": "玫瑰金箔", "wave": "金浪", "silver-ribbon": "银色细线", "frame": "金相框", "liquid": "流金", "gel": "凝胶线", "lace": "蕾丝", "cameo": "浮雕"} as const
export const ORNAMENT_GROUPS: {id:string; label:string; kinds:OrnamentKind[]}[] = [{"id": "0", "label": "钻石", "kinds": ["crystal", "drop", "marquise", "gem", "emerald", "heart", "chips", "champagne", "sapphire", "aurora"]}, {"id": "1", "label": "珍珠", "kinds": ["bead", "pink", "black", "baroque", "pearl-drop", "framed", "cluster", "necklace", "mother", "twin"]}, {"id": "2", "label": "金属", "kinds": ["stud", "cross", "brass-bow", "brass-heart", "moon", "outline", "chain", "links", "ring", "melt"]}, {"id": "3", "label": "花卉", "kinds": ["flower", "rose", "sakura", "frost", "daisy", "lily", "wing", "butterfly", "moth", "orchid"]}, {"id": "4", "label": "甜美", "kinds": ["bow", "ice-bow", "candy-heart", "glass-heart", "bear", "bunny", "cherry", "berry", "candy", "paw"]}, {"id": "5", "label": "海洋", "kinds": ["shell", "nacre", "starfish", "dew", "bubble", "ice", "scales", "conch", "coral", "prism"]}, {"id": "6", "label": "星月", "kinds": ["star", "six", "rays", "comet", "orbit", "crescent", "sun", "zodiac", "snow", "nova"]}, {"id": "7", "label": "艺术", "kinds": ["gold-foil", "silver", "copper", "wave", "silver-ribbon", "frame", "liquid", "gel", "lace", "cameo"]}]

const extraSets: {id:string; label:string; items:NailOrnament[]}[] = [
  {
    "id": "set0",
    "label": "法式珍珠",
    "items": [
      {
        "kind": "necklace",
        "x": 50,
        "y": 45,
        "size": 43,
        "angle": 0
      },
      {
        "kind": "bead",
        "x": 49,
        "y": 61,
        "size": 28,
        "angle": 0
      },
      {
        "kind": "twin",
        "x": 68,
        "y": 34,
        "size": 17,
        "angle": 0
      }
    ]
  },
  {
    "id": "set1",
    "label": "香槟星芒",
    "items": [
      {
        "kind": "rays",
        "x": 50,
        "y": 45,
        "size": 43,
        "angle": 0
      },
      {
        "kind": "framed",
        "x": 49,
        "y": 61,
        "size": 28,
        "angle": 0
      },
      {
        "kind": "stud",
        "x": 68,
        "y": 34,
        "size": 17,
        "angle": 0
      }
    ]
  },
  {
    "id": "set2",
    "label": "海盐人鱼",
    "items": [
      {
        "kind": "shell",
        "x": 50,
        "y": 45,
        "size": 43,
        "angle": 0
      },
      {
        "kind": "bead",
        "x": 49,
        "y": 61,
        "size": 28,
        "angle": 0
      },
      {
        "kind": "prism",
        "x": 68,
        "y": 34,
        "size": 17,
        "angle": 0
      }
    ]
  },
  {
    "id": "set3",
    "label": "暮夜星河",
    "items": [
      {
        "kind": "crescent",
        "x": 50,
        "y": 45,
        "size": 43,
        "angle": 0
      },
      {
        "kind": "star",
        "x": 49,
        "y": 61,
        "size": 28,
        "angle": 0
      },
      {
        "kind": "chips",
        "x": 68,
        "y": 34,
        "size": 17,
        "angle": 0
      }
    ]
  },
  {
    "id": "set4",
    "label": "浪漫山茶",
    "items": [
      {
        "kind": "flower",
        "x": 50,
        "y": 45,
        "size": 43,
        "angle": 0
      },
      {
        "kind": "wave",
        "x": 49,
        "y": 61,
        "size": 28,
        "angle": 0
      },
      {
        "kind": "stud",
        "x": 68,
        "y": 34,
        "size": 17,
        "angle": 0
      }
    ]
  },
  {
    "id": "set5",
    "label": "芭蕾少女",
    "items": [
      {
        "kind": "bow",
        "x": 50,
        "y": 45,
        "size": 43,
        "angle": 0
      },
      {
        "kind": "necklace",
        "x": 49,
        "y": 61,
        "size": 28,
        "angle": 0
      },
      {
        "kind": "pink",
        "x": 68,
        "y": 34,
        "size": 17,
        "angle": 0
      }
    ]
  },
  {
    "id": "set6",
    "label": "复古熔金",
    "items": [
      {
        "kind": "melt",
        "x": 50,
        "y": 45,
        "size": 43,
        "angle": 0
      },
      {
        "kind": "gold-foil",
        "x": 49,
        "y": 61,
        "size": 28,
        "angle": 0
      },
      {
        "kind": "bead",
        "x": 68,
        "y": 34,
        "size": 17,
        "angle": 0
      }
    ]
  },
  {
    "id": "set7",
    "label": "冰透蝴蝶",
    "items": [
      {
        "kind": "moth",
        "x": 50,
        "y": 45,
        "size": 43,
        "angle": 0
      },
      {
        "kind": "crystal",
        "x": 49,
        "y": 61,
        "size": 28,
        "angle": 0
      },
      {
        "kind": "chips",
        "x": 68,
        "y": 34,
        "size": 17,
        "angle": 0
      }
    ]
  },
  {
    "id": "set8",
    "label": "宫廷珠宝",
    "items": [
      {
        "kind": "emerald",
        "x": 50,
        "y": 45,
        "size": 43,
        "angle": 0
      },
      {
        "kind": "frame",
        "x": 49,
        "y": 61,
        "size": 28,
        "angle": 0
      },
      {
        "kind": "twin",
        "x": 68,
        "y": 34,
        "size": 17,
        "angle": 0
      }
    ]
  },
  {
    "id": "set9",
    "label": "冰晶十字",
    "items": [
      {
        "kind": "cross",
        "x": 50,
        "y": 45,
        "size": 43,
        "angle": 0
      },
      {
        "kind": "marquise",
        "x": 49,
        "y": 61,
        "size": 28,
        "angle": 0
      },
      {
        "kind": "crystal",
        "x": 68,
        "y": 34,
        "size": 17,
        "angle": 0
      }
    ]
  }
]
export const ORNAMENT_PRESETS: Array<{ id: string; label: string; items: NailOrnament[] }> = [
  ...extraSets,
  {
    id: 'pearl-cluster', label: '珍珠簇',
    items: [
      { kind: 'bead', x: 39, y: 42, size: 23, angle: 0 },
      { kind: 'bead', x: 58, y: 52, size: 17, angle: 0 },
      { kind: 'bead', x: 54, y: 34, size: 12, angle: 0 },
    ],
  },
  {
    id: 'tip-chain', label: '甲尖金链',
    items: [
      { kind: 'chain', x: 50, y: 31, size: 52, angle: -7 },
      { kind: 'stud', x: 32, y: 39, size: 13, angle: 0 },
      { kind: 'stud', x: 69, y: 37, size: 13, angle: 0 },
    ],
  },
  {
    id: 'ice-crystal', label: '冰蓝镶钻',
    items: [
      { kind: 'silver-ribbon', x: 50, y: 23, size: 54, angle: -5 },
      { kind: 'drop', x: 50, y: 39, size: 41, angle: 0 },
      { kind: 'crystal', x: 50, y: 50, size: 22, angle: 0 },
      { kind: 'drop', x: 50, y: 61, size: 41, angle: 180 },
      { kind: 'silver-ribbon', x: 50, y: 78, size: 54, angle: 4 },
    ],
  },
]

export function newOrnament(kind: OrnamentKind, items: NailOrnament[]): NailOrnament {
  const slots = [[50, 47], [38, 66], [62, 32], [62, 68], [36, 34], [50,18], [50,82], [25,50], [75,50], [30,76], [70,24], [70,76]]
  const clearances = slots.map(([x, y]) => Math.min(...items.map(item => Math.hypot(x - item.x, y - item.y))))
  const openSlot = clearances.findIndex(clearance => clearance >= 18)
  const [x, y] = slots[openSlot >= 0 ? openSlot : clearances.indexOf(Math.max(...clearances))]
  const size = kind === 'chain' || kind === 'silver-ribbon' ? 46 : kind === 'stud' ? 16 : kind === 'butterfly' ? 34 : 24
  return { kind, x, y, size, angle: 0 }
}

export function bound(value: number, min: number, max: number) {
  return Math.max(min, Math.min(max, Math.round(value)))
}

export function readOrnaments(value: unknown): NailOrnament[] | undefined {
  if (!Array.isArray(value)) return undefined
  const result: NailOrnament[] = []
  for (const item of value) {
    if (!item || !Object.prototype.hasOwnProperty.call(ORNAMENTS, item.kind)) continue
    if (![item.x, item.y, item.size, item.angle].every(Number.isFinite)) continue
    result.push({ kind: item.kind, x: bound(item.x, ORNAMENT_EDGE, 100 - ORNAMENT_EDGE),
      y: bound(item.y, ORNAMENT_EDGE, 100 - ORNAMENT_EDGE),
      ...(item.flip === true ? {flip:true} : {}),
      ...(['gold','silver','rose'].includes(item.tone) ? {tone:item.tone} : {}),
      ...(Number.isSafeInteger(item.group) && item.group > 0 ? {group:item.group} : {}),
      size: bound(item.size, 12, 54), angle: bound(item.angle, -180, 180) })
    if (result.length === ORNAMENT_LIMIT) break
  }
  return result.length ? result : undefined
}
