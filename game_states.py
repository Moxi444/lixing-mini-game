# -*- coding: utf-8 -*-
"""
game_states.py
==============
这个文件实现四个场景（第一章开始、第二章选人、第三章格斗、第四章结束），
以及格斗场景里的方块人、帧动画、技能判定、飞行道具、简单 AI。

新手提示：
1. 所有文字都调用 settings.py 的 render_text()，保证中文正常显示。
2. 所有画面都由 pygame.draw 或文字构成，零图片、零音频。
3. 场景切换只通过 game.set_state(状态常量) 完成。
"""

import math    # 三角函数 sin/cos 用来做呼吸、弹跳、颜色循环等周期动画

import random  # 屏幕震动时需要随机偏移

import pygame  # 绘图、事件、按键、计时都靠它

from settings import *  # 导入 settings.py 里的颜色、状态、英雄配置等


# ============================================================
# 一、方块人的基础帧数据
# ------------------------------------------------------------
# 下面这些帧数据是“站立、走路、受击”的动画。
# 攻击帧来自 settings.py 的 HEROES[英雄]["skills"][按键]["frames"]。
# 以后想换成精灵图，只要把这里和 settings.py 里的帧字典换成图片帧即可。
# ============================================================

BASE_RECTS = {
    "head": BASE_HEAD,
    "body": BASE_BODY,
    "front_arm": BASE_FRONT_ARM,
    "back_arm": BASE_BACK_ARM,
    "front_leg": BASE_FRONT_LEG,
    "back_leg": BASE_BACK_LEG,
}


def shifted(rect, dx=0, dy=0, dw=0, dh=0):
    """把一个矩形整体平移/缩放，返回新的矩形。"""
    return (rect[0] + dx, rect[1] + dy, rect[2] + dw, rect[3] + dh)


def make_pose(head=BASE_HEAD, body=BASE_BODY,
              front_arm=BASE_FRONT_ARM, back_arm=BASE_BACK_ARM,
              front_leg=BASE_FRONT_LEG, back_leg=BASE_BACK_LEG, **extra):
    """生成一帧普通动作：把头、身体、四肢矩形打包成字典。"""
    frame = {
        "head": head,
        "body": body,
        "front_arm": front_arm,
        "back_arm": back_arm,
        "front_leg": front_leg,
        "back_leg": back_leg,
        "dx": 0,
        "hitbox": None,
        "spawn_projectile": False,
        "charge": False,
        "halo": False,
    }
    frame.update(extra)  # 允许额外覆盖字段
    return frame


POSE_FRAMES = {
    # 站立：四帧轻微呼吸，循环播放
    "idle": [
        make_pose(head=shifted(BASE_HEAD, dy=0)),
        make_pose(head=shifted(BASE_HEAD, dy=-1), body=shifted(BASE_BODY, dh=1)),
        make_pose(head=shifted(BASE_HEAD, dy=-2), body=shifted(BASE_BODY, dh=2)),
        make_pose(head=shifted(BASE_HEAD, dy=-1), body=shifted(BASE_BODY, dh=1)),
    ],
    # 走路：四帧交替摆腿摆手
    "walk": [
        make_pose(
            front_leg=shifted(BASE_FRONT_LEG, dx=5, dy=-3),
            back_leg=shifted(BASE_BACK_LEG, dx=-5),
            front_arm=shifted(BASE_FRONT_ARM, dx=-4),
            back_arm=shifted(BASE_BACK_ARM, dx=4),
        ),
        make_pose(
            front_leg=shifted(BASE_FRONT_LEG, dx=2),
            back_leg=shifted(BASE_BACK_LEG, dx=-2),
        ),
        make_pose(
            front_leg=shifted(BASE_FRONT_LEG, dx=-5),
            back_leg=shifted(BASE_BACK_LEG, dx=5, dy=-3),
            front_arm=shifted(BASE_FRONT_ARM, dx=4),
            back_arm=shifted(BASE_BACK_ARM, dx=-4),
        ),
        make_pose(
            front_leg=shifted(BASE_FRONT_LEG, dx=-2),
            back_leg=shifted(BASE_BACK_LEG, dx=2),
        ),
    ],
    # 跳跃：单帧姿势，双腿收起、手臂上扬，空中一直用这一帧
    "jump": [
        make_pose(
            head=shifted(BASE_HEAD, dy=-4),
            body=shifted(BASE_BODY, dy=-4),
            front_arm=shifted(BASE_FRONT_ARM, dy=-12, dh=-8),
            back_arm=shifted(BASE_BACK_ARM, dy=-10, dh=-6),
            front_leg=shifted(BASE_FRONT_LEG, dx=4, dy=-6, dh=-8),
            back_leg=shifted(BASE_BACK_LEG, dx=-4, dy=-4, dh=-6),
        ),
    ],
    # 受击：四帧后仰，整体向后移动，手臂甩开
    "hurt": [
        make_pose(
            head=shifted(BASE_HEAD, dx=-5),
            body=shifted(BASE_BODY, dx=-5),
            front_arm=shifted(BASE_FRONT_ARM, dx=-8, dy=4),
            back_arm=shifted(BASE_BACK_ARM, dx=-10, dy=-4),
            front_leg=shifted(BASE_FRONT_LEG, dx=-4),
            back_leg=shifted(BASE_BACK_LEG, dx=-8),
        ),
        make_pose(
            head=shifted(BASE_HEAD, dx=-9, dy=2),
            body=shifted(BASE_BODY, dx=-9),
            front_arm=shifted(BASE_FRONT_ARM, dx=-12, dy=6),
            back_arm=shifted(BASE_BACK_ARM, dx=-14, dy=-6),
            front_leg=shifted(BASE_FRONT_LEG, dx=-8),
            back_leg=shifted(BASE_BACK_LEG, dx=-12),
        ),
        make_pose(
            head=shifted(BASE_HEAD, dx=-6, dy=1),
            body=shifted(BASE_BODY, dx=-6),
            front_arm=shifted(BASE_FRONT_ARM, dx=-9, dy=4),
            back_arm=shifted(BASE_BACK_ARM, dx=-11, dy=-4),
            front_leg=shifted(BASE_FRONT_LEG, dx=-5),
            back_leg=shifted(BASE_BACK_LEG, dx=-9),
        ),
        make_pose(
            head=shifted(BASE_HEAD, dx=-3),
            body=shifted(BASE_BODY, dx=-3),
            front_arm=shifted(BASE_FRONT_ARM, dx=-5, dy=2),
            back_arm=shifted(BASE_BACK_ARM, dx=-7, dy=-2),
        ),
    ],
}


# ============================================================
# 二、绘图工具函数
# ============================================================

def world_part_rect(center_x, feet_y, facing, rect, offx=0, offy=0):
    """
    把“相对矩形”转成屏幕矩形。
    center_x：角色脚底中心的逻辑 x 坐标
    feet_y：角色脚底中心的逻辑 y 坐标
    facing：1 朝右，-1 朝左
    offx/offy：屏幕震动渲染偏移，只影响绘制，不影响逻辑坐标
    """
    rx, ry, rw, rh = rect
    if facing == 1:
        draw_x = center_x + rx
    else:
        # 朝左时做镜像：把相对 x 翻转到中心点左边
        draw_x = center_x - (rx + rw)
    draw_y = feet_y + ry
    return pygame.Rect(int(draw_x + offx), int(draw_y + offy), int(rw), int(rh))


def draw_centered_text(screen, text, y, size, color):
    """把一行文字水平居中地画到屏幕上。"""
    surface = render_text(text, size, color)       # 用统一中文字体渲染
    x = (SCREEN_WIDTH - surface.get_width()) // 2  # 计算居中 x
    screen.blit(surface, (x, y))                   # 绘制文字


# ============================================================
# 二点四、文字动画工具
# ------------------------------------------------------------
# 下面的函数让文字“动起来”，全部只靠数学公式 + 系统时间，
# 不依赖任何图片或音频。原理：pygame.time.get_ticks() 返回从
# 游戏启动到现在的毫秒数，把它换算成正弦波 sin()，就能得到
# 0~1 之间来回变化的数值，用它控制颜色、大小、位置、透明度。
# ============================================================

def wave(ticks, period_ms=1000, speed=1.0, phase=0.0):
    """
    返回一个在 0~1 之间平滑来回变化的数，是下面所有动画的基础。
    ticks    : 当前系统毫秒时间
    period_ms: 一个完整来回需要多少毫秒，越大越慢
    speed    : 加快/减慢倍数（其实和 period 作用类似，方便微调）
    phase    : 相位偏移，让多个物体不同步地动
    """
    angle = (ticks / period_ms) * math.tau * speed + phase  # 把时间换成角度
    return (math.sin(angle) + 1) / 2                        # sin 的 -1~1 映射到 0~1


def rainbow_color(ticks, phase=0.0):
    """
    根据时间生成会循环的彩虹色 (r, g, b)。
    用三个错开相位的正弦波分别控制红、绿、蓝三个通道，
    每个通道都在 110~255 之间起伏，叠起来就是不断变化的彩色。
    """
    def channel(offset):
        return int(110 + 145 * wave(ticks, 2600, 1.0, phase + offset))
    return (channel(0), channel(math.tau / 3), channel(math.tau * 2 / 3))


def draw_animated_text(screen, text, y, size, color, mode="pulse",
                       ticks=None, phase=0.0, align="center"):
    """
    动画版居中文字：支持四种模式，调用方式和 draw_centered_text 类似。
    mode 可选：
      "pulse"   呼吸：字号在 size 附近轻微放大缩小
      "bounce"  弹跳：文字上下跳动，像在蹦
      "rainbow" 彩虹：颜色随时间循环变化
      "fade"    呼吸透明度：时隐时现
    ticks : 传入系统时间；不传就自己取当前时间
    phase : 相位偏移，让多个文字不同步
    """
    if ticks is None:                              # 没传时间就取当前系统时间
        ticks = pygame.time.get_ticks()

    draw_size = size                               # 默认字号不变
    draw_color = color                             # 默认颜色不变
    offset_y = 0                                   # 默认不偏移位置

    if mode == "pulse":                            # 呼吸：字号 0.94~1.06 倍循环
        draw_size = max(8, int(size * (0.94 + 0.12 * wave(ticks, 1100, 1.0, phase))))
    elif mode == "bounce":                         # 弹跳：最多上跳 14 像素
        offset_y = -int(14 * wave(ticks, 900, 1.0, phase))
    elif mode == "rainbow":                        # 彩虹：颜色随时间变
        draw_color = rainbow_color(ticks, phase)
    elif mode == "fade":                           # 淡入淡出：透明度 90~255
        draw_color = color

    surface = render_text(text, draw_size, draw_color)   # 用统一中文字体渲染当前帧

    if mode == "fade":                             # 淡入淡出要改的是整张图的透明度
        surface = surface.copy()                   # 复制一份，避免改到字体缓存里的原图
        surface.set_alpha(int(90 + 165 * wave(ticks, 1300, 1.0, phase)))

    if align == "center":                          # 居中对齐
        x = (SCREEN_WIDTH - surface.get_width()) // 2
    else:                                          # 左对齐（给出 x 坐标时用）
        x = align
    screen.blit(surface, (x, y + offset_y))        # 把这一帧的文字画到屏幕


# ============================================================
# 二点五、背景：纯 pygame.draw 绘制的渐变夜空
# ------------------------------------------------------------
# 原来四个界面都是 draw_background(screen) 纯黑，比较单调。
# 现在改成：渐变夜空 + 星星 + 月亮 + 云 + 远山 + 地面。
# 静态部分只画一次并缓存成 Surface，不会拖慢帧率；
# 另外叠几颗会闪烁的星星，让画面有动态感。
# 全部用 pygame.draw 画，零图片，符合原项目要求。
# ============================================================

HORIZON = 530              # 地平线所在的 y 坐标
_background_cache = None   # 静态背景缓存，第一次用时才生成


def mix_color(c1, c2, ratio):
    """在两种颜色之间插值，ratio=0 得到 c1，ratio=1 得到 c2，用来画渐变。"""
    return tuple(int(c1[i] + (c2[i] - c1[i]) * ratio) for i in range(3))


def build_background():
    """生成静态背景：只在游戏第一次绘制时调用一次。"""
    surf = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))  # 建一张和窗口一样大的画布

    # 1. 天空渐变：从顶部的深蓝紫慢慢过渡到底部的暖紫红
    for y in range(HORIZON):
        color = mix_color(SKY_TOP, SKY_BOTTOM, y / HORIZON)
        pygame.draw.line(surf, color, (0, y), (SCREEN_WIDTH, y))

    # 2. 星星：固定随机种子，保证每次运行位置一致，不会闪来闪去
    random.seed(2026)
    for _ in range(90):
        x = random.randint(0, SCREEN_WIDTH - 1)
        y = random.randint(8, 300)
        radius = random.choice((1, 1, 1, 2))
        pygame.draw.circle(surf, STAR_COLOR, (x, y), radius)

    # 3. 月亮：先画几圈淡淡的光晕，再画亮黄的月盘
    moon_x, moon_y = 655, 115
    for radius in range(74, 38, -6):
        pygame.draw.circle(surf, MOON_GLOW, (moon_x, moon_y), radius, 1)
    pygame.draw.circle(surf, MOON_COLOR, (moon_x, moon_y), 36)

    # 4. 云朵：几个椭圆叠在一起，做出蓬松的感觉
    for cx, cy, width in ((120, 150, 90), (390, 205, 70), (520, 95, 55)):
        pygame.draw.ellipse(surf, CLOUD_COLOR, (cx, cy, width, 18))
        pygame.draw.ellipse(surf, CLOUD_COLOR, (cx + 18, cy - 10, width - 30, 20))

    # 5. 远山和近山：两层多边形剪影，做出景深
    pygame.draw.polygon(surf, MOUNTAIN_FAR, [
        (0, 410), (80, 330), (150, 385), (240, 285), (330, 375),
        (430, 300), (520, 390), (620, 320), (710, 385), (800, 310),
        (800, HORIZON), (0, HORIZON),
    ])
    pygame.draw.polygon(surf, MOUNTAIN_NEAR, [
        (0, 475), (90, 410), (180, 462), (280, 390), (390, 470),
        (500, 415), (610, 480), (720, 400), (800, 450),
        (800, HORIZON), (0, HORIZON),
    ])

    # 6. 地面渐变：从地平线往下越来越暗
    for y in range(HORIZON, SCREEN_HEIGHT):
        ratio = (y - HORIZON) / (SCREEN_HEIGHT - HORIZON)
        color = mix_color(GROUND_TOP, GROUND_BOTTOM, ratio)
        pygame.draw.line(surf, color, (0, y), (SCREEN_WIDTH, y))

    # 7. 地面纹理：一条地平线、两条横线、一组透视斜线
    pygame.draw.line(surf, FLOOR_LINE, (0, HORIZON), (SCREEN_WIDTH, HORIZON), 3)
    for y in (552, 578):
        pygame.draw.line(surf, FLOOR_LINE, (0, y), (SCREEN_WIDTH, y), 1)
    for x in range(0, SCREEN_WIDTH, 80):
        pygame.draw.line(surf, FLOOR_LINE, (x, HORIZON), (x + 30, SCREEN_HEIGHT), 1)

    return surf


def draw_background(screen):
    """四个场景统一调用：先把静态背景贴上来，再叠加闪烁的星星。"""
    global _background_cache
    if _background_cache is None:
        _background_cache = build_background()      # 第一次调用时生成缓存
    screen.blit(_background_cache, (0, 0))

    # 动态闪烁：固定 12 颗星，按系统时间改变亮度
    ticks = pygame.time.get_ticks()
    random.seed(99)
    for _ in range(12):
        x = random.randint(0, SCREEN_WIDTH - 1)
        y = random.randint(8, 260)
        level = int(120 + 135 * abs(((ticks // 600) + x) % 5) / 4)
        pygame.draw.circle(
            screen, (level, level, min(255, level + 25)), (x, y), 2
        )


# ============================================================
# 二点六、格斗背景：会挥手跳跃的加油小人观众
# ------------------------------------------------------------
# 在擂台后方（地平线附近）画两排小观众，左边给玩家1加油，
# 右边给玩家2加油。每个小人 = 圆头 + 矩形身体 + 两条线段手臂，
# 全部 pygame.draw / render_text 绘制，零图片零音频。
# 动画：身体上下跳动 + 手臂挥动 + 举手里的“加油”小旗。
# 所有节奏都由 ticks（系统毫秒时间）驱动，几个小人相位不同，
# 所以不会整齐划一，看起来像真的在加油。
# ============================================================

# “加油”小旗的文字图缓存：同一个字号只渲染一次，避免每帧重复创建。
_cheer_sign_cache = {}


def draw_cheer_crowd(screen, ticks, excited=False, offx=0, offy=0):
    """
    在擂台后方画一群加油小人。
    ticks   : 系统毫秒时间，用来驱动所有周期动画
    excited : 分出胜负后为 True，小人们跳得更快更高
    offx/offy: 屏幕震动偏移，让观众和擂台一起轻微抖动
    """
    # 观众站位：每个是 (x, 脚底y, 身体颜色, 动画相位, 手举旗子?)
    # 左边一群偏暖色（呼应玩家1八神），右边一群偏冷色（呼应玩家2大蛇）
    crowd = [
        (60,  520, (235, 95, 95),  0.0, True),
        (120, 528, (255, 160, 70), 0.8, False),
        (185, 518, (240, 120, 150), 1.6, True),
        (250, 526, (230, 200, 90), 2.4, False),
        (315, 520, (210, 100, 130), 3.2, False),
        (485, 520, (110, 120, 240), 0.4, True),
        (550, 527, (90, 200, 230),  1.2, False),
        (615, 518, (160, 110, 235), 2.0, True),
        (680, 526, (95, 210, 200),  2.8, False),
        (745, 520, (130, 130, 250), 3.6, False),
    ]

    # 胜负已分时跳得更高更快，营造欢呼的效果
    jump_h = 11 if excited else 6     # 跳跃高度（像素）
    period = 620 if excited else 900  # 一次跳动周期（毫秒），越小越快

    for x, feet_y, color, phase, hold_sign in crowd:
        # 这一帧小人的跳动量：0~1 再乘高度；相位不同所以各有各的节奏
        jump = wave(ticks, period, 1.0, phase) * jump_h
        base_y = feet_y - jump                    # 跳起来时整体上移

        # 两条腿：深灰色短矩形
        pygame.draw.rect(screen, (35, 32, 52), (x - 7 + offx, base_y - 12 + offy, 5, 12))
        pygame.draw.rect(screen, (35, 32, 52), (x + 2 + offx, base_y - 12 + offy, 5, 12))

        # 身体：阵营色矩形
        pygame.draw.rect(screen, color, (x - 10 + offx, base_y - 34 + offy, 20, 23))

        # 头：肉色圆
        pygame.draw.circle(
            screen, FLESH, (int(x + offx), int(base_y - 42 + offy)), 7
        )

        # 手臂：一条从肩膀伸出的线段，末端随正弦波上下挥动
        swing = wave(ticks, 320, 1.0, phase + 1.0)   # 0~1 的挥手节奏
        if hold_sign:
            # 举旗子的手：高高举起，末端在头顶上方并随节奏晃
            hand_y = base_y - 62 - int(4 * swing)
        else:
            # 空着的手：在肩膀两侧挥动
            hand_y = base_y - 28 - int(16 * swing)
        pygame.draw.line(
            screen, FLESH,
            (x - 9 + offx, base_y - 30 + offy),
            (x - 17 + offx, hand_y + offy), 3
        )
        pygame.draw.line(
            screen, FLESH,
            (x + 9 + offx, base_y - 30 + offy),
            (x + 17 + offx, hand_y + offy), 3
        )

        # 举旗子的小人：在举手位置画一面写着“加油”的小旗
        if hold_sign:
            key = color
            if key not in _cheer_sign_cache:        # 这个颜色第一次用时才渲染文字
                _cheer_sign_cache[key] = render_text("加油", 13, WHITE)
            sign_text = _cheer_sign_cache[key]
            sign_x = x - 17 + offx                  # 旗面跟着举手的位置
            sign_y = hand_y - 16 + offy
            pygame.draw.rect(screen, color, (sign_x, sign_y, 34, 18))     # 旗面底色
            pygame.draw.rect(screen, WHITE, (sign_x, sign_y, 34, 18), 1)  # 白色描边
            screen.blit(sign_text, (sign_x + 1, sign_y + 2))              # “加油”文字


# ============================================================
# 三、飞行道具类：大蛇薙的能量块
# ============================================================

class Projectile:
    """一个缓慢向前飞行的能量块，命中敌人后消失。"""

    def __init__(self, owner, x, y, config, damage, facing):
        self.owner = owner                 # 谁发出的，避免打到自己
        self.x = float(x)                  # 能量块中心 x（逻辑坐标）
        self.y = float(y)                  # 能量块中心 y（逻辑坐标）
        self.w = config["width"]           # 宽
        self.h = config["height"]          # 高
        self.speed = config["speed"]       # 飞行速度，像素/秒
        self.life = config["life"] / 1000.0  # 存活时间，秒
        self.color = config["color"]       # 颜色
        self.damage = damage               # 伤害
        self.facing = facing               # 飞行方向：1 向右，-1 向左

    def rect(self):
        """返回当前碰撞矩形。碰撞只看逻辑坐标，不看屏幕震动。"""
        return pygame.Rect(
            int(self.x - self.w / 2),
            int(self.y - self.h / 2),
            self.w,
            self.h,
        )

    def update(self, dt):
        """每帧前进，并减少寿命。"""
        self.x += self.facing * self.speed * dt
        self.life -= dt

    def draw(self, screen, offx=0, offy=0):
        """绘制能量块：外圈光晕 + 内部实心块，全部用 pygame.draw。"""
        px = int(self.x + offx)
        py = int(self.y + offy)
        pygame.draw.circle(screen, BLUE, (px, py), self.h, 2)       # 外圈光晕
        pygame.draw.circle(screen, self.color, (px, py), self.h // 2)  # 内部能量
        r = self.rect()                                            # 取得逻辑碰撞框
        pygame.draw.rect(screen, WHITE, (r.x + offx, r.y + offy, r.w, r.h), 1)  # 描边


# ============================================================
# 四、方块人 Fighter
# ============================================================

class Fighter:
    """一个角色：拥有血量、位置、状态机、技能冷却、帧动画。"""

    def __init__(self, hero_key, x, y, facing, is_ai=False):
        self.hero_key = hero_key                  # 英雄内部代号
        self.hero = HEROES[hero_key]              # 英雄配置字典
        self.name = self.hero["name"]             # 英雄中文名
        self.color = self.hero["color"]           # 身体主色

        self.x = float(x)                         # 逻辑中心 x
        self.y = float(y)                         # 逻辑脚底 y
        self.facing = facing                      # 朝向：1 右，-1 左

        self.max_hp = MAX_HP                      # 最大血量，统一在 settings.py 配置
        self.hp = MAX_HP                          # 当前血量，开局满血
        self.speed = 185                          # 走路速度，像素/秒
        self.vx = 0                               # 横向速度
        self.vy = 0                               # 纵向速度

        self.state = "idle"                       # 动画/动作状态：idle/walk/attack/hurt
        self.frame_index = 0                      # 当前播放到第几帧
        self.frame_timer = 0.0                    # 当前帧已经播放了多少毫秒
        self.current_skill = None                 # 正在使用的技能键 J/K/L/U

        self.last_used = {}                       # 每个技能上次使用时间
        for key in SKILL_KEYS:
            self.last_used[key] = -10 ** 9        # 初始设为很久以前，表示都可用

        self.attack_hit = False                   # 本次攻击是否已经命中过
        self.projectile_spawned = False           # 本次攻击是否已经生成过飞行道具
        self.hurt_timer = 0.0                     # 受击硬直剩余时间
        self.knockback = 0.0                      # 击退速度

        # 跳跃相关：y 表示脚底高度，越小跳得越高
        self.on_ground = True                     # 是否站在地面上
        self.jump_count = 0                       # 本次离地已经跳了几次（二段跳用）

        self.is_ai = is_ai                        # 是否由 AI 控制
        self.ai_state = "approach"                # AI 状态：approach/attack/retreat
        self.ai_move_dir = 0                      # AI 本轮移动方向
        self.ai_decision_time = 0                 # AI 上次决策时间

    @property
    def alive(self):
        """血量大于 0 才算活着。"""
        return self.hp > 0

    def hurtbox(self):
        """角色的受击框：身体范围。"""
        return pygame.Rect(int(self.x - 18), int(self.y - 78), 36, 78)

    def clamp(self):
        """把角色限制在屏幕合理范围内，避免走出窗口。"""
        self.x = max(45, min(SCREEN_WIDTH - 45, self.x))
        # y 是脚底高度：最高不能越过天花板，最低只能站在地面上
        if self.y < CEILING_Y:
            self.y = CEILING_Y
            if self.vy < 0:
                self.vy = 0                       # 撞到天花板就停止上升
        if self.y >= GROUND_Y:
            self.y = GROUND_Y                     # 落地：脚底贴地
            self.vy = 0                           # 垂直速度清零
            self.on_ground = True                 # 标记重新站稳
            self.jump_count = 0                   # 重置二段跳次数
            if self.state == "jump":              # 落地后立刻回到站立姿势
                self.state = "idle"
                self.frame_index = 0
                self.frame_timer = 0.0

    def try_jump(self):
        """
        尝试跳跃。地面可以跳，空中还能再跳一次（二段跳）。
        攻击和受击时不能跳，避免状态混乱。
        """
        if not self.alive or self.state in ("attack", "hurt"):
            return False
        if self.jump_count >= MAX_JUMPS:
            return False                          # 已经用完两段跳
        self.vy = -JUMP_SPEED                     # 负号表示向上
        self.jump_count += 1                      # 用掉一次跳跃机会
        self.on_ground = False                    # 离开地面
        self.state = "jump"                       # 切到跳跃姿势
        self.frame_index = 0
        self.frame_timer = 0.0
        self.vx = 0                               # 起跳时停下横向移动
        return True

    def cooldown_remain(self, key):
        """返回某技能还剩多少毫秒冷却，0 表示可用。"""
        skill = self.hero["skills"].get(key)
        if skill is None:
            return 0
        cooldown = skill["cooldown"]
        if cooldown == 0:
            return 0
        elapsed = pygame.time.get_ticks() - self.last_used[key]
        return max(0, cooldown - elapsed)

    def can_use(self, key):
        """判断技能是否可用：存在、冷却完毕、角色没在攻击/受击、还活着。"""
        skill = self.hero["skills"].get(key)
        if skill is None or not self.alive:
            return False
        if self.state in ("attack", "hurt"):
            return False
        # 空中只能放标记为 air_ok 的技能，蓄力/前冲类技能必须落地才能放
        if not self.on_ground and not skill.get("air_ok", False):
            return False
        return self.cooldown_remain(key) == 0

    def try_skill(self, key):
        """尝试释放技能；成功返回 True，冷却中或状态不允许返回 False。"""
        key = key.upper()
        if not self.can_use(key):
            return False
        skill = self.hero["skills"][key]           # 取得技能配置
        self.last_used[key] = pygame.time.get_ticks()  # 用当前时间记录冷却起点
        self.state = "attack"                      # 切入攻击状态
        self.current_skill = key                   # 记住正在放哪个技能
        self.frame_index = 0                       # 从第 0 帧开始
        self.frame_timer = 0.0                     # 当前帧计时清零
        self.attack_hit = False                    # 允许本次攻击命中一次
        self.projectile_spawned = False            # 允许本次攻击生成一次飞行道具
        self.vx = 0                                # 出招时停止外部移动
        self.vy = 0
        return True

    def take_damage(self, damage, attacker_x):
        """受到伤害：扣血、进入受击状态、被击退。"""
        if not self.alive:
            return
        self.hp = max(0, self.hp - damage)         # 扣血，最低为 0
        self.state = "hurt"                        # 切换到受击状态
        self.frame_index = 0                       # 播放受击第 0 帧
        self.frame_timer = 0.0
        self.hurt_timer = 0.45                     # 受击硬直 0.45 秒
        self.knockback = 260 if self.x >= attacker_x else -260  # 往远离攻击者方向退
        self.current_skill = None                  # 被打断当前技能
        self.vx = 0
        # 空中被击中会稍微往上弹一下再落下；地面被击中保持贴地
        if not self.on_ground:
            self.vy = -150
            self.jump_count = MAX_JUMPS            # 被打飞后不能立刻再二段跳

    def current_frames(self):
        """根据当前状态返回正在播放的帧列表。"""
        if self.state == "attack" and self.current_skill:
            skill = self.hero["skills"][self.current_skill]
            return skill["frames"]                  # 攻击帧来自 settings.py
        return POSE_FRAMES.get(self.state, POSE_FRAMES["idle"])

    def advance_animation(self, duration_ms):
        """
        推进动画帧。
        返回 True 表示这一组帧播放完毕。
        """
        frames = self.current_frames()              # 当前帧列表
        self.frame_timer += duration_ms             # 加上这一帧经过的毫秒
        while self.frame_timer >= duration_ms and self.frame_index < len(frames) - 1:
            self.frame_timer -= duration_ms         # 扣除一帧时间
            self.frame_index += 1                   # 播放下一帧
        if self.frame_index >= len(frames) - 1 and self.frame_timer >= duration_ms:
            # 只有最后一帧也播够了，才算整组动画结束
            self.frame_timer = 0.0                  # 计时归零，防止无限累加
            return True
        return False

    def world_hitbox(self, hitbox, extend_to_ground=False):
        """
        把技能判定框从“相对坐标”转换成屏幕逻辑矩形。
        hitbox 格式：(前方偏移, 高度偏移, 宽, 高)

        extend_to_ground=True 时，如果攻击者在空中，会把判定框底部一直延伸到地面。
        这样空中出拳既能打到空中对手，也能打到站在地上的对手。
        而地面攻击不延伸，低位招式（比如八稚女）就能被跳起来躲开。
        """
        hx, hy, hw, hh = hitbox
        if self.facing == 1:
            left = self.x + hx                      # 朝右：在前方右侧
        else:
            left = self.x - hx - hw                 # 朝左：镜像到前方左侧
        top = self.y + hy                           # 判定框顶部
        height = hh                                 # 判定框高度
        if extend_to_ground and not self.on_ground:
            # 空中攻击：底部补到地面以下一点，保证能扫到地面上的敌人
            ground_y = GROUND_Y + 10
            if top + height < ground_y:
                height = ground_y - top
        return pygame.Rect(int(left), int(top), int(hw), int(height))

    def update(self, dt, enemy, projectiles):
        """
        每帧更新角色逻辑。
        返回 True 表示这一帧造成了命中，方便外层触发屏幕震动。
        """
        dt_ms = dt * 1000                           # 秒转毫秒，动画计时用
        hit_occurred = False                        # 本次更新是否命中

        if not self.alive:                          # 死亡角色不再行动
            self.vx = 0
            self.vy = 0
            return False

        if self.state not in ("attack", "hurt") and enemy.alive:
            # 非攻击/受击时自动面向对手；攻击中保持出招方向，避免半路转身
            self.facing = 1 if enemy.x >= self.x else -1

        # 重力：只要不在地面就持续加速下落，落地由 clamp() 处理
        # 位移放在这里统一处理，这样攻击中、受击中也会正常下落
        if not self.on_ground:
            self.vy += GRAVITY * dt
            self.y += self.vy * dt

        if self.state == "hurt":
            # 受击状态：被击退，播放后仰帧
            self.x += self.knockback * dt
            self.knockback *= max(0, 1 - 7 * dt)    # 击退速度逐渐衰减
            self.hurt_timer -= dt
            self.advance_animation(70)
            if self.hurt_timer <= 0:                # 硬直结束，回到站立
                self.state = "idle"
                self.frame_index = 0
                self.frame_timer = 0.0

        elif self.state == "attack":
            # 攻击状态：按技能帧序列播放
            skill = self.hero["skills"][self.current_skill]
            frames = skill["frames"]
            duration = skill["frame_duration"]
            frame = frames[min(self.frame_index, len(frames) - 1)]

            if frame.get("dx"):
                # frame["dx"] 是“每动画帧位移”，这里按时间比例换算，保证不同帧率一致
                self.x += frame["dx"] * self.facing * (dt_ms / duration)

            if frame.get("spawn_projectile") and not self.projectile_spawned:
                # 大蛇薙：在指定帧生成一个缓慢飞行的能量块
                pconfig = skill["projectile"]
                px = self.x + self.facing * 42     # 从角色前方生成
                py = self.y - 62                   # 胸口高度
                projectiles.append(
                    Projectile(self, px, py, pconfig, skill["damage"], self.facing)
                )
                self.projectile_spawned = True     # 一次技能只生成一个

            if frame.get("hitbox") and not self.attack_hit and enemy.alive:
                # 只有手臂伸到最远的帧带 hitbox；重叠时才命中
                hb = self.world_hitbox(frame["hitbox"], extend_to_ground=True)
                if hb.colliderect(enemy.hurtbox()):
                    enemy.take_damage(skill["damage"], self.x)
                    self.attack_hit = True         # 防止同一次攻击重复扣血
                    hit_occurred = True

            finished = self.advance_animation(duration)
            if finished:                           # 攻击帧播放完，回到站立
                self.state = "idle"
                self.current_skill = None
                self.frame_index = 0
                self.frame_timer = 0.0

        else:
            # 普通移动/跳跃状态：外部（玩家按键或 AI）已经设置好 vx
            # y 方向位移已经在上面的重力部分统一处理，这里只管横向
            self.x += self.vx * dt
            if not self.on_ground:
                # 在空中：保持跳跃姿势，只播放那一帧，不被 walk/idle 覆盖
                self.state = "jump"
                self.frame_index = 0
                self.frame_timer = 0.0
            else:
                moving = abs(self.vx) > 1
                self.state = "walk" if moving else "idle"
                self.advance_animation(130 if moving else 220)

        self.clamp()                               # 限制在屏幕内
        return hit_occurred

    def draw(self, screen, offx=0, offy=0):
        """绘制方块人。offx/offy 是屏幕震动偏移，不影响 self.x/self.y。"""
        frames = self.current_frames()
        frame = frames[min(self.frame_index, len(frames) - 1)]

        # 地面阴影：跳起来时阴影留在地面并变小，帮助判断落地位置
        height = GROUND_Y - self.y                  # 离地高度
        shadow_w = max(20, 56 - height * 0.2)       # 跳得越高影子越小
        pygame.draw.ellipse(
            screen,
            SHADOW,
            (int(self.x - shadow_w / 2 + offx),
             int(GROUND_Y - 2 + offy),
             int(shadow_w), 10),
        )

        # 蓄力光环：八神八酒杯、大蛇薙蓄力阶段显示
        if frame.get("charge"):
            pygame.draw.circle(
                screen, YELLOW,
                (int(self.x + offx), int(self.y - 58 + offy)), 42, 2
            )
            pygame.draw.circle(
                screen, ORANGE,
                (int(self.x + offx), int(self.y - 58 + offy)), 30, 1
            )

        # 头顶光圈：大蛇阳光普照显示
        if frame.get("halo"):
            pygame.draw.circle(
                screen, YELLOW,
                (int(self.x + offx), int(self.y - 118 + offy)), 28, 3
            )
            pygame.draw.line(
                screen, ORANGE,
                (int(self.x - 26 + offx), int(self.y - 126 + offy)),
                (int(self.x + 26 + offx), int(self.y - 126 + offy)),
                2,
            )

        # 按从后到前的顺序画身体部件，前手最后画，攻击时更明显
        body_color = self.color
        limb_color = self.color
        head_color = FLESH if self.hero_key == HERO_IORI else (205, 170, 230)

        for part, color in [
            ("back_leg", limb_color),
            ("front_leg", limb_color),
            ("back_arm", limb_color),
            ("body", body_color),
            ("head", head_color),
            ("front_arm", limb_color),
        ]:
            rect = frame.get(part, BASE_RECTS[part])   # 取这一帧的矩形
            screen_rect = world_part_rect(
                self.x, self.y, self.facing, rect, offx, offy
            )
            pygame.draw.rect(screen, color, screen_rect)              # 填充色块
            pygame.draw.rect(screen, BLACK, screen_rect, 2)           # 黑色描边


# ============================================================
# 五、状态机基类
# ============================================================

class GameState:
    """所有场景的父类：规定每个场景都要有进入、事件、更新、绘制四个方法。"""

    def __init__(self, game):
        self.game = game  # 每个场景都保存总控制器，方便切换状态、读取选择结果

    def on_enter(self):
        pass

    def handle_event(self, event):
        pass

    def update(self, dt):
        pass

    def draw(self, screen):
        pass


# ============================================================
# 六、第一章：开始界面
# ============================================================

class StartState(GameState):
    """显示标题，按空格进入第二章。"""

    def on_enter(self):
        # 重新开始游戏时清空旧选择，避免上一局的选择残留
        self.game.selected_hero = None
        self.game.player2_hero = None
        self.game.battle_mode = None

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
            self.game.set_state(STATE_SELECT)      # 空格切换到选人界面

    def update(self, dt):
        pass

    def draw(self, screen):
        draw_background(screen)                         # 渐变夜空背景
        ticks = pygame.time.get_ticks()                 # 取一次时间，所有动画共用

        # 标题：彩虹色 + 呼吸缩放，让标题一直“活”着
        draw_animated_text(screen, "格斗小游戏", 125, 72, YELLOW,
                           mode="rainbow", ticks=ticks)
        # 提示文字：上下弹跳，比原来的硬闪烁更柔和、更醒目
        draw_animated_text(screen, "按空格键进入下一步", 330, 32, WHITE,
                           mode="bounce", ticks=ticks)

        draw_centered_text(screen, "纯色块 2D 格斗原型", 400, 22, GRAY)
        draw_centered_text(screen, "八神：近身快攻    大蛇：中远牵制", 435, 20, BLUE)
        draw_centered_text(screen, "W / ↑ 跳跃，可二段跳；部分技能可空中释放、跳起可躲低位攻击", 475, 18, YELLOW)


# ============================================================
# 七、第二章：选取英雄
# ============================================================

class SelectState(GameState):
    """
    选人流程分成三步：
    1. 先选对战模式：1 双人对战 / 2 单人挑战 AI
    2. 再选玩家 1 的英雄：1 八神 / 2 大蛇
    3. 双人模式下玩家 2 再选自己的英雄（可以两个人都选八神）；
       单人模式下敌方自动使用另一位英雄。
    最后按回车进入格斗。
    """

    def handle_event(self, event):
        if event.type != pygame.KEYDOWN:
            return

        # 第一步：选对战模式
        if self.game.battle_mode is None:
            if event.key == pygame.K_1:
                self.game.battle_mode = 1          # 双人对战
            elif event.key == pygame.K_2:
                self.game.battle_mode = 2          # 单人挑战 AI
            return

        # 第二步：玩家 1 选英雄
        if self.game.selected_hero is None:
            if event.key == pygame.K_1:
                self.game.selected_hero = HERO_IORI
            elif event.key == pygame.K_2:
                self.game.selected_hero = HERO_OROCHI
            else:
                return                             # 其他键忽略
            # 单人模式不需要玩家 2 选，直接确定敌方英雄
            if self.game.battle_mode == 2:
                self.game.player2_hero = OTHER_HERO[self.game.selected_hero]
            return

        # 第三步：双人模式下玩家 2 选英雄，允许和玩家 1 相同
        if self.game.battle_mode == 1 and self.game.player2_hero is None:
            if event.key == pygame.K_1:
                self.game.player2_hero = HERO_IORI
            elif event.key == pygame.K_2:
                self.game.player2_hero = HERO_OROCHI
            return

        # 全部选好，回车进入第三章
        if event.key == pygame.K_RETURN:
            self.game.set_state(STATE_FIGHT)

    def update(self, dt):
        pass

    def draw(self, screen):
        draw_background(screen)
        ticks = pygame.time.get_ticks()
        # 标题：呼吸缩放
        draw_animated_text(screen, "选取模式与英雄", 48, 46, YELLOW,
                           mode="pulse", ticks=ticks)

        # 第一步：选对战模式
        if self.game.battle_mode is None:
            draw_centered_text(screen, "先选择对战模式", 160, 30, WHITE)
            # 两个选项一个淡入淡出、一个弹跳，错开相位不会同步，更活泼
            draw_animated_text(screen, "1. 双人对战（两名玩家各选英雄）", 230, 27, YELLOW,
                               mode="fade", ticks=ticks, phase=0.0)
            draw_animated_text(screen, "2. 单人挑战 AI（敌方自动用另一位英雄）", 285, 27, YELLOW,
                               mode="fade", ticks=ticks, phase=2.0)
            return

        mode_text = "双人对战" if self.game.battle_mode == 1 else "单人挑战 AI"
        draw_centered_text(screen, "模式：" + mode_text, 115, 26, GREEN)

        # 第二步：玩家 1 选英雄
        if self.game.selected_hero is None:
            draw_centered_text(screen, "玩家 1 请选择英雄", 180, 28, WHITE)
            draw_centered_text(screen, "1. 八神", 250, 34, WHITE)
            draw_centered_text(screen, "2. 大蛇", 310, 34, WHITE)
            return

        hero = HEROES[self.game.selected_hero]
        draw_centered_text(screen, "玩家 1 已选择：" + hero["name"], 170, 26, hero["color"])
        draw_centered_text(screen, hero["style"], 210, 18, GRAY)

        # 第三步：双人模式下玩家 2 选英雄
        if self.game.battle_mode == 1 and self.game.player2_hero is None:
            draw_centered_text(screen, "玩家 2 请选择英雄（可以选相同的）", 260, 26, WHITE)
            draw_centered_text(screen, "1. 八神", 325, 34, WHITE)
            draw_centered_text(screen, "2. 大蛇", 385, 34, WHITE)
            return

        # 双方英雄确定，等待回车
        enemy = HEROES[self.game.player2_hero]
        if self.game.battle_mode == 2:
            draw_centered_text(screen, "敌方自动使用：" + enemy["name"], 275, 24, enemy["color"])
        else:
            draw_centered_text(screen, "玩家 2 已选择：" + enemy["name"], 275, 24, enemy["color"])
        # 弹跳提示：告诉玩家可以进入格斗了
        draw_animated_text(screen, "按回车进入格斗", 458, 28, YELLOW,
                           mode="bounce", ticks=ticks)


# ============================================================
# 八、第三章：格斗原型
# ============================================================

class FightState(GameState):
    """核心战斗场景：移动、技能、判定、AI、血条、屏幕震动。"""

    # 玩家 1 技能键：J/K/L/U
    P1_SKILL_KEYS = {
        pygame.K_j: "J",
        pygame.K_k: "K",
        pygame.K_l: "L",
        pygame.K_u: "U",
    }
    # 玩家 2 技能键：主键盘数字 1/2/3/4，分别对应 J/K/L/U
    # （原来的小键盘 1/2/3/4 改掉，因为很多笔记本没有数字小键盘）
    P2_SKILL_KEYS = {
        pygame.K_1: "J",
        pygame.K_2: "K",
        pygame.K_3: "L",
        pygame.K_4: "U",
    }
    # 跳跃键：玩家 1 用 W，玩家 2 用方向键上
    JUMP_KEYS = {pygame.K_w: 1, pygame.K_UP: 2}

    def on_enter(self):
        # 正常流程一定先选好英雄；这里补默认值，防止调试时直接跳场景导致崩溃
        if self.game.selected_hero is None:
            self.game.selected_hero = HERO_IORI
        if self.game.player2_hero is None:
            self.game.player2_hero = OTHER_HERO[self.game.selected_hero]
        if self.game.battle_mode is None:
            self.game.battle_mode = 2

        # 玩家 1 用自己选的英雄；玩家 2 用双人模式下自己选的英雄
        self.player1 = Fighter(self.game.selected_hero, 220, 500, 1, is_ai=False)
        enemy_key = self.game.player2_hero
        is_ai = self.game.battle_mode == 2
        self.player2 = Fighter(enemy_key, 580, 500, -1, is_ai=is_ai)

        self.projectiles = []                      # 当前屏幕上的飞行道具
        self.shake_time = 0.0                      # 屏幕震动剩余时间
        self.shake_amount = 0                      # 屏幕震动幅度
        self.result_text = ""                      # 战斗结束提示文字
        self.result_time = 0                       # 结束提示出现时间
        # 记录跳跃键是否已经按下，防止长按一次触发连续跳跃
        self.jump_held = {1: False, 2: False}

    def trigger_shake(self, amount=5):
        """命中时触发轻微屏幕震动。"""
        self.shake_time = 0.16                     # 震动 0.16 秒
        self.shake_amount = amount

    def handle_event(self, event):
        # 松开跳跃键时清除标记，这样下一次按下才能再次跳跃
        if event.type == pygame.KEYUP and event.key in self.JUMP_KEYS:
            self.jump_held[self.JUMP_KEYS[event.key]] = False
            return

        if event.type != pygame.KEYDOWN:
            return

        # ESC 可以直接进入第四章
        if event.key == pygame.K_ESCAPE:
            self.game.set_state(STATE_END)
            return

        # 已经分出胜负后，只允许空格进入第四章
        if self.result_text:
            if event.key == pygame.K_SPACE:
                self.game.set_state(STATE_END)
            return

        # 跳跃：玩家 1 按 W，玩家 2 按方向键上（双人模式才响应玩家 2）
        if event.key in self.JUMP_KEYS:
            who = self.JUMP_KEYS[event.key]
            if not self.jump_held[who]:            # 只有第一次按下才跳
                self.jump_held[who] = True
                fighter = self.player1 if who == 1 else self.player2
                if who == 1 or self.game.battle_mode == 1:
                    fighter.try_jump()
            return

        # 玩家 1：J/K/L/U 放技能
        if event.key in self.P1_SKILL_KEYS:
            self.player1.try_skill(self.P1_SKILL_KEYS[event.key])

        # 玩家 2：双人模式下才响应主键盘 1/2/3/4
        if self.game.battle_mode == 1 and event.key in self.P2_SKILL_KEYS:
            self.player2.try_skill(self.P2_SKILL_KEYS[event.key])

    def update_player_movement(self):
        """读取键盘状态，把玩家输入转成 vx/vy。"""
        keys = pygame.key.get_pressed()

        # 玩家 1：A/D 左右移动。W 已改为跳跃键，在 handle_event 里处理
        p1_vx = 0
        if keys[pygame.K_a]:
            p1_vx -= self.player1.speed
        if keys[pygame.K_d]:
            p1_vx += self.player1.speed
        self.player1.vx = p1_vx
        # 注意：vy 现在由重力和跳跃控制，这里绝不能覆盖它

        # 单人模式下玩家 2 由 AI 控制；双人模式才读方向键
        if self.game.battle_mode == 1:
            p2_vx = 0
            if keys[pygame.K_LEFT]:
                p2_vx -= self.player2.speed
            if keys[pygame.K_RIGHT]:
                p2_vx += self.player2.speed
            self.player2.vx = p2_vx
            # ↑ 已改为跳跃键，↓ 不再使用；vy 交给重力控制

    def update_ai(self, dt):
        """
        简单 AI：approach 接近、attack 攻击、retreat 后退。
        每 0.3 秒决策一次；进入攻击距离且技能冷却好了才出招；血量低时后退。
        """
        ai = self.player2
        target = self.player1
        now = pygame.time.get_ticks()

        if ai.state in ("attack", "hurt") or not ai.alive or not target.alive:
            ai.vx = 0
            return

        if now - ai.ai_decision_time >= 300:
            ai.ai_decision_time = now                 # 记录本次决策时间
            distance = abs(ai.x - target.x)           # 与目标水平距离

            # 血量低于 35% 且敌人较近时后退。用比例判断，血量调大后依然有效
            if ai.hp < ai.max_hp * 0.35 and distance < 220:
                # 血量低且敌人较近：后退
                ai.ai_state = "retreat"
                ai.ai_move_dir = 1 if ai.x < target.x else -1
            elif distance <= 180:
                # 进入攻击距离：尝试出招
                ai.ai_state = "attack"
                ai.ai_move_dir = 0

                # 距离远一点时优先用长手技能，近身时优先普通拳
                if distance > 120:
                    order = ["L", "K", "U", "J"]
                else:
                    order = ["J", "K", "L", "U"]

                for key in order:
                    if ai.can_use(key):               # 冷却好了才用
                        ai.try_skill(key)
                        break
            else:
                # 距离太远：接近对手
                ai.ai_state = "approach"
                ai.ai_move_dir = 1 if target.x > ai.x else -1

        if ai.state not in ("attack", "hurt"):
            ai.vx = ai.ai_move_dir * ai.speed * 0.85
        else:
            ai.vx = 0

    def update_projectiles(self, dt):
        """更新飞行道具，检测是否命中目标或超时。"""
        for projectile in self.projectiles[:]:
            target = self.player2 if projectile.owner is self.player1 else self.player1
            projectile.update(dt)                     # 先移动

            if target.alive and projectile.rect().colliderect(target.hurtbox()):
                # 能量块命中：扣血、受击、击退、震动
                target.take_damage(projectile.damage, projectile.x)
                self.trigger_shake(4)
                if projectile in self.projectiles:
                    self.projectiles.remove(projectile)
                continue

            if projectile.life <= 0 or projectile.x < -100 or projectile.x > SCREEN_WIDTH + 100:
                self.projectiles.remove(projectile)   # 超时或飞出屏幕就消失

    def separate_fighters(self):
        """避免两个角色完全重叠。"""
        p1 = self.player1
        p2 = self.player2
        delta = p2.x - p1.x
        min_distance = 42
        if abs(delta) < min_distance:
            sign = 1 if delta >= 0 else -1
            overlap = min_distance - abs(delta)
            p1.x -= overlap / 2 * sign
            p2.x += overlap / 2 * sign
            p1.clamp()
            p2.clamp()

    def update(self, dt):
        if self.result_text:
            # 战斗结束后停止逻辑更新，只让震动自然衰减
            self.shake_time = max(0.0, self.shake_time - dt)
            return

        self.update_player_movement()                 # 读玩家按键
        if self.game.battle_mode == 2:
            self.update_ai(dt)                        # 单人模式更新 AI

        hit1 = self.player1.update(dt, self.player2, self.projectiles)
        hit2 = self.player2.update(dt, self.player1, self.projectiles)
        if hit1 or hit2:
            self.trigger_shake(5)                     # 近身命中触发震动

        self.update_projectiles(dt)                   # 飞行道具单独更新
        self.separate_fighters()                      # 防止重叠

        if self.shake_time > 0:                       # 震动倒计时
            self.shake_time = max(0.0, self.shake_time - dt)

        # 敌方血条归零：显示“击败敌人”
        if not self.player2.alive:
            self.result_text = "击败敌人"
            self.result_time = pygame.time.get_ticks()
        elif not self.player1.alive:
            # 双人模式下玩家 1 被击败时的提示
            self.result_text = "玩家一被击败"
            self.result_time = pygame.time.get_ticks()

    def draw_health_bar(self, screen, x, y, w, h, fighter, from_right=False):
        """画一条血条。from_right=True 时从右往左减少，适合右侧角色。"""
        label = fighter.name + "  " + str(fighter.hp) + " / " + str(fighter.max_hp)
        screen.blit(render_text(label, 18, WHITE), (x, y - 24))

        pygame.draw.rect(screen, DARK_GRAY, (x, y, w, h))  # 血条底色

        ratio = max(0, fighter.hp / fighter.max_hp)        # 血量比例 0~1
        fill_w = int(w * ratio)
        if ratio > 0.5:
            fill_color = GREEN                             # 血量充足：绿色
        elif ratio > 0.25:
            fill_color = YELLOW                            # 血量偏低：黄色
        else:
            fill_color = RED                               # 血量危险：红色

        if from_right:
            fill_x = x + w - fill_w                        # 右侧角色血条从右向左
        else:
            fill_x = x                                     # 左侧角色血条从左向右
        pygame.draw.rect(screen, fill_color, (fill_x, y, fill_w, h))
        pygame.draw.rect(screen, WHITE, (x, y, w, h), 2)   # 白色描边

    def draw_skill_hints(self, screen, fighter, x, y, title):
        """底部技能提示：冷却中变灰，可用时显示白色。"""
        screen.blit(render_text(title, 18, YELLOW), (x, y))
        now_y = y + 24

        for i, key in enumerate(SKILL_KEYS):
            skill = fighter.hero["skills"][key]
            remain = fighter.cooldown_remain(key)
            # 空中可用的技能加一个 “空” 标记，方便玩家知道哪些能跳起来放
            air_mark = " [空中可放]" if skill.get("air_ok", False) else ""
            if remain <= 0:
                color = WHITE
                text = key + "  " + skill["name"] + air_mark + "  就绪"
            else:
                color = GRAY
                text = key + "  " + skill["name"] + air_mark + "  冷却 " + str(round(remain / 1000.0, 1)) + "s"
            screen.blit(render_text(text, 14, color), (x, now_y + i * 18))

    def draw(self, screen):
        draw_background(screen)

        # 屏幕震动：只改变绘制偏移，碰撞一直用角色的逻辑坐标
        offx = 0
        offy = 0
        if self.shake_time > 0:
            offx = random.randint(-self.shake_amount, self.shake_amount)
            offy = random.randint(-self.shake_amount // 2, self.shake_amount // 2)

        # 擂台边缘线：跟着震动偏移，让命中时的震动更明显
        pygame.draw.line(
            screen, FLOOR_LINE,
            (offx, HORIZON + offy), (SCREEN_WIDTH + offx, HORIZON + offy), 2
        )

        # 背景观众：在角色之前绘制，所以站在擂台后方；
        # 分出胜负后 excited=True，小人们跳得更欢。
        draw_cheer_crowd(
            screen, pygame.time.get_ticks(),
            excited=bool(self.result_text), offx=offx, offy=offy
        )

        # 画世界物体：飞行道具和角色
        for projectile in self.projectiles:
            projectile.draw(screen, offx, offy)
        self.player1.draw(screen, offx, offy)
        self.player2.draw(screen, offx, offy)

        # 顶部信息不跟随震动，保持 UI 稳定（标题用轻微呼吸，字号变化小不影响阅读）
        title = "当前出战英雄：" + self.player1.name + "    敌方英雄：" + self.player2.name
        draw_animated_text(screen, title, 12, 22, WHITE,
                           mode="pulse", ticks=pygame.time.get_ticks())
        self.draw_health_bar(screen, 40, 60, 300, 20, self.player1, from_right=False)
        self.draw_health_bar(screen, 460, 60, 300, 20, self.player2, from_right=True)

        # AI 当前状态，方便观察状态机
        if self.game.battle_mode == 2:
            screen.blit(
                render_text("AI 状态：" + self.player2.ai_state, 16, BLUE),
                (330, 90),
            )

        # 底部技能冷却提示
        self.draw_skill_hints(
            screen, self.player1, 30, 420,
            "玩家1：A/D 移动，W 跳跃(可二段跳)，J/K/L/U 技能"
        )
        if self.game.battle_mode == 1:
            self.draw_skill_hints(
                screen, self.player2, 430, 420,
                "玩家2：←/→ 移动，↑ 跳跃，主键盘1/2/3/4技能"
            )
        else:
            screen.blit(
                render_text("单人模式：敌方由 AI 控制", 18, GRAY),
                (560, 500),
            )

        # 分出胜负后的提示覆盖层
        if self.result_text:
            # 半透明深色遮罩，让提示文字在背景上也看得清
            overlay = pygame.Surface((500, 150), pygame.SRCALPHA)
            overlay.fill((10, 10, 28, 225))
            screen.blit(overlay, (150, 220))
            pygame.draw.rect(screen, WHITE, (150, 220, 500, 150), 3)
            # 胜负文字：呼吸放大 + 弹跳，突出“击败敌人”的瞬间
            result_ticks = pygame.time.get_ticks()
            draw_animated_text(screen, self.result_text, 248, 52, YELLOW,
                               mode="pulse", ticks=result_ticks)
            draw_animated_text(screen, "按空格进入第四章（ESC 也可直接进入）", 320, 22, WHITE,
                               mode="bounce", ticks=result_ticks)


# ============================================================
# 九、第四章：结束界面
# ============================================================

class EndState(GameState):
    """
    显示结束文字。
    进入时开始计时，5 秒内没有任何键盘操作自动回第一章。
    任意键盘按键都会重置计时；按 R 立即回第一章。
    """

    def on_enter(self):
        self.last_key_time = pygame.time.get_ticks()  # 进入第四章的时间

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            self.last_key_time = pygame.time.get_ticks()  # 任意键盘操作都刷新计时
            if event.key == pygame.K_r:
                self.game.set_state(STATE_START)          # R 立即重新开始

    def update(self, dt):
        now = pygame.time.get_ticks()
        if now - self.last_key_time > 5000:               # 超过 5 秒无键盘操作
            self.game.set_state(STATE_START)              # 自动返回第一章

    def draw(self, screen):
        draw_background(screen)
        ticks = pygame.time.get_ticks()
        # “游戏结束”用彩虹呼吸，“感谢游玩”淡入淡出，错开相位更耐看
        draw_animated_text(screen, "游戏结束", 148, 64, YELLOW,
                           mode="rainbow", ticks=ticks)
        draw_animated_text(screen, "感谢游玩", 250, 44, WHITE,
                           mode="fade", ticks=ticks, phase=1.0)
        draw_animated_text(screen, "按 R 键重新开始游戏", 348, 28, GREEN,
                           mode="bounce", ticks=ticks)

        elapsed = ticks - self.last_key_time
        remain = max(0, (5000 - elapsed) / 1000.0)
        draw_centered_text(screen, "无操作 " + str(round(remain, 1)) + " 秒后自动返回", 420, 20, GRAY)
