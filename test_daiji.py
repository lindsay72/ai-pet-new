"""
桌面宠物 - 乘黄版（使用待机图测试）
"""
import tkinter as tk
from tkinter import Menu
import random
import math
from PIL import Image, ImageTk
import ctypes

class DesktopPet:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("桌面宠物 - 乘黄")

        # 窗口大小
        self.window_width = 400
        self.window_height = 400

        # 获取屏幕尺寸
        self.screen_width = self.root.winfo_screenwidth()
        self.screen_height = self.root.winfo_screenheight()

        # 初始位置（屏幕中央）
        x = (self.screen_width - self.window_width) // 2
        y = (self.screen_height - self.window_height) // 2
        self.root.geometry(f'{self.window_width}x{self.window_height}+{x}+{y}')

        # 窗口设置
        self.root.overrideredirect(True)
        self.root.attributes('-topmost', True)
        self.root.wm_attributes('-transparentcolor', 'black')
        self.root.config(bg='black')

        # 创建画布
        self.canvas = tk.Canvas(
            self.root,
            width=self.window_width,
            height=self.window_height,
            bg='black',
            highlightthickness=0
        )
        self.canvas.pack()

        # 加载待机图
        self.pet_image = None
        self.load_image()

        # 状态变量
        self.is_dragging = False
        self.drag_start_x = 0
        self.drag_start_y = 0
        self.animation_frame = 0
        self.float_offset = 0

        # 绘制宠物
        self.pet_image_id = None
        self.draw_pet()

        # 绑定事件
        self.canvas.bind('<Button-1>', self.start_drag)
        self.canvas.bind('<B1-Motion>', self.do_drag)
        self.canvas.bind('<ButtonRelease-1>', self.stop_drag)
        self.canvas.bind('<Button-3>', self.show_menu)

        # 启动动画
        self.animate()

    def load_image(self):
        """加载待机图"""
        try:
            img = Image.open(r'D:\Data\Desktop\待机.png')
            print(f"图片模式: {img.mode}")

            # 确保是RGBA模式
            if img.mode != 'RGBA':
                img = img.convert('RGBA')

            # 调整大小
            img = img.resize((350, 350), Image.Resampling.LANCZOS)
            self.pet_image = ImageTk.PhotoImage(img)
            print("待机图加载成功！")
        except Exception as e:
            print(f"加载失败: {e}")

    def draw_pet(self):
        """绘制宠物"""
        self.canvas.delete('pet')

        if self.pet_image:
            center_x = self.window_width // 2
            center_y = self.window_height // 2

            # 悬浮动画
            y_offset = math.sin(self.float_offset) * 15

            self.pet_image_id = self.canvas.create_image(
                center_x,
                center_y + y_offset,
                image=self.pet_image,
                tags='pet'
            )

    def animate(self):
        """动画循环"""
        self.animation_frame += 1
        self.float_offset += 0.08
        self.draw_pet()
        self.root.after(50, self.animate)

    def start_drag(self, event):
        """开始拖动"""
        self.is_dragging = True
        self.drag_start_x = event.x
        self.drag_start_y = event.y

    def do_drag(self, event):
        """拖动中"""
        if self.is_dragging:
            x = self.root.winfo_x() + event.x - self.drag_start_x
            y = self.root.winfo_y() + event.y - self.drag_start_y
            self.root.geometry(f'+{x}+{y}')

    def stop_drag(self, event):
        """停止拖动"""
        self.is_dragging = False

    def show_menu(self, event):
        """显示右键菜单"""
        menu = Menu(self.root, tearoff=0)
        menu.add_command(label="❌ 退出", command=self.quit_app)
        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            menu.grab_release()

    def quit_app(self):
        """退出应用"""
        self.root.quit()
        self.root.destroy()

    def run(self):
        """运行应用"""
        self.root.mainloop()

if __name__ == '__main__':
    pet = DesktopPet()
    pet.run()
