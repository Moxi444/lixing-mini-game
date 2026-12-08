# -*- coding: utf-8 -*-
"""
main.py
=======
主程序入口：负责初始化 Pygame、创建窗口、运行游戏循环、切换四个场景。

新手提示：
1. PyCharm 里直接右键这个文件 Run 'main' 即可运行。
2. 先安装依赖：pip install pygame
3. main.py、settings.py、game_states.py 必须放在同一个文件夹里。
"""

import pygame  # 导入 Pygame 主库

import settings  # 导入全局配置：窗口大小、颜色、状态常量、字体函数等
import game_states  # 导入四个场景类和方块人逻辑


class Game:
    """游戏总控制器：保存窗口、时钟、当前场景，并驱动主循环。"""

    def __init__(self):
        pygame.init()  # 初始化 Pygame 所有子模块（显示、字体、事件等）

        # 创建 800x600 的游戏窗口
        self.screen = pygame.display.set_mode(
            (settings.SCREEN_WIDTH, settings.SCREEN_HEIGHT)
        )
        pygame.display.set_caption("格斗小游戏")  # 设置窗口标题栏文字

        self.clock = pygame.time.Clock()  # 时钟对象，用来控制帧率
        self.running = True               # 主循环是否继续运行

        # 玩家选择结果。选人界面会写入它们，战斗界面会读取它们。
        self.selected_hero = None         # 玩家 1 选中的英雄
        self.player2_hero = None          # 玩家 2 的英雄；单人模式下自动填另一个英雄
        self.battle_mode = None           # 对战模式：1 双人，2 单人挑战 AI

        # 把四个场景对象全部创建好，后面通过状态常量切换。
        self.states = {
            settings.STATE_START: game_states.StartState(self),
            settings.STATE_SELECT: game_states.SelectState(self),
            settings.STATE_FIGHT: game_states.FightState(self),
            settings.STATE_END: game_states.EndState(self),
        }

        self.current_state = settings.STATE_START  # 游戏一开始进入第一章
        self.states[self.current_state].on_enter()  # 调用第一章的进入函数

    def set_state(self, new_state):
        """切换到新场景，并调用新场景的 on_enter 初始化逻辑。"""
        self.current_state = new_state                 # 更新当前状态
        self.states[self.current_state].on_enter()     # 进入新场景时执行一次

    def handle_events(self):
        """处理本帧所有事件：关闭窗口、键盘按键等。"""
        for event in pygame.event.get():               # 遍历事件队列
            if event.type == pygame.QUIT:              # 用户点了右上角关闭按钮
                self.running = False                   # 结束主循环
                return
            # 其他事件交给当前场景自己处理
            self.states[self.current_state].handle_event(event)

    def update(self, dt):
        """更新当前场景逻辑。dt 是上一帧到这一帧经过的秒数。"""
        self.states[self.current_state].update(dt)

    def draw(self):
        """绘制当前场景。"""
        self.states[self.current_state].draw(self.screen)
        pygame.display.flip()  # 把画好的画面刷新到窗口上

    def run(self):
        """游戏主循环：处理事件 -> 更新逻辑 -> 绘制画面 -> 控制帧率。"""
        while self.running:
            dt = self.clock.tick(settings.FPS) / 1000.0  # 限制帧率，并得到 dt（秒）
            self.handle_events()                         # 第一步：处理输入
            self.update(dt)                              # 第二步：更新逻辑
            self.draw()                                  # 第三步：绘制画面

        pygame.quit()  # 主循环结束后关闭 Pygame，释放资源


if __name__ == "__main__":
    # 只有直接运行 main.py 时才启动游戏。
    # 被别的模块 import 时不会自动启动，方便以后扩展。
    game = Game()
    game.run()
