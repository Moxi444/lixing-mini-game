# -*- coding: utf-8 -*-
"""
settings.py
===========
这个文件只放“全局配置”：窗口大小、颜色、字体、游戏状态常量、英雄技能表。

新手提示：
1. 这里不写具体游戏流程，流程在 game_states.py。
2. 这里也不写主循环，主循环在 main.py。
3. 技能配置全部集中在 HEROES 字典里，想改伤害、冷却、帧动画，优先改这里。
"""

import os  # os 用来检查字体文件是否存在

import pygame  # pygame.font 负责加载字体、渲染文字


# ============================================================
# 一、窗口与循环基础配置
# ============================================================

SCREEN_WIDTH = 800   # 游戏窗口宽度，单位：像素
SCREEN_HEIGHT = 600  # 游戏窗口高度，单位：像素
FPS = 60             # 主循环每秒最多刷新 60 次

# 角色最大血量。原来 100 太少，几下就打完了。
# 改成 300 后，普通拳要 15 下才打死，大招也要 3 下，对战更耐玩。
MAX_HP = 300

# 跳跃与重力参数。角色脚底 y 越小表示跳得越高。
GROUND_Y = 500         # 地面高度：角色脚底落在这里
GRAVITY = 1800         # 重力加速度，像素/秒²，越大下落越快
JUMP_SPEED = 640       # 起跳初速度，向上为负；跳更高，躲低位攻击更容易
MAX_JUMPS = 2          # 最多跳几次：2 表示可以二段跳
CEILING_Y = 120        # 天花板，防止跳太高飞出屏幕


# ============================================================
# 二、颜色配置
# Pygame 的颜色是 (红, 绿, 蓝) 三元组，每个数字范围 0~255。
# ============================================================

BLACK = (0, 0, 0)           # 黑色：背景、描边
WHITE = (255, 255, 255)     # 白色：普通文字
GRAY = (130, 130, 130)      # 灰色：冷却中的提示、不可用状态
DARK_GRAY = (45, 45, 45)    # 深灰：血条背景
YELLOW = (255, 220, 60)     # 黄色：标题、高亮
RED = (230, 55, 55)         # 红色：血条低血量、八神身体主色
GREEN = (70, 220, 110)      # 绿色：健康血条
BLUE = (80, 160, 255)       # 蓝色：能量块、辅助高亮
PURPLE = (170, 80, 230)     # 紫色：大蛇身体主色
ORANGE = (255, 145, 60)     # 橙色：攻击提示
FLESH = (235, 195, 160)     # 肉色：方块人的头部
SHADOW = (20, 20, 20)       # 阴影色

# 下面这些是「背景美化」用到的颜色。
# 依然全部是 pygame.draw 画的色块，没有用到任何图片。
SKY_TOP = (14, 16, 42)       # 夜空顶部：深蓝紫
SKY_BOTTOM = (96, 52, 92)    # 夜空底部：偏暖的紫红，像傍晚
STAR_COLOR = (226, 234, 255) # 星星：淡蓝白
MOON_COLOR = (255, 238, 196) # 月亮本体：暖黄白
MOON_GLOW = (255, 214, 150)  # 月亮外圈光晕：橙色
MOUNTAIN_FAR = (52, 46, 92)  # 远山：偏亮的紫
MOUNTAIN_NEAR = (30, 28, 62) # 近山：更深的紫
CLOUD_COLOR = (120, 84, 128) # 云朵：半透明感的紫灰
GROUND_TOP = (44, 38, 64)    # 地面顶部
GROUND_BOTTOM = (20, 19, 32) # 地面底部
FLOOR_LINE = (86, 74, 112)   # 地面纹理线


# ============================================================
# 三、游戏状态常量
# 用字符串当状态名，方便调试时直接看懂当前处于哪个场景。
# 第一章：开始界面
# 第二章：选取英雄
# 第三章：格斗原型
# 第四章：结束界面
# ============================================================

STATE_START = "start"
STATE_SELECT = "select"
STATE_FIGHT = "fight"
STATE_END = "end"


# 四个技能键。顺序固定为：普通拳、一技能、二技能、三技能。
SKILL_KEYS = ["J", "K", "L", "U"]

# 英雄内部代号。
HERO_IORI = "Iori"
HERO_OROCHI = "Orochi"

# 选择一个英雄后，另一方默认自动使用另一个英雄，保证双方招式不同。
OTHER_HERO = {
    HERO_IORI: HERO_OROCHI,
    HERO_OROCHI: HERO_IORI,
}


# ============================================================
# 四、中文字体配置
# Pygame 默认的 None 字体基本不支持中文，会显示成方块。
# 所以按用户要求，优先加载微软雅黑，其次 simhei.ttf，再尝试 PingFang.ttc，
# 最后才退化为 Pygame 默认字体。
# ============================================================

FONT_PATHS = [
    "C:/Windows/Fonts/msyh.ttc",             # Windows 微软雅黑
    "C:/Windows/Fonts/simhei.ttf",           # Windows 黑体
    "C:/Windows/Fonts/PingFang.ttc",         # 少数 Windows 环境可能装了苹方
    "/System/Library/Fonts/PingFang.ttc",    # macOS 苹方常见路径
    "/Library/Fonts/PingFang.ttc",           # macOS 苹方备用路径
]

_FONT_CACHE = {}  # 字体缓存：同一个字号只加载一次，避免每帧重复读磁盘


def get_font(size):
    """
    根据字号返回一个 Pygame Font 对象。
    会按 FONT_PATHS 的顺序尝试系统中文字体。
    """
    if size in _FONT_CACHE:                # 如果这个字号已经加载过，直接复用
        return _FONT_CACHE[size]           # 这样运行更流畅

    if not pygame.font.get_init():         # 确保字体模块已经初始化
        pygame.font.init()

    for path in FONT_PATHS:                # 依次尝试每一个字体路径
        if os.path.exists(path):           # 只有文件真的存在才尝试加载
            try:
                font = pygame.font.Font(path, size)  # 从指定字体文件创建字体
                _FONT_CACHE[size] = font             # 放进缓存
                return font                          # 加载成功立刻返回
            except Exception:
                pass                                  # 加载失败就继续尝试下一个

    font = pygame.font.Font(None, size)    # 全部失败时使用 Pygame 默认字体
    _FONT_CACHE[size] = font               # 默认字体也缓存起来
    return font                            # 返回字体对象


def render_text(text, size=24, color=WHITE):
    """
    全局统一的文字渲染函数。
    项目里所有中文文字都调用它，确保全部走同一套中文字体回退逻辑。
    """
    font = get_font(size)                  # 取得指定字号的字体
    return font.render(text, True, color)  # True 表示开启抗锯齿，文字更平滑


# ============================================================
# 五、帧动画工具函数
# ------------------------------------------------------------
# 一帧动画就是一个字典，记录头、身体、两条胳膊、两条腿的矩形坐标。
# 坐标格式：(相对 x, 相对 y, 宽, 高)
# 相对原点：角色脚底中心点。
# 例如 head=(-12, -100, 24, 24) 表示头在脚底中心左边 12 像素、上方 100 像素。
#
# 这里生成的是“朝右”的帧数据。
# 绘制时如果角色朝左，game_states.py 会把 x 方向镜像过来。
# ============================================================

BASE_HEAD = (-12, -100, 24, 24)       # 默认头部矩形
BASE_BODY = (-15, -76, 30, 45)        # 默认身体矩形
BASE_FRONT_ARM = (15, -72, 10, 38)    # 默认前手矩形
BASE_BACK_ARM = (-25, -72, 10, 38)    # 默认后手矩形
BASE_FRONT_LEG = (2, -31, 10, 31)     # 默认前腿矩形
BASE_BACK_LEG = (-12, -31, 10, 31)    # 默认后腿矩形


def make_animation_frame(lean=0, jump=0, arm_extend=0, arm_y=0,
                         arm_h=0, point=False, arm_down=0, dx=0,
                         hitbox=None, spawn_projectile=False,
                         charge=False, halo=False):
    """
    根据参数生成一帧攻击动画。
    这样写比手写几十个大字典更清楚，但本质上仍然是“每帧记录头/身体/四肢矩形”。

    参数说明：
    lean             身体前倾像素数，正数表示朝前方移动
    jump             整体上下位移，负数表示跳起来
    arm_extend       前臂向前伸出的像素数
    arm_y            前臂额外上下位移，负数表示抬手
    arm_h            前臂额外高度
    point            True 时变成“手指”细长矩形，用于大蛇的神指
    arm_down         True 风格参数，大于 0 时手臂下砸
    dx               这一帧角色向前移动的像素数，用于前冲类技能
    hitbox           本帧是否生成攻击判定框，None 表示没有
    spawn_projectile 本帧是否生成飞行道具
    charge           本帧是否显示蓄力光环
    halo             本帧是否显示头顶光圈
    """
    head = list(BASE_HEAD)          # 复制默认头部矩形，避免修改原始配置
    body = list(BASE_BODY)          # 复制默认身体矩形
    front_arm = list(BASE_FRONT_ARM)  # 复制默认前手矩形
    back_arm = list(BASE_BACK_ARM)    # 复制默认后手矩形
    front_leg = list(BASE_FRONT_LEG)  # 复制默认前腿矩形
    back_leg = list(BASE_BACK_LEG)    # 复制默认后腿矩形

    if point:                       # 神指：前手变成细长矩形
        front_arm = [15 + arm_extend, -79, 22 + arm_extend, 10]
    elif arm_down:                  # 下砸：前手移到身体下方并变长
        front_arm = [12 + arm_extend // 2, -50 + arm_down, 14 + arm_extend // 2, 52]
    else:                           # 普通出拳/抬手：改变前手长度和高度
        front_arm[0] += arm_extend
        front_arm[2] += arm_extend
        front_arm[1] += arm_y
        front_arm[3] += arm_h

    back_arm[0] -= arm_extend // 3   # 后手轻微向后摆，让动作更像发力
    back_arm[1] += arm_y // 2        # 后手也稍微跟着上下移动

    for rect in (head, body, front_arm, back_arm, front_leg, back_leg):
        rect[0] += lean              # 所有部位整体前倾/后仰
        rect[1] += jump              # 所有部位整体上下移动

    if jump < 0:                     # 跳起来时把腿收一点
        front_leg[1] += 8
        back_leg[1] += 6

    return {
        "head": tuple(head),                       # 头部矩形
        "body": tuple(body),                       # 身体矩形
        "front_arm": tuple(front_arm),             # 前手矩形
        "back_arm": tuple(back_arm),               # 后手矩形
        "front_leg": tuple(front_leg),             # 前腿矩形
        "back_leg": tuple(back_leg),               # 后腿矩形
        "dx": dx,                                  # 本帧前冲位移
        "hitbox": hitbox,                          # 本帧判定框
        "spawn_projectile": spawn_projectile,      # 本帧是否生成飞行道具
        "charge": charge,                          # 本帧是否显示蓄力
        "halo": halo,                              # 本帧是否显示头顶光圈
    }


# ============================================================
# 六、英雄技能配置 HEROES
# ------------------------------------------------------------
# 每个技能都包含：
# name            中文技能名
# damage          伤害值
# cooldown        冷却毫秒数，0 表示无冷却
# frame_duration  每一帧持续多少毫秒
# frames          帧序列，每一帧由 make_animation_frame 生成
# hitbox          技能判定框范围 (前方偏移, 高度偏移, 宽, 高)
# projectile      是否产生飞行道具；None 表示没有，字典表示有
#
# 八神：近身快攻，位移多，距离短。
# 大蛇：中远距离牵制，出招慢，有飞行道具，近身弱。
# ============================================================

# ---------- 八神：判定框常量 ----------
IORI_J_HB = (30, -76, 48, 30)     # 普通拳：近距离小判定
IORI_K_HB = (42, -78, 78, 42)     # 葵花三连：更远的横向判定
IORI_L_HB = (28, -34, 84, 34)     # 八稚女：偏下方的判定框
IORI_U_HB = (45, -84, 125, 55)    # 八酒杯：最远、最大的近身判定

# ---------- 大蛇：判定框常量 ----------
OROCHI_J_HB = (30, -76, 48, 30)   # 普通拳：和八神一样的基础起手
OROCHI_K_HB = (38, -92, 86, 62)   # 阳光普照：中距离大范围判定
OROCHI_L_HB = (55, -80, 140, 16)  # 神指：细长判定，适合远距离偷袭
# 大蛇三技能没有近身判定框，伤害来自 projectile 飞行道具。


HEROES = {
    HERO_IORI: {
        "name": "八神",                         # 显示给玩家看的英雄名
        "color": RED,                           # 方块人身体主色
        "style": "近身快攻：出招快、位移多、距离短",  # 风格说明，可在界面显示
        "skills": {
            "J": {
                "name": "普通拳",
                "damage": 20,
                "cooldown": 0,
                "frame_duration": 60,           # 6 帧 × 60ms = 360ms，出拳很快
                "hitbox": IORI_J_HB,
                "air_ok": True,                 # 空中可用：跳起来也能出拳
                "projectile": None,
                "frames": [
                    make_animation_frame(),
                    make_animation_frame(arm_extend=8),
                    make_animation_frame(arm_extend=22, hitbox=IORI_J_HB),
                    make_animation_frame(arm_extend=36, hitbox=IORI_J_HB),
                    make_animation_frame(arm_extend=22, hitbox=IORI_J_HB),
                    make_animation_frame(arm_extend=0),
                ],
            },
            "K": {
                "name": "葵花三连",
                "damage": 40,
                "cooldown": 1000,               # 1 秒冷却
                "frame_duration": 65,
                "hitbox": IORI_K_HB,
                "air_ok": False,                # 葵花三连要前冲，只能地面放
                "projectile": None,
                "frames": [
                    make_animation_frame(lean=0, dx=0),
                    make_animation_frame(lean=5, arm_extend=18, dx=7, hitbox=IORI_K_HB),
                    make_animation_frame(lean=9, arm_extend=34, dx=9),
                    make_animation_frame(lean=12, arm_extend=46, dx=9, hitbox=IORI_K_HB),
                    make_animation_frame(lean=14, arm_extend=24, dx=7),
                    make_animation_frame(lean=15, arm_extend=48, dx=6, hitbox=IORI_K_HB),
                    make_animation_frame(lean=14, arm_extend=30, dx=4, hitbox=IORI_K_HB),
                    make_animation_frame(lean=10, arm_extend=10, dx=2),
                    make_animation_frame(lean=5, dx=0),
                    make_animation_frame(),
                ],
            },
            "L": {
                "name": "八稚女",
                "damage": 60,
                "cooldown": 2000,               # 2 秒冷却
                "frame_duration": 65,
                "hitbox": IORI_L_HB,
                "air_ok": True,                 # 八稚女本身就是跳跃下砸，空中可放
                "projectile": None,
                "frames": [
                    make_animation_frame(jump=-12, dx=8, arm_extend=6),
                    make_animation_frame(jump=-24, dx=10, arm_extend=12),
                    make_animation_frame(jump=-30, dx=12, arm_extend=18),
                    make_animation_frame(jump=-22, dx=12, arm_extend=20),
                    make_animation_frame(jump=-10, dx=10, arm_down=6),
                    make_animation_frame(jump=0, dx=8, arm_down=24, hitbox=IORI_L_HB),
                    make_animation_frame(dx=5, arm_down=30, hitbox=IORI_L_HB),
                    make_animation_frame(dx=2, arm_down=22, hitbox=IORI_L_HB),
                    make_animation_frame(arm_down=8),
                    make_animation_frame(),
                ],
            },
            "U": {
                "name": "禁千二百十一式·八酒杯",
                "damage": 100,
                "cooldown": 3000,               # 3 秒冷却
                "frame_duration": 70,
                "hitbox": IORI_U_HB,
                "air_ok": False,                # 八酒杯要蓄力前冲，只能地面放
                "projectile": None,
                "frames": [
                    make_animation_frame(charge=True),
                    make_animation_frame(charge=True, arm_y=-4),
                    make_animation_frame(charge=True, arm_y=-8),
                    make_animation_frame(charge=True, arm_y=-12),
                    make_animation_frame(charge=True, arm_y=-14),
                    make_animation_frame(charge=True, arm_y=-16),
                    make_animation_frame(charge=True, arm_y=-18),
                    make_animation_frame(lean=8, dx=14, arm_extend=18, arm_y=-18),
                    make_animation_frame(lean=14, dx=18, arm_extend=42, arm_y=-16,
                                         hitbox=IORI_U_HB),
                    make_animation_frame(lean=18, dx=20, arm_extend=58, arm_y=-12,
                                         hitbox=IORI_U_HB),
                    make_animation_frame(lean=20, dx=20, arm_extend=64, arm_y=-8,
                                         hitbox=IORI_U_HB),
                    make_animation_frame(lean=18, dx=16, arm_extend=58, arm_y=-4,
                                         hitbox=IORI_U_HB),
                    make_animation_frame(lean=14, dx=12, arm_extend=46,
                                         hitbox=IORI_U_HB),
                    make_animation_frame(lean=10, dx=8, arm_extend=30),
                    make_animation_frame(lean=6, dx=4, arm_extend=12),
                    make_animation_frame(),
                ],
            },
        },
    },

    HERO_OROCHI: {
        "name": "大蛇",
        "color": PURPLE,                        # 方块人身体主色
        "style": "中远牵制：出招慢、距离远、有飞行道具",  # 风格说明
        "skills": {
            "J": {
                "name": "普通拳",
                "damage": 20,
                "cooldown": 0,
                "frame_duration": 60,
                "hitbox": OROCHI_J_HB,
                "air_ok": True,                 # 普通拳空中可用
                "projectile": None,
                "frames": [
                    make_animation_frame(),
                    make_animation_frame(arm_extend=8),
                    make_animation_frame(arm_extend=22, hitbox=OROCHI_J_HB),
                    make_animation_frame(arm_extend=36, hitbox=OROCHI_J_HB),
                    make_animation_frame(arm_extend=22, hitbox=OROCHI_J_HB),
                    make_animation_frame(),
                ],
            },
            "K": {
                "name": "阳光普照",
                "damage": 35,
                "cooldown": 1500,               # 1.5 秒冷却
                "frame_duration": 70,
                "hitbox": OROCHI_K_HB,
                "air_ok": True,                 # 阳光普照可以空中抬手放光圈
                "projectile": None,
                "frames": [
                    make_animation_frame(halo=True, arm_y=-6),
                    make_animation_frame(halo=True, arm_y=-16),
                    make_animation_frame(halo=True, arm_y=-26),
                    make_animation_frame(halo=True, arm_y=-34, arm_h=10,
                                         hitbox=OROCHI_K_HB),
                    make_animation_frame(halo=True, arm_y=-38, arm_h=16,
                                         hitbox=OROCHI_K_HB),
                    make_animation_frame(halo=True, arm_y=-38, arm_h=16,
                                         hitbox=OROCHI_K_HB),
                    make_animation_frame(halo=True, arm_y=-30, arm_h=10,
                                         hitbox=OROCHI_K_HB),
                    make_animation_frame(halo=True, arm_y=-20, hitbox=OROCHI_K_HB),
                    make_animation_frame(halo=True, arm_y=-10),
                    make_animation_frame(halo=True),
                ],
            },
            "L": {
                "name": "神指",
                "damage": 65,
                "cooldown": 2500,               # 2.5 秒冷却
                "frame_duration": 80,           # 每帧慢一些，出招比八稚女慢
                "hitbox": OROCHI_L_HB,
                "air_ok": True,                 # 神指可以空中点射
                "projectile": None,
                "frames": [
                    make_animation_frame(point=True, arm_extend=0),
                    make_animation_frame(point=True, arm_extend=8),
                    make_animation_frame(point=True, arm_extend=18),
                    make_animation_frame(point=True, arm_extend=28),
                    make_animation_frame(point=True, arm_extend=38),
                    make_animation_frame(point=True, arm_extend=50,
                                         hitbox=OROCHI_L_HB),
                    make_animation_frame(point=True, arm_extend=62,
                                         hitbox=OROCHI_L_HB),
                    make_animation_frame(point=True, arm_extend=68,
                                         hitbox=OROCHI_L_HB),
                    make_animation_frame(point=True, arm_extend=68,
                                         hitbox=OROCHI_L_HB),
                    make_animation_frame(point=True, arm_extend=52),
                    make_animation_frame(point=True, arm_extend=30),
                    make_animation_frame(point=True, arm_extend=0),
                ],
            },
            "U": {
                "name": "大蛇薙",
                "damage": 110,
                "cooldown": 3500,               # 3.5 秒冷却，全游戏最长
                "frame_duration": 70,
                "hitbox": None,                 # 没有近身判定，靠飞行道具命中
                "air_ok": False,                # 大蛇薙要原地蓄力，只能地面放
                "projectile": {
                    "width": 50,                # 能量块宽
                    "height": 36,               # 能量块高
                    "speed": 150,               # 飞行速度，较慢，有延迟感
                    "life": 2600,               # 最多飞行 2.6 秒
                    "color": BLUE,              # 能量块颜色
                },
                "frames": [
                    make_animation_frame(charge=True),
                    make_animation_frame(charge=True, arm_y=-6),
                    make_animation_frame(charge=True, arm_y=-12),
                    make_animation_frame(charge=True, arm_y=-18),
                    make_animation_frame(charge=True, arm_y=-22),
                    make_animation_frame(charge=True, arm_y=-26),
                    make_animation_frame(charge=True, arm_y=-28),
                    make_animation_frame(arm_extend=12, arm_y=-26),
                    make_animation_frame(arm_extend=28, arm_y=-22,
                                         spawn_projectile=True),
                    make_animation_frame(arm_extend=38, arm_y=-16),
                    make_animation_frame(arm_extend=44, arm_y=-10),
                    make_animation_frame(arm_extend=42, arm_y=-4),
                    make_animation_frame(arm_extend=34),
                    make_animation_frame(arm_extend=22),
                    make_animation_frame(arm_extend=10),
                    make_animation_frame(),
                ],
            },
        },
    },
}
