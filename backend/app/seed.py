from __future__ import annotations
from app.clock import db_now

from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from .config import settings
from .models import (
    AdminUser,
    AssistantThread,
    Color,
    Comment,
    Look,
    Post,
    Report,
    User,
    UserIdentity,
)
from .security import hash_password


COLORS = [
    ("AY-N01", "奶油杏仁", "#E8D2BE", "nude", "gloss"),
    ("AY-N02", "燕麦拿铁", "#D5BBA4", "nude", "gloss"),
    ("AY-N03", "雾光米白", "#F1E5D8", "nude", "pearl"),
    ("AY-N04", "软杏法式", "#E6CCB7", "nude", "french"),
    ("AY-R11", "晨雾玫瑰", "#E1B5B1", "rose", "gloss"),
    ("AY-R12", "干枯玫瑰", "#C78F8C", "rose", "matte"),
    ("AY-R13", "蜜桃冻", "#E9B6AA", "rose", "glitter"),
    ("AY-D21", "勃艮第", "#792D39", "red", "gloss"),
    ("AY-D22", "黑樱桃", "#58212B", "red", "chrome"),
    ("AY-D23", "石榴红", "#A33B47", "red", "gloss"),
    ("AY-C31", "焦糖流沙", "#B77955", "caramel", "cat"),
    ("AY-C32", "焦糖拿铁", "#966044", "caramel", "gloss"),
    ("AY-C33", "蜜糖琥珀", "#C79168", "caramel", "pearl"),
    ("AY-E41", "榛果可可", "#866B55", "earth", "matte"),
    ("AY-E42", "深焙咖啡", "#5B4638", "earth", "gloss"),
    ("AY-G61", "苔原来信", "#7C8A6E", "green", "matte"),
    ("AY-G62", "冷杉", "#586952", "green", "gloss"),
    ("AY-L51", "海盐灰", "#9AA8AE", "cool", "chrome"),
    ("AY-L53", "冰晶银", "#D7DDE0", "cool", "chrome"),
    ("AY-K71", "黑巧", "#342A28", "dark", "gloss"),
    ("AY-K72", "墨紫", "#4E3945", "dark", "cat"),
    ("AY-S81", "香槟金", "#C6A576", "special", "chrome"),
    ("AY-S83", "人鱼泪", "#D9BCC0", "special", "pearl"),
    ("AY-S84", "烟紫猫眼", "#816374", "special", "cat"),
    ("AY-R14", "烟粉贝母", "#D8B7B4", "rose", "pearl"),
    ("AY-D24", "丝绒酒红", "#6A2531", "red", "matte"),
    ("AY-C34", "太妃糖", "#A96F4F", "caramel", "glitter"),
    ("AY-E43", "亚麻燕麦", "#B39A7D", "earth", "matte"),
    ("AY-E44", "琥珀石", "#9A6A45", "earth", "pearl"),
    ("AY-L52", "雾蓝", "#B7C5CB", "cool", "pearl"),
    ("AY-L54", "月影", "#7C8992", "cool", "cat"),
    ("AY-G63", "鼠尾草", "#A6B195", "green", "matte"),
    ("AY-K73", "夜航蓝", "#273039", "dark", "chrome"),
    ("AY-S82", "月光金", "#D9C5A6", "special", "pearl"),
]

NEW_COLORS = [
    ("AY-N05", "透裸樱粉", "#E6BDB1", "nude", "gloss"),
    ("AY-N06", "瓷白贝母", "#F4E9DA", "nude", "pearl"),
    ("AY-N07", "裸杏果冻", "#DDAF98", "nude", "gloss"),
    ("AY-N08", "柔雾粉米", "#DCC3B7", "nude", "matte"),
    ("AY-R15", "蔷薇豆沙", "#BB8389", "rose", "gloss"),
    ("AY-R16", "荔枝薄粉", "#EBC9CE", "rose", "pearl"),
    ("AY-R17", "灰粉芍药", "#B5909B", "rose", "matte"),
    ("AY-D25", "酒红猫眼", "#73283E", "red", "cat"),
    ("AY-D26", "红醋栗", "#AD4552", "red", "gloss"),
    ("AY-L55", "灰紫丁香", "#B5A6BD", "cool", "matte"),
    ("AY-L56", "浅藤紫", "#CDBCD7", "cool", "pearl"),
    ("AY-L57", "雨后蓝灰", "#8298AA", "cool", "gloss"),
    ("AY-L58", "烟青瓷", "#96B4B5", "cool", "cat"),
    ("AY-G64", "雾青玉", "#ADC5B4", "green", "gloss"),
    ("AY-G65", "桉叶灰绿", "#84998F", "green", "matte"),
    ("AY-G66", "深海松石", "#4D7779", "green", "cat"),
    ("AY-C35", "淡茶冻", "#D3A080", "caramel", "gloss"),
    ("AY-E45", "灰褐绒", "#9C8C87", "earth", "matte"),
    ("AY-K74", "暮紫梅", "#57415E", "dark", "gloss"),
    ("AY-S85", "冰莓细闪", "#BE95AB", "special", "glitter"),
    ("AY-N09", "奶霜白", "#FFF7EE", "nude", "gloss"),
    ("AY-N10", "暖瓷米", "#F0DBAF", "nude", "gloss"),
    ("AY-N11", "白茶杏", "#F2CDAF", "nude", "gloss"),
    ("AY-N12", "烟杏裸", "#CA967C", "nude", "gloss"),
    ("AY-N13", "蜜蜡裸棕", "#B48067", "nude", "gloss"),
    ("AY-N14", "陶釉裸粉", "#A9766B", "nude", "gloss"),
    ("AY-R18", "浅雾藕", "#E3C2D4", "rose", "gloss"),
    ("AY-R19", "淡藕粉", "#CA9FB7", "rose", "gloss"),
    ("AY-R20", "玫瑰奶茶", "#A86B72", "rose", "gloss"),
    ("AY-R21", "莓茶豆沙", "#92505E", "rose", "gloss"),
    ("AY-R22", "冷调树莓", "#BC6387", "rose", "gloss"),
    ("AY-R23", "杜鹃粉", "#D96991", "rose", "gloss"),
    ("AY-D27", "正红漆", "#C82E39", "red", "gloss"),
    ("AY-D28", "烤番茄", "#D65445", "red", "gloss"),
    ("AY-D29", "砖釉红", "#A14E3A", "red", "gloss"),
    ("AY-D30", "桑椹酒红", "#793E56", "red", "gloss"),
    ("AY-D31", "深红黑莓", "#511C39", "red", "gloss"),
    ("AY-D32", "枣泥红", "#884938", "red", "gloss"),
    ("AY-C36", "浅蜂蜜", "#E2B775", "caramel", "gloss"),
    ("AY-C37", "奶栗棕", "#BA926F", "caramel", "gloss"),
    ("AY-C38", "烟烤糖", "#87543D", "caramel", "gloss"),
    ("AY-C39", "深焦糖", "#704530", "caramel", "gloss"),
    ("AY-C40", "南瓜糖", "#CB8250", "caramel", "gloss"),
    ("AY-E46", "灰咖褐", "#746465", "earth", "gloss"),
    ("AY-E47", "浅驼灰", "#A79A89", "earth", "gloss"),
    ("AY-E48", "杏仁深灰", "#60564D", "earth", "gloss"),
    ("AY-L59", "雾蓝白", "#E1ECED", "cool", "gloss"),
    ("AY-L60", "冰湖蓝", "#9DC2D5", "cool", "gloss"),
    ("AY-L61", "蓝石板", "#667C99", "cool", "gloss"),
    ("AY-L62", "冷调钢蓝", "#4C667D", "cool", "gloss"),
    ("AY-L63", "雾莓紫", "#8E789F", "cool", "gloss"),
    ("AY-L64", "深钴蓝", "#40597F", "cool", "gloss"),
    ("AY-N15", "透裸樱雾", "#DFA7AD", "nude", "gloss"),
    ("AY-N16", "蜜桃透粉", "#F2B8AE", "nude", "gloss"),
    ("AY-N17", "奶杏果冻", "#E8B6A0", "nude", "gloss"),
    ("AY-R24", "烟粉丝绒", "#A87885", "rose", "matte"),
    ("AY-R25", "玫瑰细闪", "#D38B99", "rose", "glitter"),
    ("AY-L65", "暮莓紫", "#702D55", "cool", "cat"),
    ("AY-L66", "莓酒紫", "#51263D", "cool", "cat"),
    ("AY-L67", "雾兰紫", "#9D6CA8", "cool", "pearl"),
    ("AY-L68", "玫紫磁光", "#B14A96", "cool", "cat"),
    ("AY-L69", "黑樱梅", "#431C3F", "cool", "gloss"),
    ("AY-S86", "香槟粉金", "#C89B89", "special", "chrome"),
    ("AY-S87", "烟银镜面", "#A79BA3", "special", "chrome"),
    ("AY-S88", "柔玫金", "#BA8785", "special", "chrome"),
    ("AY-S89", "琥珀铜金", "#9F6138", "special", "chrome"),
    ("AY-S90", "米金贝光", "#DFCCAF", "special", "pearl"),
]

NEW_COLOR_CODES = frozenset(color[0] for color in NEW_COLORS)
COLORS += NEW_COLORS


def _nails(primary: str, accent: str, third: str | None = None, finish: str = "cat") -> dict:
    colors = {
        "AY-N03": ("#F1E5D8", "雾光米白", "pearl", "pearl"),
        "AY-R11": ("#E1B5B1", "晨雾玫瑰", "gloss", "none"),
        "AY-D21": ("#792D39", "勃艮第", "gloss", "none"),
        "AY-C31": ("#B77955", "焦糖流沙", "cat", "none"),
        "AY-C32": ("#966044", "焦糖拿铁", "gloss", "none"),
        "AY-E42": ("#5B4638", "深焙咖啡", "gloss", "none"),
        "AY-S81": ("#C6A576", "香槟金", "chrome", "gold"),
        "AY-K71": ("#342A28", "黑巧", "gloss", "none"),
        "AY-K72": ("#4E3945", "墨紫", "cat", "star"),
        "AY-G61": ("#7C8A6E", "苔原来信", "matte", "none"),
        "AY-L51": ("#9AA8AE", "海盐灰", "chrome", "none"),
        "AY-S83": ("#D9BCC0", "人鱼泪", "pearl", "pearl"),
        "AY-L53": ("#D7DDE0", "冰晶银", "chrome", "none"),
        "AY-N02": ("#D5BBA4", "燕麦拿铁", "gloss", "none"),
    }

    def make(code: str, override_finish: str | None = None, decor: str | None = None) -> dict:
        hex_value, name, default_finish, default_decor = colors.get(
            code,
            ("#C79168", "蜜糖琥珀", finish, "none"),
        )
        return {
            "color": {"id": code, "code": code, "name": name, "hex": hex_value},
            "finish": override_finish or default_finish,
            "decor": decor or default_decor,
        }

    right = [
        make(primary, finish),
        make(accent, "french" if accent == "AY-N04" else None),
        make(third or "AY-S81"),
        make(accent, "pearl" if accent == "AY-S83" else None),
        make(primary, "cat"),
    ]
    left = [
        make(primary, finish),
        make(third or "AY-S81"),
        make(accent),
        make(primary, "cat"),
        make("AY-S81", "chrome"),
    ]
    return {"left": left, "right": right}


USERS = [
    ("林晚", "@linwan", "在咖啡、花和指甲之间，认真生活。", "#9B6C56"),
    ("Mia", "@mia.nail", "把每一个普通日子，都过成喜欢的样子。", "#A87565"),
    ("Rina", "@rina.polish", "冷色系爱好者，偶尔也想温柔一下。", "#6E7B83"),
    ("阿梨", "@pear.nails", "在指尖做一点小小的艺术。", "#705448"),
    ("小满", "@xiaoman", "植物、光线和一切缓慢的事物。", "#7A846D"),
    ("Sofia", "@sofia.atelier", "美甲是每天最小的仪式感。", "#71343E"),
    ("桃桃", "@peach.nail", "今天也在收集好看的颜色。", "#B97D77"),
    ("若安", "@roan.nail", "喜欢琥珀、旧物和秋天。", "#9A795C"),
]


POSTS = [
    ("林晚", "焦糖拿铁", "暖棕 · 猫眼 · 杏仁甲", "almond", "AY-C31", "AY-N03", "AY-S81", "把今天的咖啡色调进了指甲里。", ["焦糖", "通勤", "猫眼"], 1120, False),
    ("Mia", "奶油月升", "柔白 · 法式 · 珍珠", "squoval", "AY-N03", "AY-N04", "AY-S83", "今天的指尖是软软的法式，配了一点点珍珠。", ["法式", "通勤", "珍珠"], 1284, True),
    ("Rina", "海盐碎冰", "冷银 · 镜面 · 芭蕾甲", "coffin", "AY-L53", "AY-L51", "AY-S83", "冷银镜面叠一点碎冰感，和冬天的羊毛外套很搭。", ["镜面", "Y2K", "冷调"], 986, False),
    ("阿梨", "黑巧星屑", "黑咖 · 星光 · 短甲", "squoval", "AY-K71", "AY-K72", "AY-S81", "想做一副看起来很酷、但又不是全黑的美甲。", ["暗黑", "短甲", "金箔"], 764, False),
    ("小满", "苔原来信", "鼠尾草 · 磨砂 · 金箔", "almond", "AY-G61", "AY-G62", "AY-N02", "今年最喜欢的一副鼠尾草绿，磨砂质地配一点点金。", ["森系", "磨砂", "秋冬"], 642, False),
    ("Sofia", "勃艮第夜", "酒红 · 镜面 · 长甲", "almond", "AY-D21", "AY-D22", "AY-S81", "酒红镜面是冬天的底气，配一点香槟金。", ["酒红", "显白", "婚礼"], 1532, False),
    ("桃桃", "春日絮语", "玫瑰 · 珠光 · 手绘", "squoval", "AY-R11", "AY-R13", "AY-S83", "把春天留在指尖，低饱和玫瑰配珠光。", ["玫瑰", "珠光", "约会"], 521, False),
    ("若安", "琥珀时光", "蜂蜜 · 贝母 · 秋日", "coffin", "AY-C33", "AY-N02", "AY-S81", "秋天是属于琥珀色的，像被阳光照过。", ["琥珀", "贝母", "秋冬"], 873, False),
]


def seed_colors(db: Session) -> None:
    for index, (code, name, hex_value, family, finish) in enumerate(COLORS):
        color = db.query(Color).filter(Color.code == code).first()
        if not color:
            db.add(
                Color(
                    code=code,
                    name=name,
                    hex=hex_value,
                    color_family=family,
                    finish=finish,
                    sort_order=index,
                    is_new=code in NEW_COLOR_CODES,
                )
            )


def seed_database(db: Session) -> None:
    existing_admin = db.query(AdminUser).filter(AdminUser.username == settings.admin_username).first()
    if not existing_admin:
        db.add(
            AdminUser(
                username=settings.admin_username,
                password_hash=hash_password(settings.admin_password),
                display_name=settings.admin_display_name,
            )
        )

    seed_colors(db)

    if db.query(User).count() == 0:
        users: dict[str, User] = {}
        for nickname, handle, bio, _tone in USERS:
            user = User(nickname=nickname, handle=handle, bio=bio, generation_quota=3)
            db.add(user)
            db.flush()
            users[nickname] = user
            db.add(UserIdentity(user_id=user.id, provider="seed", openid=f"seed-{user.id}"))
        db.flush()

        now = db_now()
        for i, (author, name, subtitle, shape, primary, accent, third, caption, tags, likes, featured) in enumerate(POSTS):
            owner = users.get(author) or users["林晚"]
            look = Look(
                user_id=owner.id,
                name=name,
                subtitle=subtitle,
                shape=shape,
                nails=_nails(primary, accent, third),
                status="published",
                source="curated",
                created_at=now - timedelta(days=i),
            )
            db.add(look)
            db.flush()
            post = Post(
                user_id=owner.id,
                look_id=look.id,
                title=name,
                caption=caption,
                tags=tags,
                status="published",
                visibility="public",
                featured=featured,
                like_count=likes,
                comment_count=0,
                favorite_count=max(20, likes // 6),
                embedding_status="pending",
                indexed_at=now - timedelta(hours=2) if i < 6 else None,
                created_at=now - timedelta(days=i),
            )
            db.add(post)
            db.flush()

        first_post = db.query(Post).filter(Post.status == "published").first()
        if first_post:
            db.add(
                Comment(
                    post_id=first_post.id,
                    user_id=users["桃桃"].id,
                    content="这个配色好温柔，已加入下一次美甲清单。",
                    created_at=now - timedelta(minutes=42),
                )
            )
            db.add(
                Comment(
                    post_id=first_post.id,
                    user_id=users["小满"].id,
                    content="方圆甲真的显手好看，学到了。",
                    created_at=now - timedelta(minutes=18),
                )
            )
            db.add(
                Report(
                    reporter_user_id=users["若安"].id,
                    target_type="post",
                    target_id=first_post.id,
                    reason="测试举报：请确认评论内容是否符合社区规范。",
                    status="pending",
                )
            )

        db.add(
            AssistantThread(
                user_id=users["林晚"].id,
                title="黄皮适合什么秋冬色？",
                status="active",
                created_at=now - timedelta(hours=3),
            )
        )

    db.commit()
