"""
桌面宠物 - Desktop Pet
一个可爱的桌面宠物应用
"""
import tkinter as tk
from tkinter import Menu
import random
import math

class DesktopPet:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("桌面宠物")

        # 窗口设置
        self.root.overrideredirect(True)  # 无边框
        self.root.attributes('-topmost', True)  # 置顶
        self.root.attributes('-transparentcolor', 'white')  # 透明背景

        # 窗口大小
        self.window_width = 200
        self.window_height = 280

        # 获取屏幕尺寸
        self.screen_width = self.root.winfo_screenwidth()
        self.screen_height = self.root.winfo_screenheight()

        # 初始位置（屏幕中央）
        x = (self.screen_width - self.window_width) // 2
        y = (self.screen_height - self.window_height) // 2
        self.root.geometry(f'{self.window_width}x{self.window_height}+{x}+{y}')

        # 创建画布
        self.canvas = tk.Canvas(
            self.root,
            width=self.window_width,
            height=self.window_height,
            bg='white',
            highlightthickness=0
        )
        self.canvas.pack()

        # 状态变量
        self.state = 'idle'  # idle, walking, sleeping, playing
        self.is_dragging = False
        self.drag_start_x = 0
        self.drag_start_y = 0
        self.drag_start_window_y = 0
        self.walk_direction = 1
        self.walk_timer = None
        self.animation_timer = None
        self.random_action_timer = None

        # 动画变量
        self.animation_frame = 0
        self.float_offset = 0

        # Q弹效果变量
        self.velocity_y = 0  # 垂直速度
        self.gravity = 0.8  # 重力加速度
        self.is_falling = False  # 是否在下落中
        self.ground_y = 0  # 地面位置（屏幕底部）
        self.bounce_damping = 0.7  # 反弹阻尼
        self.squash_amount = 0  # 挤压变形量

        # 番茄钟变量
        self.pomodoro_enabled = False  # 番茄钟是否启动
        self.pomodoro_state = 'focus'  # 'focus' 或 'break'
        self.pomodoro_time_left = 25 * 60  # 剩余秒数
        self.pomodoro_timer = None  # 定时器ID

        # 皮肤系统
        self.current_skin = 'pink'  # 'pink' 或 'fox'

        # 创建番茄钟显示标签
        self.time_label = tk.Label(
            self.canvas,
            text="",
            font=("Arial", 14, "bold"),
            bg='white',
            fg='#ff6b6b'
        )
        self.time_label.place(x=10, y=10)

        # 绘制宠物
        self.draw_pet()

        # 绑定事件
        self.canvas.bind('<Button-1>', self.start_drag)
        self.canvas.bind('<B1-Motion>', self.do_drag)
        self.canvas.bind('<ButtonRelease-1>', self.stop_drag)
        self.canvas.bind('<Button-3>', self.show_menu)
        self.canvas.bind('<Double-Button-1>', self.on_double_click)

        # 启动动画
        self.animate()

        # 启动随机行为
        self.schedule_random_action()

    def draw_pet(self):
        """绘制宠物"""
        self.canvas.delete('all')

        if self.current_skin == 'pink':
            self.draw_pink_pet()
        elif self.current_skin == 'fox':
            self.draw_fox_pet()

    def draw_pink_pet(self):
        """绘制粉色宠物"""
        center_x = self.window_width // 2
        center_y = self.window_height // 2

        # 根据状态调整位置
        y_offset = 0
        squash_scale_y = 1.0  # 垂直挤压
        squash_scale_x = 1.0  # 水平拉伸

        if self.state == 'idle' and not self.is_falling:
            y_offset = math.sin(self.float_offset) * 10
        elif self.state == 'playing':
            y_offset = -abs(math.sin(self.animation_frame * 0.3)) * 30

        # Q弹效果：挤压变形
        if self.squash_amount > 0:
            # 落地时：垂直压扁，水平拉宽
            squash_scale_y = 1.0 - self.squash_amount * 0.3
            squash_scale_x = 1.0 + self.squash_amount * 0.2
            self.squash_amount *= 0.85  # 逐渐恢复

        # 身体（椭圆形）- 应用挤压效果
        body_width = int(70 * squash_scale_x)
        body_height = int(90 * squash_scale_y)
        body_x = center_x - body_width // 2
        body_y = center_y + 20 + y_offset

        self.canvas.create_oval(
            body_x, body_y,
            body_x + body_width, body_y + body_height,
            fill='#ffccd5',
            outline='#ff9aa2',
            width=2
        )

        # 小手手（左右各一个）- 应用挤压
        hand_size = int(20 * squash_scale_x)
        # 左手
        self.canvas.create_oval(
            body_x - 10, body_y + 30,
            body_x + hand_size - 10, body_y + 30 + hand_size,
            fill='#ffb3ba',
            outline='#ff9aa2',
            width=2
        )
        # 右手
        self.canvas.create_oval(
            body_x + body_width - 10, body_y + 30,
            body_x + body_width + hand_size - 10, body_y + 30 + hand_size,
            fill='#ffb3ba',
            outline='#ff9aa2',
            width=2
        )

        # 小脚脚（底部两个）- 应用挤压
        foot_width = int(25 * squash_scale_x)
        foot_height = int(15 * squash_scale_y)
        # 左脚
        self.canvas.create_oval(
            body_x + 5, body_y + body_height - 10,
            body_x + 5 + foot_width, body_y + body_height - 10 + foot_height,
            fill='#ffb3ba',
            outline='#ff9aa2',
            width=2
        )
        # 右脚
        self.canvas.create_oval(
            body_x + body_width - 5 - foot_width, body_y + body_height - 10,
            body_x + body_width - 5, body_y + body_height - 10 + foot_height,
            fill='#ffb3ba',
            outline='#ff9aa2',
            width=2
        )

        # 头部（粉色渐变圆）- 应用挤压
        head_size = int(80 * min(squash_scale_x, squash_scale_y))
        head_x = center_x - head_size // 2
        head_y = center_y - head_size // 2 + y_offset - 20

        # 创建头部（使用椭圆模拟）
        self.canvas.create_oval(
            head_x, head_y,
            head_x + head_size, head_y + head_size,
            fill='#ffb3ba',
            outline='#ff9aa2',
            width=2
        )

        # 耳朵
        ear_size = 25
        ear_height = 35

        # 左耳
        left_ear = [
            head_x + 10, head_y + 10,
            head_x + 10, head_y - ear_height + 10,
            head_x + ear_size + 10, head_y + 10
        ]
        self.canvas.create_polygon(
            left_ear,
            fill='#ffb3ba',
            outline='#ff9aa2',
            width=2,
            smooth=True
        )

        # 右耳
        right_ear = [
            head_x + head_size - 10, head_y + 10,
            head_x + head_size - 10, head_y - ear_height + 10,
            head_x + head_size - ear_size - 10, head_y + 10
        ]
        self.canvas.create_polygon(
            right_ear,
            fill='#ffb3ba',
            outline='#ff9aa2',
            width=2,
            smooth=True
        )

        # 眼睛 - 更大更可爱
        eye_size = 15
        eye_y = head_y + 30

        if self.state == 'sleeping':
            # 睡觉时眼睛是弯弯的线条（笑眯眯）
            self.canvas.create_arc(
                head_x + 15, eye_y - 5,
                head_x + 15 + eye_size + 5, eye_y + 5,
                start=180, extent=180,
                outline='#333333',
                width=3,
                style='arc'
            )
            self.canvas.create_arc(
                head_x + head_size - 15 - eye_size - 5, eye_y - 5,
                head_x + head_size - 15, eye_y + 5,
                start=180, extent=180,
                outline='#333333',
                width=3,
                style='arc'
            )
        else:
            # 正常眼睛 - 大大的有神的眼睛
            blink = self.animation_frame % 100 == 0
            if blink:
                eye_height = 3
            else:
                eye_height = eye_size

            # 左眼（外圈）
            self.canvas.create_oval(
                head_x + 18, eye_y - eye_height // 2,
                head_x + 18 + eye_size, eye_y + eye_height // 2,
                fill='#333333'
            )
            # 左眼高光
            if not blink:
                self.canvas.create_oval(
                    head_x + 24, eye_y - 3,
                    head_x + 28, eye_y + 1,
                    fill='white',
                    outline=''
                )

            # 右眼（外圈）
            self.canvas.create_oval(
                head_x + head_size - 18 - eye_size, eye_y - eye_height // 2,
                head_x + head_size - 18, eye_y + eye_height // 2,
                fill='#333333'
            )
            # 右眼高光
            if not blink:
                self.canvas.create_oval(
                    head_x + head_size - 24, eye_y - 3,
                    head_x + head_size - 20, eye_y + 1,
                    fill='white',
                    outline=''
                )

    def draw_fox_pet(self):
        """绘制九尾狐皮肤"""
        center_x = self.window_width // 2
        center_y = self.window_height // 2

        # 根据状态调整位置
        y_offset = 0
        squash_scale_y = 1.0
        squash_scale_x = 1.0

        if self.state == 'idle' and not self.is_falling:
            y_offset = math.sin(self.float_offset) * 10
        elif self.state == 'playing':
            y_offset = -abs(math.sin(self.animation_frame * 0.3)) * 30

        if self.squash_amount > 0:
            squash_scale_y = 1.0 - self.squash_amount * 0.3
            squash_scale_x = 1.0 + self.squash_amount * 0.2
            self.squash_amount *= 0.85

        # 九条尾巴（在身体后面）
        tail_base_x = center_x
        tail_base_y = center_y + 80 + y_offset

        for i in range(9):
            angle = -80 + i * 20  # 尾巴扇形展开
            tail_wave = math.sin(self.float_offset + i * 0.5) * 10

            # 尾巴的三段（渐变效果）
            for segment in range(3):
                segment_length = 35 - segment * 8
                segment_width = 25 - segment * 5

                x_offset_t = math.cos(math.radians(angle + tail_wave)) * (20 + segment * 25)
                y_offset_t = math.sin(math.radians(angle + tail_wave)) * (20 + segment * 25) - segment * 10

                # 尾巴渐变色：白色到淡蓝色
                colors = ['#e6f2ff', '#cce5ff', '#b3d9ff']

                self.canvas.create_oval(
                    tail_base_x + x_offset_t - segment_width,
                    tail_base_y + y_offset_t - segment_width,
                    tail_base_x + x_offset_t + segment_width,
                    tail_base_y + y_offset_t + segment_width,
                    fill=colors[segment],
                    outline='#99ccff',
                    width=1
                )

        # 身体（白色毛茸茸的）
        body_width = int(65 * squash_scale_x)
        body_height = int(85 * squash_scale_y)
        body_x = center_x - body_width // 2
        body_y = center_y + 20 + y_offset

        self.canvas.create_oval(
            body_x, body_y,
            body_x + body_width, body_y + body_height,
            fill='#f0f8ff',
            outline='#b8d4f1',
            width=2
        )

        # 四只小爪子
        paw_size = 18
        # 前爪
        for x_off in [-20, 20]:
            self.canvas.create_oval(
                center_x + x_off - paw_size//2, body_y + body_height - 15,
                center_x + x_off + paw_size//2, body_y + body_height,
                fill='#e6f0fa',
                outline='#b8d4f1',
                width=1
            )

        # 头部（可爱的狐狸头）
        head_size = 75
        head_x = center_x - head_size // 2
        head_y = center_y - 60 + y_offset

        self.canvas.create_oval(
            head_x, head_y,
            head_x + head_size, head_y + head_size,
            fill='#ffffff',
            outline='#b8d4f1',
            width=2
        )

        # 狐狸耳朵（尖尖的三角形）
        ear_points_left = [
            head_x + 15, head_y + 25,
            head_x + 10, head_y - 15,
            head_x + 30, head_y + 20
        ]
        self.canvas.create_polygon(
            ear_points_left,
            fill='#ffffff',
            outline='#b8d4f1',
            width=2,
            smooth=True
        )
        # 耳朵内部（深色）
        inner_ear_left = [
            head_x + 17, head_y + 20,
            head_x + 13, head_y,
            head_x + 25, head_y + 18
        ]
        self.canvas.create_polygon(
            inner_ear_left,
            fill='#d4e5f7',
            outline='',
            smooth=True
        )

        ear_points_right = [
            head_x + head_size - 15, head_y + 25,
            head_x + head_size - 10, head_y - 15,
            head_x + head_size - 30, head_y + 20
        ]
        self.canvas.create_polygon(
            ear_points_right,
            fill='#ffffff',
            outline='#b8d4f1',
            width=2,
            smooth=True
        )
        inner_ear_right = [
            head_x + head_size - 17, head_y + 20,
            head_x + head_size - 13, head_y,
            head_x + head_size - 25, head_y + 18
        ]
        self.canvas.create_polygon(
            inner_ear_right,
            fill='#d4e5f7',
            outline='',
            smooth=True
        )

        # 蓝色大眼睛
        eye_size = 16
        eye_y = head_y + 35

        if self.state == 'sleeping':
            # 睡觉时眼睛闭着
            self.canvas.create_arc(
                head_x + 18, eye_y - 5,
                head_x + 18 + eye_size, eye_y + 5,
                start=180, extent=180,
                outline='#4a90e2',
                width=3,
                style='arc'
            )
            self.canvas.create_arc(
                head_x + head_size - 18 - eye_size, eye_y - 5,
                head_x + head_size - 18, eye_y + 5,
                start=180, extent=180,
                outline='#4a90e2',
                width=3,
                style='arc'
            )
        else:
            blink = self.animation_frame % 100 == 0
            if blink:
                eye_height = 3
            else:
                eye_height = eye_size

            # 左眼 - 蓝色渐变
            self.canvas.create_oval(
                head_x + 18, eye_y - eye_height // 2,
                head_x + 18 + eye_size, eye_y + eye_height // 2,
                fill='#4a90e2',
                outline='#2e5c8a'
            )
            if not blink:
                # 眼睛高光
                self.canvas.create_oval(
                    head_x + 24, eye_y - 4,
                    head_x + 28, eye_y,
                    fill='#a3d5ff',
                    outline=''
                )
                self.canvas.create_oval(
                    head_x + 20, eye_y + 2,
                    head_x + 23, eye_y + 5,
                    fill='white',
                    outline=''
                )

            # 右眼
            self.canvas.create_oval(
                head_x + head_size - 18 - eye_size, eye_y - eye_height // 2,
                head_x + head_size - 18, eye_y + eye_height // 2,
                fill='#4a90e2',
                outline='#2e5c8a'
            )
            if not blink:
                self.canvas.create_oval(
                    head_x + head_size - 24, eye_y - 4,
                    head_x + head_size - 20, eye_y,
                    fill='#a3d5ff',
                    outline=''
                )
                self.canvas.create_oval(
                    head_x + head_size - 20, eye_y + 2,
                    head_x + head_size - 17, eye_y + 5,
                    fill='white',
                    outline=''
                )

        # 小鼻子
        nose_y = head_y + 50
        self.canvas.create_oval(
            center_x - 4, nose_y,
            center_x + 4, nose_y + 6,
            fill='#333333'
        )

        # 微笑的嘴巴
        mouth_y = head_y + 55
        self.canvas.create_arc(
            center_x - 15, mouth_y + 5,
            center_x + 15, mouth_y - 5,
            start=0, extent=-180,
            outline='#666666',
            width=2,
            style='arc'
        )

        # 额头上的蓝色宝石装饰
        gem_y = head_y + 15
        self.canvas.create_polygon(
            [center_x, gem_y - 8,
             center_x - 6, gem_y,
             center_x, gem_y + 8,
             center_x + 6, gem_y],
            fill='#4a90e2',
            outline='#2e5c8a',
            width=2
        )
        # 宝石高光
        self.canvas.create_oval(
            center_x - 2, gem_y - 3,
            center_x + 1, gem_y,
            fill='#a3d5ff',
            outline=''
        )

        # 腮红
        blush_size = 15
        blush_y = head_y + head_size // 2
        # 左侧腮红
        self.canvas.create_oval(
            head_x + 5, blush_y,
            head_x + 5 + blush_size, blush_y + blush_size,
            fill='#ffaaaa',
            outline=''
        )
        # 右侧腮红
        self.canvas.create_oval(
            head_x + head_size - 5 - blush_size, blush_y,
            head_x + head_size - 5, blush_y + blush_size,
            fill='#ffaaaa',
            outline=''
        )

        # 嘴巴 - 真正开心的笑容（向上弯）
        mouth_y = head_y + head_size - 25
        mouth_width = 30

        if self.state == 'sleeping':
            # 睡觉时嘴巴小小的
            self.canvas.create_arc(
                center_x - 10, mouth_y + 5,
                center_x + 10, mouth_y - 5,
                start=0, extent=-180,
                outline='#333333',
                width=2,
                style='arc'
            )
        else:
            # 开心的大笑容！（向上弯的弧线）
            self.canvas.create_arc(
                center_x - mouth_width // 2, mouth_y + 10,
                center_x + mouth_width // 2, mouth_y - 10,
                start=0, extent=-180,
                outline='#333333',
                width=3,
                style='arc'
            )
            # 玩耍时更开心，嘴巴张开
            if self.state == 'playing':
                self.canvas.create_oval(
                    center_x - 6, mouth_y + 2,
                    center_x + 6, mouth_y + 10,
                    fill='#ff6b6b',
                    outline=''
                )

    def animate(self):
        """动画循环"""
        self.animation_frame += 1
        self.float_offset += 0.1

        self.draw_pet()

        # 继续动画
        self.animation_timer = self.root.after(50, self.animate)

    def fall_animation(self):
        """重力下落动画"""
        if not self.is_falling:
            return

        # 获取当前位置
        x = self.root.winfo_x()
        y = self.root.winfo_y()

        # 应用重力加速度
        self.velocity_y += self.gravity

        # 更新位置
        y += int(self.velocity_y)

        # 检测是否落地
        if y >= self.ground_y:
            y = self.ground_y

            # 计算反弹速度（拉得越高，落得越快，反弹越强）
            bounce_strength = abs(self.velocity_y) * self.bounce_damping

            # Q弹效果：落地时挤压变形
            self.squash_amount = min(abs(self.velocity_y) / 20, 1.0)

            if bounce_strength > 2:
                # 反弹
                self.velocity_y = -bounce_strength
            else:
                # 停止下落
                self.is_falling = False
                self.velocity_y = 0

        # 更新窗口位置
        self.root.geometry(f'+{x}+{y}')

        # 继续下落动画
        if self.is_falling:
            self.root.after(16, self.fall_animation)  # 约60fps

    def start_drag(self, event):
        """开始拖动"""
        self.is_dragging = True
        self.is_falling = False
        self.velocity_y = 0
        self.drag_start_x = event.x
        self.drag_start_y = event.y

    def do_drag(self, event):
        """拖动中"""
        if self.is_dragging:
            x = self.root.winfo_x() + event.x - self.drag_start_x
            y = self.root.winfo_y() + event.y - self.drag_start_y
            self.root.geometry(f'+{x}+{y}')

    def stop_drag(self, event):
        """停止拖动 - 开始下落"""
        if self.is_dragging:
            self.is_dragging = False

            # 计算地面位置（屏幕底部 - 窗口高度）
            self.ground_y = self.screen_height - self.window_height

            # 如果在空中，开始下落
            current_y = self.root.winfo_y()
            if current_y < self.ground_y:
                self.is_falling = True
                self.fall_animation()

    def show_menu(self, event):
        """显示右键菜单"""
        menu = Menu(self.root, tearoff=0)

        # 皮肤切换菜单
        skin_menu = Menu(menu, tearoff=0)
        skin_menu.add_command(label="🌸 粉色宠物", command=lambda: self.change_skin('pink'))
        skin_menu.add_command(label="🦊 九尾狐", command=lambda: self.change_skin('fox'))
        menu.add_cascade(label="🎨 切换皮肤", menu=skin_menu)

        menu.add_separator()
        menu.add_command(label="走动", command=self.start_walking)
        menu.add_command(label="睡觉", command=self.start_sleeping)
        menu.add_command(label="玩耍", command=self.start_playing)
        menu.add_separator()

        # 番茄钟菜单
        if self.pomodoro_enabled:
            menu.add_command(label="⏸️ 暂停番茄钟", command=self.stop_pomodoro)
            menu.add_command(label="🔄 重置番茄钟", command=self.reset_pomodoro)
        else:
            menu.add_command(label="🍅 开始番茄钟", command=self.start_pomodoro)

        menu.add_separator()
        menu.add_command(label="退出", command=self.quit_app)

        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            menu.grab_release()

    def on_double_click(self, event):
        """双击事件"""
        if self.state == 'idle':
            self.start_playing()

    def set_state(self, new_state):
        """设置状态"""
        # 清除之前的定时器
        if self.walk_timer:
            self.root.after_cancel(self.walk_timer)
            self.walk_timer = None

        self.state = new_state
        self.animation_frame = 0

    def start_walking(self):
        """开始走动"""
        self.set_state('walking')
        self.walk()

        # 10秒后停止
        self.root.after(10000, lambda: self.set_state('idle'))

    def walk(self):
        """走动逻辑"""
        if self.state != 'walking':
            return

        # 获取当前位置
        x = self.root.winfo_x()
        y = self.root.winfo_y()

        # 移动
        speed = 3
        x += speed * self.walk_direction

        # 边界检测
        if x >= self.screen_width - self.window_width or x <= 0:
            self.walk_direction *= -1

        self.root.geometry(f'+{x}+{y}')

        # 继续走动
        self.walk_timer = self.root.after(50, self.walk)

    def start_sleeping(self):
        """开始睡觉"""
        self.set_state('sleeping')

    def start_playing(self):
        """开始玩耍"""
        self.set_state('playing')

        # 5秒后回到idle
        self.root.after(5000, lambda: self.set_state('idle'))

    def schedule_random_action(self):
        """定时随机行为"""
        # 番茄钟专注时不随机行动
        if self.state == 'idle' and random.random() < 0.2 and not (self.pomodoro_enabled and self.pomodoro_state == 'focus'):
            actions = [self.start_playing, self.start_walking]
            random.choice(actions)()

        # 30秒后再次检查
        self.random_action_timer = self.root.after(30000, self.schedule_random_action)

    def start_pomodoro(self):
        """开始番茄钟"""
        self.pomodoro_enabled = True
        self.pomodoro_state = 'focus'
        self.pomodoro_time_left = 25 * 60  # 25分钟
        self.update_pomodoro()
        self.set_state('idle')  # 专注时保持安静

    def stop_pomodoro(self):
        """暂停番茄钟"""
        self.pomodoro_enabled = False
        if self.pomodoro_timer:
            self.root.after_cancel(self.pomodoro_timer)
            self.pomodoro_timer = None
        self.time_label.config(text="")

    def reset_pomodoro(self):
        """重置番茄钟"""
        self.stop_pomodoro()
        self.start_pomodoro()

    def update_pomodoro(self):
        """更新番茄钟"""
        if not self.pomodoro_enabled:
            return

        # 倒计时
        self.pomodoro_time_left -= 1

        # 格式化时间显示
        minutes = self.pomodoro_time_left // 60
        seconds = self.pomodoro_time_left % 60

        if self.pomodoro_state == 'focus':
            self.time_label.config(text=f"🍅 {minutes:02d}:{seconds:02d}", fg='#ff6b6b')
        else:
            self.time_label.config(text=f"☕ {minutes:02d}:{seconds:02d}", fg='#4CAF50')

        # 时间到
        if self.pomodoro_time_left <= 0:
            if self.pomodoro_state == 'focus':
                # 专注结束，开始休息
                self.pomodoro_state = 'break'
                self.pomodoro_time_left = 5 * 60  # 5分钟休息
                self.show_notification("专注时间结束！", "休息5分钟吧 ☕")
                self.start_playing()  # 庆祝一下
            else:
                # 休息结束，开始新一轮
                self.pomodoro_state = 'focus'
                self.pomodoro_time_left = 25 * 60
                self.show_notification("休息结束！", "开始新一轮专注 🍅")
                self.set_state('idle')

        # 继续倒计时
        self.pomodoro_timer = self.root.after(1000, self.update_pomodoro)

    def show_notification(self, title, message):
        """显示通知（简单的弹窗）"""
        # 创建一个小的通知窗口
        notif = tk.Toplevel(self.root)
        notif.title(title)
        notif.attributes('-topmost', True)
        notif.overrideredirect(True)

        # 位置在宠物旁边
        x = self.root.winfo_x() + self.window_width + 10
        y = self.root.winfo_y()
        notif.geometry(f'220x80+{x}+{y}')

        # 内容
        frame = tk.Frame(notif, bg='#ffb3ba', padx=15, py=15)
        frame.pack(fill='both', expand=True)

        tk.Label(frame, text=title, font=("Arial", 12, "bold"), bg='#ffb3ba', fg='#333').pack()
        tk.Label(frame, text=message, font=("Arial", 10), bg='#ffb3ba', fg='#666').pack(pady=5)

        # 3秒后自动关闭
        notif.after(3000, notif.destroy)

    def change_skin(self, skin_name):
        """切换皮肤"""
        self.current_skin = skin_name
        self.draw_pet()

    def quit_app(self):
        """退出应用"""
        if self.animation_timer:
            self.root.after_cancel(self.animation_timer)
        if self.walk_timer:
            self.root.after_cancel(self.walk_timer)
        if self.random_action_timer:
            self.root.after_cancel(self.random_action_timer)
        if self.pomodoro_timer:
            self.root.after_cancel(self.pomodoro_timer)
        self.root.quit()
        self.root.destroy()

    def run(self):
        """运行应用"""
        self.root.mainloop()

if __name__ == '__main__':
    pet = DesktopPet()
    pet.run()
