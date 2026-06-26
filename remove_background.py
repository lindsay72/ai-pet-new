"""
自动抠图 - 移除白色背景，生成真正的透明PNG
"""
from PIL import Image
import os

def remove_white_background(input_path, output_path):
    """移除白色背景，生成透明PNG"""
    try:
        # 打开图片
        img = Image.open(input_path)
        img = img.convert("RGBA")

        # 获取像素数据
        datas = img.getdata()

        new_data = []
        for item in datas:
            # 检查是否为白色或接近白色的像素
            # 如果RGB都大于240，认为是背景，设为完全透明
            if item[0] > 240 and item[1] > 240 and item[2] > 240:
                new_data.append((255, 255, 255, 0))  # 完全透明
            else:
                new_data.append(item)

        # 更新图片数据
        img.putdata(new_data)

        # 保存为PNG
        img.save(output_path, "PNG")
        print(f"[OK] 处理成功: {os.path.basename(output_path)}")
        return True

    except Exception as e:
        print(f"[ERROR] 处理失败 {input_path}: {e}")
        return False

# 处理所有乘黄图片
image_dir = r'D:\Data\Desktop\乘黄\套图'
output_dir = r'D:\Data\Desktop\乘黄\透明版'

# 创建输出目录
os.makedirs(output_dir, exist_ok=True)

# 图片列表
images = [
    '乘黄_待机Idle.png',
    '乘黄_开心.png',
    '乘黄_吃东西.png',
    '乘黄_困倦.png',
    '乘黄_哭泣.png',
    '乘黄_害羞.png',
    '乘黄_惊讶.png',
    '乘黄_生气.png',
    '乘黄_爱心.png'
]

print("开始处理图片...")
success_count = 0

for image_name in images:
    input_path = os.path.join(image_dir, image_name)
    output_path = os.path.join(output_dir, image_name)

    if os.path.exists(input_path):
        if remove_white_background(input_path, output_path):
            success_count += 1
    else:
        print(f"[ERROR] 文件不存在: {image_name}")

print(f"\n完成！成功处理 {success_count}/{len(images)} 张图片")
print(f"输出目录: {output_dir}")
