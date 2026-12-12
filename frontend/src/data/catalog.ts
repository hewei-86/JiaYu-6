import type { DecorId, Finish, NailShape, Polish, SkinToneId } from '../types'

export const FINISH_ORDER: Finish[] = ["gloss", "cat", "matte", "french", "chrome", "pearl", "glitter"]
export const FINISH_META: Record<Finish, {label:string; hint:string}> = {"gloss": {"label": "亮面", "hint": "通透光泽"}, "cat": {"label": "猫眼", "hint": "磁光流线"}, "matte": {"label": "磨砂", "hint": "绒雾质感"}, "french": {"label": "法式", "hint": "柔和微笑线"}, "chrome": {"label": "镜面", "hint": "金属偏光"}, "pearl": {"label": "贝母", "hint": "珠光云母"}, "glitter": {"label": "碎钻", "hint": "细闪星河"}}

export const SHAPE_META: Record<NailShape, { label: string; note: string }> = {
  almond: { label: '杏仁', note: '显手长' },
  squoval: { label: '方圆', note: '自然耐看' },
  square: { label: '方形', note: '利落时髦' },
  coffin: { label: '芭蕾', note: '轻盈修长' },
}

export const SHAPE_ORDER: NailShape[] = ['almond', 'squoval', 'square', 'coffin']

export const DECOR_META: Record<DecorId, string> = {
  none: '无',
  pearl: '珍珠',
  gold: '金箔',
  star: '星芒',
  line: '线条',
}


export const COLOR_FAMILY_ORDER = ['all', 'magnet', 'nude', 'rose', 'red', 'caramel', 'earth', 'cool', 'green', 'dark', 'special']

export const COLOR_FAMILY_LABEL: Record<string, string> = {
  magnet: '磁光猫眼',
  all: '全部',
  nude: '裸色',
  rose: '玫瑰',
  red: '红色',
  caramel: '焦糖',
  earth: '大地',
  cool: '冷调',
  green: '绿色',
  dark: '深色',
  special: '特别',
}

export const COLORS: Polish[] = [
  {"id": "mag-0", "code": "AY-MG01", "name": "蔷薇酒", "family": "magnet", "hex": "#822844", "finish": "cat"},
  {"id": "mag-1", "code": "AY-MG02", "name": "黑松露", "family": "magnet", "hex": "#402933", "finish": "cat"},
  {"id": "mag-2", "code": "AY-MG03", "name": "海松绿", "family": "magnet", "hex": "#19504b", "finish": "cat"},
  {"id": "mag-3", "code": "AY-MG04", "name": "冰樱", "family": "magnet", "hex": "#e5b5bf", "finish": "cat"},
  {"id": "mag-4", "code": "AY-MG05", "name": "水蓝雾", "family": "magnet", "hex": "#a2cadd", "finish": "cat"},
  {"id": "mag-5", "code": "AY-MG06", "name": "冻葡萄", "family": "magnet", "hex": "#b4a6ce", "finish": "cat"},
  {"id": "mag-6", "code": "AY-MG07", "name": "榛果乳", "family": "magnet", "hex": "#995d49", "finish": "cat"},
  {"id": "mag-7", "code": "AY-MG08", "name": "裸杏丝", "family": "magnet", "hex": "#c39280", "finish": "cat"},
  {"id": "mag-8", "code": "AY-MG09", "name": "香槟缎", "family": "magnet", "hex": "#b49064", "finish": "cat"},
  {"id": "mag-9", "code": "AY-MG10", "name": "星海", "family": "magnet", "hex": "#182345", "finish": "cat"},
  {"id": "mag-10", "code": "AY-MG11", "name": "夜莓", "family": "magnet", "hex": "#48234b", "finish": "cat"},
  {"id": "mag-11", "code": "AY-MG12", "name": "靛青", "family": "magnet", "hex": "#293671", "finish": "cat"},
  {"id": "mag-12", "code": "AY-MG13", "name": "月桂粉", "family": "magnet", "hex": "#c4899b", "finish": "cat"},
  {"id": "mag-13", "code": "AY-MG14", "name": "月白", "family": "magnet", "hex": "#c3bdba", "finish": "cat"},
  {"id": "mag-14", "code": "AY-MG15", "name": "雾紫", "family": "magnet", "hex": "#877397", "finish": "cat"},
  {"id": "mag-15", "code": "AY-MG16", "name": "北极光", "family": "magnet", "hex": "#395781", "finish": "cat"},
  {"id": "mag-16", "code": "AY-MG17", "name": "青提蓝", "family": "magnet", "hex": "#317d82", "finish": "cat"},
  {"id": "mag-17", "code": "AY-MG18", "name": "虹彩紫", "family": "magnet", "hex": "#854e89", "finish": "cat"},
  {"id": "mag-18", "code": "AY-MG19", "name": "蜜桃水", "family": "magnet", "hex": "#e09a83", "finish": "cat"},
  {"id": "mag-19", "code": "AY-MG20", "name": "玫瑰露", "family": "magnet", "hex": "#c67282", "finish": "cat"},
  {"id": "mag-20", "code": "AY-MG21", "name": "湖心", "family": "magnet", "hex": "#4f96aa", "finish": "cat"},
  {"id": "mag-21", "code": "AY-MG22", "name": "奶杏尖", "family": "magnet", "hex": "#debba2", "finish": "cat"},
  {"id": "mag-22", "code": "AY-MG23", "name": "豆沙尖", "family": "magnet", "hex": "#b67777", "finish": "cat"},
  {"id": "mag-23", "code": "AY-MG24", "name": "透茶尖", "family": "magnet", "hex": "#98674e", "finish": "cat"},
  {"id": "nude-01", "code": "AY-N01", "name": "奶油杏仁", "family": "nude", "hex": "#E8D2BE", "finish": "gloss"},
  {"id": "nude-02", "code": "AY-N02", "name": "燕麦拿铁", "family": "nude", "hex": "#D5BBA4", "finish": "gloss"},
  {"id": "nude-03", "code": "AY-N03", "name": "雾光米白", "family": "nude", "hex": "#F1E5D8", "finish": "pearl"},
  {"id": "nude-04", "code": "AY-N04", "name": "软杏法式", "family": "nude", "hex": "#E6CCB7", "finish": "french"},
  {"id": "rose-01", "code": "AY-R11", "name": "晨雾玫瑰", "family": "rose", "hex": "#E1B5B1", "finish": "gloss"},
  {"id": "rose-02", "code": "AY-R12", "name": "干枯玫瑰", "family": "rose", "hex": "#C78F8C", "finish": "matte"},
  {"id": "rose-03", "code": "AY-R13", "name": "蜜桃冻", "family": "rose", "hex": "#E9B6AA", "finish": "glitter"},
  {"id": "rose-04", "code": "AY-R14", "name": "烟粉贝母", "family": "rose", "hex": "#D8B7B4", "finish": "pearl"},
  {"id": "red-01", "code": "AY-D21", "name": "勃艮第", "family": "red", "hex": "#792D39", "finish": "gloss"},
  {"id": "red-02", "code": "AY-D22", "name": "黑樱桃", "family": "red", "hex": "#58212B", "finish": "chrome"},
  {"id": "red-03", "code": "AY-D23", "name": "石榴红", "family": "red", "hex": "#A33B47", "finish": "gloss"},
  {"id": "red-04", "code": "AY-D24", "name": "丝绒酒红", "family": "red", "hex": "#6A2531", "finish": "matte"},
  {"id": "caramel-01", "code": "AY-C31", "name": "焦糖流沙", "family": "caramel", "hex": "#B77955", "finish": "cat"},
  {"id": "caramel-02", "code": "AY-C32", "name": "栗棕拿铁", "family": "caramel", "hex": "#966044", "finish": "gloss"},
  {"id": "caramel-03", "code": "AY-C33", "name": "蜜糖琥珀", "family": "caramel", "hex": "#C79168", "finish": "pearl"},
  {"id": "caramel-04", "code": "AY-C34", "name": "太妃糖", "family": "caramel", "hex": "#A96F4F", "finish": "glitter"},
  {"id": "earth-01", "code": "AY-E41", "name": "榛果可可", "family": "earth", "hex": "#866B55", "finish": "matte"},
  {"id": "earth-02", "code": "AY-E42", "name": "深焙咖啡", "family": "earth", "hex": "#5B4638", "finish": "gloss"},
  {"id": "earth-03", "code": "AY-E43", "name": "亚麻燕麦", "family": "earth", "hex": "#B39A7D", "finish": "matte"},
  {"id": "earth-04", "code": "AY-E44", "name": "琥珀石", "family": "earth", "hex": "#9A6A45", "finish": "pearl"},
  {"id": "cool-01", "code": "AY-L51", "name": "海盐灰", "family": "cool", "hex": "#9AA8AE", "finish": "chrome"},
  {"id": "cool-02", "code": "AY-L52", "name": "雾蓝", "family": "cool", "hex": "#B7C5CB", "finish": "pearl"},
  {"id": "cool-03", "code": "AY-L53", "name": "冰晶银", "family": "cool", "hex": "#D7DDE0", "finish": "chrome"},
  {"id": "cool-04", "code": "AY-L54", "name": "月影", "family": "cool", "hex": "#7C8992", "finish": "cat"},
  {"id": "green-01", "code": "AY-G61", "name": "苔原来信", "family": "green", "hex": "#7C8A6E", "finish": "matte"},
  {"id": "green-02", "code": "AY-G62", "name": "冷杉", "family": "green", "hex": "#586952", "finish": "gloss"},
  {"id": "green-03", "code": "AY-G63", "name": "鼠尾草", "family": "green", "hex": "#A6B195", "finish": "matte"},
  {"id": "dark-01", "code": "AY-K71", "name": "黑巧", "family": "dark", "hex": "#342A28", "finish": "gloss"},
  {"id": "dark-02", "code": "AY-K72", "name": "墨紫", "family": "dark", "hex": "#4E3945", "finish": "cat"},
  {"id": "dark-03", "code": "AY-K73", "name": "夜航蓝", "family": "dark", "hex": "#273039", "finish": "chrome"},
  {"id": "special-01", "code": "AY-S81", "name": "香槟金", "family": "special", "hex": "#C6A576", "finish": "chrome"},
  {"id": "special-02", "code": "AY-S82", "name": "月光金", "family": "special", "hex": "#D9C5A6", "finish": "pearl"},
  {"id": "special-03", "code": "AY-S83", "name": "人鱼泪", "family": "special", "hex": "#D9BCC0", "finish": "pearl"},
  {"id": "special-04", "code": "AY-S84", "name": "烟紫猫眼", "family": "special", "hex": "#816374", "finish": "cat"},
  {"id": "nude-05", "code": "AY-N05", "name": "透裸樱粉", "family": "nude", "hex": "#E6BDB1", "finish": "gloss"},
  {"id": "nude-06", "code": "AY-N06", "name": "瓷白贝母", "family": "nude", "hex": "#F4E9DA", "finish": "pearl"},
  {"id": "nude-07", "code": "AY-N07", "name": "裸杏果冻", "family": "nude", "hex": "#DDAF98", "finish": "gloss"},
  {"id": "nude-08", "code": "AY-N08", "name": "柔雾粉米", "family": "nude", "hex": "#DCC3B7", "finish": "matte"},
  {"id": "rose-05", "code": "AY-R15", "name": "蔷薇豆沙", "family": "rose", "hex": "#BB8389", "finish": "gloss"},
  {"id": "rose-06", "code": "AY-R16", "name": "荔枝薄粉", "family": "rose", "hex": "#EBC9CE", "finish": "pearl"},
  {"id": "rose-07", "code": "AY-R17", "name": "灰粉芍药", "family": "rose", "hex": "#B5909B", "finish": "matte"},
  {"id": "red-05", "code": "AY-D25", "name": "酒红猫眼", "family": "red", "hex": "#73283E", "finish": "cat"},
  {"id": "red-06", "code": "AY-D26", "name": "红醋栗", "family": "red", "hex": "#AD4552", "finish": "gloss"},
  {"id": "cool-05", "code": "AY-L55", "name": "灰紫丁香", "family": "cool", "hex": "#B5A6BD", "finish": "matte"},
  {"id": "cool-06", "code": "AY-L56", "name": "浅藤紫", "family": "cool", "hex": "#CDBCD7", "finish": "pearl"},
  {"id": "cool-07", "code": "AY-L57", "name": "雨后蓝灰", "family": "cool", "hex": "#8298AA", "finish": "gloss"},
  {"id": "cool-08", "code": "AY-L58", "name": "烟青瓷", "family": "cool", "hex": "#96B4B5", "finish": "cat"},
  {"id": "green-04", "code": "AY-G64", "name": "雾青玉", "family": "green", "hex": "#ADC5B4", "finish": "gloss"},
  {"id": "green-05", "code": "AY-G65", "name": "桉叶灰绿", "family": "green", "hex": "#84998F", "finish": "matte"},
  {"id": "green-06", "code": "AY-G66", "name": "深海松石", "family": "green", "hex": "#4D7779", "finish": "cat"},
  {"id": "caramel-05", "code": "AY-C35", "name": "淡茶冻", "family": "caramel", "hex": "#D3A080", "finish": "gloss"},
  {"id": "earth-05", "code": "AY-E45", "name": "灰褐绒", "family": "earth", "hex": "#9C8C87", "finish": "matte"},
  {"id": "dark-04", "code": "AY-K74", "name": "暮紫梅", "family": "dark", "hex": "#57415E", "finish": "gloss"},
  {"id": "special-05", "code": "AY-S85", "name": "冰莓细闪", "family": "special", "hex": "#BE95AB", "finish": "glitter"},
  {"id": "nude-15", "code": "AY-N15", "name": "透裸樱雾", "family": "nude", "hex": "#DFA7AD", "finish": "gloss"},
  {"id": "nude-16", "code": "AY-N16", "name": "蜜桃透粉", "family": "nude", "hex": "#F2B8AE", "finish": "gloss"},
  {"id": "nude-17", "code": "AY-N17", "name": "奶杏果冻", "family": "nude", "hex": "#E8B6A0", "finish": "gloss"},
  {"id": "rose-14", "code": "AY-R24", "name": "烟粉丝绒", "family": "rose", "hex": "#A87885", "finish": "matte"},
  {"id": "rose-15", "code": "AY-R25", "name": "玫瑰细闪", "family": "rose", "hex": "#D38B99", "finish": "glitter"},
  {"id": "cool-15", "code": "AY-L65", "name": "暮莓紫", "family": "cool", "hex": "#702D55", "finish": "cat"},
  {"id": "cool-16", "code": "AY-L66", "name": "莓酒紫", "family": "cool", "hex": "#51263D", "finish": "cat"},
  {"id": "cool-17", "code": "AY-L67", "name": "雾兰紫", "family": "cool", "hex": "#9D6CA8", "finish": "pearl"},
  {"id": "cool-18", "code": "AY-L68", "name": "玫紫磁光", "family": "cool", "hex": "#B14A96", "finish": "cat"},
  {"id": "cool-19", "code": "AY-L69", "name": "黑樱梅", "family": "cool", "hex": "#431C3F", "finish": "gloss"},
  {"id": "special-06", "code": "AY-S86", "name": "香槟粉金", "family": "special", "hex": "#C89B89", "finish": "chrome"},
  {"id": "special-07", "code": "AY-S87", "name": "烟银镜面", "family": "special", "hex": "#A79BA3", "finish": "chrome"},
  {"id": "special-08", "code": "AY-S88", "name": "柔玫金", "family": "special", "hex": "#BA8785", "finish": "chrome"},
  {"id": "special-09", "code": "AY-S89", "name": "琥珀铜金", "family": "special", "hex": "#9F6138", "finish": "chrome"},
  {"id": "special-10", "code": "AY-S90", "name": "米金贝光", "family": "special", "hex": "#DFCCAF", "finish": "pearl"},
  {"id": "nude-09", "code": "AY-N09", "name": "奶霜白", "family": "nude", "hex": "#FFF7EE", "finish": "gloss"},
  {"id": "nude-10", "code": "AY-N10", "name": "暖瓷米", "family": "nude", "hex": "#F0DBAF", "finish": "gloss"},
  {"id": "nude-11", "code": "AY-N11", "name": "白茶杏", "family": "nude", "hex": "#F2CDAF", "finish": "gloss"},
  {"id": "nude-12", "code": "AY-N12", "name": "烟杏裸", "family": "nude", "hex": "#CA967C", "finish": "gloss"},
  {"id": "nude-13", "code": "AY-N13", "name": "蜜蜡裸棕", "family": "nude", "hex": "#B48067", "finish": "gloss"},
  {"id": "nude-14", "code": "AY-N14", "name": "陶釉裸粉", "family": "nude", "hex": "#A9766B", "finish": "gloss"},
  {"id": "rose-08", "code": "AY-R18", "name": "浅雾藕", "family": "rose", "hex": "#E3C2D4", "finish": "gloss"},
  {"id": "rose-09", "code": "AY-R19", "name": "淡藕粉", "family": "rose", "hex": "#CA9FB7", "finish": "gloss"},
  {"id": "rose-10", "code": "AY-R20", "name": "玫瑰奶茶", "family": "rose", "hex": "#A86B72", "finish": "gloss"},
  {"id": "rose-11", "code": "AY-R21", "name": "莓茶豆沙", "family": "rose", "hex": "#92505E", "finish": "gloss"},
  {"id": "rose-12", "code": "AY-R22", "name": "冷调树莓", "family": "rose", "hex": "#BC6387", "finish": "gloss"},
  {"id": "rose-13", "code": "AY-R23", "name": "杜鹃粉", "family": "rose", "hex": "#D96991", "finish": "gloss"},
  {"id": "red-07", "code": "AY-D27", "name": "正红漆", "family": "red", "hex": "#C82E39", "finish": "gloss"},
  {"id": "red-08", "code": "AY-D28", "name": "烤番茄", "family": "red", "hex": "#D65445", "finish": "gloss"},
  {"id": "red-09", "code": "AY-D29", "name": "砖釉红", "family": "red", "hex": "#A14E3A", "finish": "gloss"},
  {"id": "red-10", "code": "AY-D30", "name": "桑椹酒红", "family": "red", "hex": "#793E56", "finish": "gloss"},
  {"id": "red-11", "code": "AY-D31", "name": "深红黑莓", "family": "red", "hex": "#511C39", "finish": "gloss"},
  {"id": "red-12", "code": "AY-D32", "name": "枣泥红", "family": "red", "hex": "#884938", "finish": "gloss"},
  {"id": "caramel-06", "code": "AY-C36", "name": "浅蜂蜜", "family": "caramel", "hex": "#E2B775", "finish": "gloss"},
  {"id": "caramel-07", "code": "AY-C37", "name": "奶栗棕", "family": "caramel", "hex": "#BA926F", "finish": "gloss"},
  {"id": "caramel-08", "code": "AY-C38", "name": "烟烤糖", "family": "caramel", "hex": "#87543D", "finish": "gloss"},
  {"id": "caramel-09", "code": "AY-C39", "name": "深焦糖", "family": "caramel", "hex": "#704530", "finish": "gloss"},
  {"id": "caramel-10", "code": "AY-C40", "name": "南瓜糖", "family": "caramel", "hex": "#CB8250", "finish": "gloss"},
  {"id": "earth-06", "code": "AY-E46", "name": "灰咖褐", "family": "earth", "hex": "#746465", "finish": "gloss"},
  {"id": "earth-07", "code": "AY-E47", "name": "浅驼灰", "family": "earth", "hex": "#A79A89", "finish": "gloss"},
  {"id": "earth-08", "code": "AY-E48", "name": "杏仁深灰", "family": "earth", "hex": "#60564D", "finish": "gloss"},
  {"id": "cool-09", "code": "AY-L59", "name": "雾蓝白", "family": "cool", "hex": "#E1ECED", "finish": "gloss"},
  {"id": "cool-10", "code": "AY-L60", "name": "冰湖蓝", "family": "cool", "hex": "#9DC2D5", "finish": "gloss"},
  {"id": "cool-11", "code": "AY-L61", "name": "蓝石板", "family": "cool", "hex": "#667C99", "finish": "gloss"},
  {"id": "cool-12", "code": "AY-L62", "name": "冷调钢蓝", "family": "cool", "hex": "#4C667D", "finish": "gloss"},
  {"id": "cool-13", "code": "AY-L63", "name": "雾莓紫", "family": "cool", "hex": "#8E789F", "finish": "gloss"},
  {"id": "cool-14", "code": "AY-L64", "name": "深钴蓝", "family": "cool", "hex": "#40597F", "finish": "gloss"}
]
export const COLOR_MAP: Record<string, Polish> = Object.fromEntries(COLORS.map(c => [c.id,c]))
export const VIDEO_SAMPLE_COLORS = ["nude-15", "nude-16", "nude-17", "rose-14", "rose-15", "cool-15", "cool-16", "cool-17", "cool-18", "cool-19", "special-06", "special-07", "special-08", "special-09", "special-10"].map(id => COLOR_MAP[id])
export const ATELIER_COLORS = ["nude-15", "nude-16", "nude-17", "rose-14", "rose-15", "cool-15", "cool-16", "cool-17", "cool-18", "cool-19", "special-06", "special-07", "special-08", "special-09", "special-10", "nude-09", "nude-10", "nude-11", "nude-12", "nude-13", "nude-14", "rose-08", "rose-09", "rose-10", "rose-11", "rose-12", "rose-13", "red-07", "red-08", "red-09", "red-10", "red-11", "red-12", "caramel-06", "caramel-07", "caramel-08", "caramel-09", "caramel-10", "earth-06", "earth-07", "earth-08", "cool-09", "cool-10", "cool-11", "cool-12", "cool-13", "cool-14"].map(id => COLOR_MAP[id])
export const NEW_COLORS = ["nude-05", "nude-06", "nude-07", "nude-08", "rose-05", "rose-06", "rose-07", "red-05", "red-06", "cool-05", "cool-06", "cool-07", "cool-08", "green-04", "green-05", "green-06", "caramel-05", "earth-05", "dark-04", "special-05", "nude-15", "nude-16", "nude-17", "rose-14", "rose-15", "cool-15", "cool-16", "cool-17", "cool-18", "cool-19", "special-06", "special-07", "special-08", "special-09", "special-10", "nude-09", "nude-10", "nude-11", "nude-12", "nude-13", "nude-14", "rose-08", "rose-09", "rose-10", "rose-11", "rose-12", "rose-13", "red-07", "red-08", "red-09", "red-10", "red-11", "red-12", "caramel-06", "caramel-07", "caramel-08", "caramel-09", "caramel-10", "earth-06", "earth-07", "earth-08", "cool-09", "cool-10", "cool-11", "cool-12", "cool-13", "cool-14"].map(id => COLOR_MAP[id])
export const MAGNET_COLORS = ["mag-0", "mag-1", "mag-2", "mag-3", "mag-4", "mag-5", "mag-6", "mag-7", "mag-8", "mag-9", "mag-10", "mag-11", "mag-12", "mag-13", "mag-14", "mag-15", "mag-16", "mag-17", "mag-18", "mag-19", "mag-20", "mag-21", "mag-22", "mag-23"].map(id => COLOR_MAP[id])

export const SKIN_TONES: Array<{ id: SkinToneId; label: string; image: string; dot: string }> = [
  { id: 'porcelain', label: '瓷白', image: '/static/hand-porcelain.png', dot: '#E7C4AC' },
  { id: 'honey', label: '暖蜜', image: '/static/hand-honey.png', dot: '#D3A17C' },
  { id: 'amber', label: '琥珀', image: '/static/hand-amber.png', dot: '#A96D4D' },
]

export interface ArtTheme {
  bg: string
  ink: string
  muted: string
  accent: string
  halo: string
  label: string
}

export const ART_THEMES: Record<string, ArtTheme> = {
  sand: {
    bg: 'linear-gradient(148deg, #F0E2D2 0%, #E2CBB6 52%, #D2B69F 100%)',
    ink: '#3E2C22',
    muted: 'rgba(62, 44, 34, .55)',
    accent: '#9F6B45',
    halo: 'rgba(255, 249, 240, .45)',
    label: 'CARAMEL STUDY',
  },
  blush: {
    bg: 'linear-gradient(145deg, #F5E7DF 0%, #EACFC5 52%, #DDB7AD 100%)',
    ink: '#472F2B',
    muted: 'rgba(71, 47, 43, .55)',
    accent: '#A86C62',
    halo: 'rgba(255, 249, 242, .5)',
    label: 'CREAM BLUSH',
  },
  cocoa: {
    bg: 'linear-gradient(145deg, #4B3832 0%, #33251F 56%, #241A15 100%)',
    ink: '#F6EBDD',
    muted: 'rgba(246, 235, 221, .5)',
    accent: '#D6B281',
    halo: 'rgba(218, 189, 150, .16)',
    label: 'BITTER SWEET',
  },
  ice: {
    bg: 'linear-gradient(145deg, #EDF1F2 0%, #D8E1E4 50%, #BECBD0 100%)',
    ink: '#2C3A40',
    muted: 'rgba(44, 58, 64, .5)',
    accent: '#6E858E',
    halo: 'rgba(255, 255, 255, .55)',
    label: 'SEA SALT',
  },
  sage: {
    bg: 'linear-gradient(145deg, #E5E6D9 0%, #CFD3BD 52%, #B8BFA5 100%)',
    ink: '#38402F',
    muted: 'rgba(56, 64, 47, .52)',
    accent: '#6D7A5C',
    halo: 'rgba(250, 249, 239, .42)',
    label: 'GARDEN LETTER',
  },
  wine: {
    bg: 'linear-gradient(145deg, #5D2B34 0%, #401F27 55%, #2B151B 100%)',
    ink: '#F4E6DA',
    muted: 'rgba(244, 230, 218, .52)',
    accent: '#C89B78',
    halo: 'rgba(206, 158, 120, .18)',
    label: 'VELVET NIGHT',
  },
  lavender: {
    bg: 'linear-gradient(145deg, #EEE8E8 0%, #DDD3D8 50%, #C6B8BF 100%)',
    ink: '#3A3034',
    muted: 'rgba(58, 48, 52, .5)',
    accent: '#8C707B',
    halo: 'rgba(255, 251, 248, .45)',
    label: 'SOFT FOCUS',
  },
  porcelain: {
    bg: 'linear-gradient(145deg, #F8F0E6 0%, #EADCCB 52%, #D6C1AC 100%)',
    ink: '#3C2D24',
    muted: 'rgba(60, 45, 36, .5)',
    accent: '#A37A5A',
    halo: 'rgba(255, 252, 246, .5)',
    label: 'PORCELAIN',
  },
}
