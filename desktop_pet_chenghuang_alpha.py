"""
桌面宠物 - 乘黄版（真正的Alpha透明）
使用分层窗口实现完全透明背景
"""
import tkinter as tk
from tkinter import Menu
import random
import math
from PIL import Image, ImageTk
import os
import ctypes

class DesktopPet:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("桌面宠物 - 乘黄")

        # 窗口大小
        self.window_width = 300
        self.window_height = 300

        # 获取屏幕尺寸
        self.screen_width = self.root.winfo_screenwidth()
        self.screen_height = self.root.winfo_screenheight()

        # 初始位置（屏幕中央）
        x = (self.screen_width - self.window_width) // 2
        y = (self.screen_height - self.window_height) // 2
        self.root.geometry(f'{self.window_width}x{self.window_height}+{x}+{y}')

        # 窗口设置
        self.root.overrideredirect(True)  # 无边框
        self.root.attributes('-topmost', True)  # 置顶

        # 设置窗口为分层窗口以支持真正的alpha透明
        self.root.wm_attributes('-alpha', 1.0)
        self.root.config(bg='black')

        # 使用Windows API设置分层窗口属性
        try:
            hwnd = ctypes.windll.user32.GetParent(self.root.winfo_id())
            style = ctypes.windll.user32.GetWindowLongW(hwnd, -20)  # GWL_EXSTYLE
            style = style | 0x80000  # WS_EX_LAYERED
            ctypes.windll.user32.SetWindowLongW(hwnd, -20, style)
        except:
            pass

        # 创建画布，背景黑色
        self.canvas = tk.Canvas(
            self.root,
            width=self.window_width,
            height=self.window_height,
            bg='black',
            highlightthickness=0
        )
        self.canvas.pack()

        # 状态变量
        self.state = 'idle'
        self.is_dragging = False
        self.drag_start_x = 0
        self.drag_start_y = 0
        self.walk_direction = 1
        self.walk_timer = None
        self.animation_timer = None
        self.random_action_timer = None

        # 动画变量
        self.animation_frame = 0
        self.float_offset = 0

        # Q弹效果变量
        self.velocity_y = 0
        self.gravity = 0.8
        self.is_falling = False
        self.ground_y = 0
        self.bounce_damping = 0.7
        self.squash_amount = 0

        # 番茄钟变量
        self.pomodoro_enabled = False
        self.pomodoro_state = 'focus'
        self.pomodoro_time_left = 25 * 60
        self.pomodoro_timer = None

        # 表情图片字典
        self.pet_images = {}
        self.current_emotion = 'idle'
        self.load_images()

        # 创建番茄钟显示标签
        self.time_label = tk.Label(
            self.root,
            text="",
            font=("Arial", 14, "bold"),
            bg='black',
            fg='#ff6b6b'
        )
        self.time_label.place(x=10, y=10)

        # 绘制宠物
        self.pet_image_id = None

        # 等待窗口显示后再应用透明效果
        self.root.after(100, self.apply_transparency)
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

    def apply_transparency(self):
        """应用窗口透明效果"""
        try:
            # 获取窗口句柄
            hwnd = ctypes.windll.user32.GetParent(self.root.winfo_id())
            # 设置分层窗口属性：LWA_COLORKEY = 1 (使黑色透明)
            ctypes.windll.user32.SetLayeredWindowAttributes(hwnd, 0x00000000, 255, 1)
        except Exception as e:
            print(f"设置透明失败: {e}")

    def load_images(self):
        """加载乘黄的所有表情图片"""
        image_dir = r'D:\Data\Desktop\乘黄\套图'

        # 表情映射：文件名 -> 内部状态名
        emotion_map = {
            '乘黄_待机Idle.png': 'idle',
            '乘黄_开心.png': 'happy',
            '乘黄_吃东西.png': 'eating',
            '乘黄_困倦.png': 'sleeping',
            '乘黄_哭泣.png': 'crying',
            '乘黄_害羞.png': 'shy',
            '乘黄_惊讶.png': 'surprised',
            '乘黄_生气.png': 'angry',
            '乘黄_爱心.png': 'love'
        }

        for filename, emotion in emotion_map.items():
            filepath = os.path.join(image_dir, filename)
            if os.path.exists(filepath):
                try:
                    img = Image.open(filepath)
                    img = img.convert("RGBA")

                    # 不需要处理白色背景，直接使用原图的透明通道
                    # 只需要调整大小
                    img = img.resize((250, 250), Image.Resampling.LANCZOS)
                    self.pet_images[emotion] = ImageTk.PhotoImage(img)
                    print(f"加载 {emotion} 表情成功！")
                except Exception as e:
                    print(f"加载 {filename} 失败: {e}")

        if not self.pet_images:
            print(f"未找到乘黄图片，请检查路径: {image_dir}")

    def get_emotion_for_state(self):
        """根据当前状态返回对应的表情"""
        emotion_mapping = {
            'idle': 'idle',
            'walking': 'happy',
            'sleeping': 'sleeping',
            'playing': 'happy',
            'eating': 'eating',
            'crying': 'crying',
            'surprised': 'surprised',
            'angry': 'angry',
            'love': 'love',
            'shy': 'shy'
        }
        return emotion_mapping.get(self.state, 'idle')

    def draw_pet(self):
        """绘制宠物"""
        self.canvas.delete('pet')

        # 获取当前应该显示的表情
        emotion = self.get_emotion_for_state()

        if emotion in self.pet_images:
            center_x = self.window_width // 2
            center_y = self.window_height // 2

            # 根据状态调整位置
            y_offset = 0
            if self.state == 'idle' and not self.is_falling:
                y_offset = math.sin(self.float_offset) * 10
            elif self.state == 'playing':
                y_offset = -abs(math.sin(self.animation_frame * 0.3)) * 30
            elif self.state == 'walking':
                y_offset = math.sin(self.animation_frame * 0.2) * 5

            self.pet_image_id = self.canvas.create_image(
                center_x,
                center_y + y_offset,
                image=self.pet_images[emotion],
                tags='pet'
            )
        else:
            # 如果没有图片，显示提示文字
            center_x = self.window_width // 2
            center_y = self.window_height // 2

            self.canvas.create_text(
                center_x, center_y,
                text="请将乘黄图片\n放在正确的目录",
                font=("Arial", 12),
                fill='white',
                tags='pet'
            )

    def animate(self):
        """动画循环"""
        self.animation_frame += 1
        self.float_offset += 0.1

        self.draw_pet()
        self.animation_timer = self.root.after(50, self.animate)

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
            self.ground_y = self.screen_height - self.window_height
            current_y = self.root.winfo_y()
            if current_y < self.ground_y:
                self.is_falling = True
                self.fall_animation()

    def fall_animation(self):
        """重力下落动画"""
        if not self.is_falling:
            return

        x = self.root.winfo_x()
        y = self.root.winfo_y()

        self.velocity_y += self.gravity
        y += int(self.velocity_y)

        if y >= self.ground_y:
            y = self.ground_y
            bounce_strength = abs(self.velocity_y) * self.bounce_damping
            self.squash_amount = min(abs(self.velocity_y) / 20, 1.0)

            if bounce_strength > 2:
                self.velocity_y = -bounce_strength
            else:
                self.is_falling = False
                self.velocity_y = 0

        self.root.geometry(f'+{x}+{y}')

        if self.is_falling:
            self.root.after(16, self.fall_animation)

    def show_menu(self, event):
        """显示右键菜单"""
        menu = Menu(self.root, tearoff=0)

        # 基本动作
        menu.add_command(label="🚶 走动", command=self.start_walking)
        menu.add_command(label="😴 睡觉", command=self.start_sleeping)
        menu.add_command(label="🎾 玩耍", command=self.start_playing)
        menu.add_separator()

        # 表情菜单
        emotion_menu = Menu(menu, tearoff=0)
        emotion_menu.add_command(label="😊 开心", command=lambda: self.set_emotion('happy'))
        emotion_menu.add_command(label="😢 哭泣", command=lambda: self.set_emotion('crying'))
        emotion_menu.add_command(label="😮 惊讶", command=lambda: self.set_emotion('surprised'))
        emotion_menu.add_command(label="😠 生气", command=lambda: self.set_emotion('angry'))
        emotion_menu.add_command(label="❤️ 爱心", command=lambda: self.set_emotion('love'))
        emotion_menu.add_command(label="😳 害羞", command=lambda: self.set_emotion('shy'))
        emotion_menu.add_command(label="🍖 吃东西", command=lambda: self.set_emotion('eating'))
        menu.add_cascade(label="🎭 表情", menu=emotion_menu)

        menu.add_separator()

        if self.pomodoro_enabled:
            menu.add_command(label="⏸️ 暂停番茄钟", command=self.stop_pomodoro)
            menu.add_command(label="🔄 重置番茄钟", command=self.reset_pomodoro)
        else:
            menu.add_command(label="🍅 开始番茄钟", command=self.start_pomodoro)

        menu.add_separator()
        menu.add_command(label="❌ 退出", command=self.quit_app)

        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            menu.grab_release()

    def set_emotion(self, emotion):
        """设置表情状态"""
        self.state = emotion
        self.animation_frame = 0
        # 3秒后恢复待机状态
        self.root.after(3000, lambda: self.set_state('idle'))

    def on_double_click(self, event):
        """双击事件"""
        if self.state == 'idle':
            self.start_playing()

    def set_state(self, new_state):
        """设置状态"""
        if self.walk_timer:
            self.root.after_cancel(self.walk_timer)
            self.walk_timer = None
        self.state = new_state
        self.animation_frame = 0

    def start_walking(self):
        """开始走动"""
        self.set_state('walking')
        self.walk()
        self.root.after(10000, lambda: self.set_state('idle'))

    def walk(self):
        """走动逻辑"""
        if self.state != 'walking':
            return

        x = self.root.winfo_x()
        y = self.root.winfo_y()
        speed = 3
        x += speed * self.walk_direction

        if x >= self.screen_width - self.window_width or x <= 0:
            self.walk_direction *= -1

        self.root.geometry(f'+{x}+{y}')
        self.walk_timer = self.root.after(50, self.walk)

    def start_sleeping(self):
        """开始睡觉"""
        self.set_state('sleeping')

    def start_playing(self):
        """开始玩耍"""
        self.set_state('playing')
        self.root.after(5000, lambda: self.set_state('idle'))

    def schedule_random_action(self):
        """定时随机行为"""
        if self.state == 'idle' and random.random() < 0.15 and not (self.pomodoro_enabled and self.pomodoro_state == 'focus'):
            # 随机选择一个表情或动作
            actions = [
                self.start_playing,
                self.start_walking,
                lambda: self.set_emotion('happy'),
                lambda: self.set_emotion('shy'),
                lambda: self.set_emotion('surprised')
            ]
            random.choice(actions)()
        self.random_action_timer = self.root.after(30000, self.schedule_random_action)

    def start_pomodoro(self):
        """开始番茄钟"""
        self.pomodoro_enabled = True
        self.pomodoro_state = 'focus'
        self.pomodoro_time_left = 25 * 60
        self.update_pomodoro()
        self.set_state('idle')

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

        self.pomodoro_time_left -= 1
        minutes = self.pomodoro_time_left // 60
        seconds = self.pomodoro_time_left % 60

        if self.pomodoro_state == 'focus':
            self.time_label.config(text=f"🍅 {minutes:02d}:{seconds:02d}", fg='#ff6b6b')
        else:
            self.time_label.config(text=f"☕ {minutes:02d}:{seconds:02d}", fg='#4CAF50')

        if self.pomodoro_time_left <= 0:
            if self.pomodoro_state == 'focus':
                self.pomodoro_state = 'break'
                self.pomodoro_time_left = 5 * 60
                self.show_notification("专注时间结束！", "休息5分钟吧 ☕")
                self.set_emotion('love')
            else:
                self.pomodoro_state = 'focus'
                self.pomodoro_time_left = 25 * 60
                self.show_notification("休息结束！", "开始新一轮专注 🍅")
                self.set_state('idle')

        self.pomodoro_timer = self.root.after(1000, self.update_pomodoro)

    def show_notification(self, title, message):
        """显示通知"""
        notif = tk.Toplevel(self.root)
        notif.title(title)
        notif.attributes('-topmost', True)
        notif.overrideredirect(True)

        x = self.root.winfo_x() + self.window_width + 10
        y = self.root.winfo_y()
        notif.geometry(f'220x80+{x}+{y}')

        frame = tk.Frame(notif, bg='#FFE5B4', padx=15, pady=15)
        frame.pack(fill='both', expand=True)

        tk.Label(frame, text=title, font=("Arial", 12, "bold"), bg='#FFE5B4', fg='#333').pack()
        tk.Label(frame, text=message, font=("Arial", 10), bg='#FFE5B4', fg='#666').pack(pady=5)

        notif.after(3000, notif.destroy)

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
