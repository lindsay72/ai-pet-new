from PIL import Image
import numpy as np

try:
    # 测试加载图片
    img = Image.open(r'D:\Data\Desktop\乘黄\套图\乘黄_待机Idle.png')
    print(f"原始模式: {img.mode}")
    print(f"原始尺寸: {img.size}")

    # 转换为RGBA
    img = img.convert("RGBA")
    print(f"转换后模式: {img.mode}")

    # 处理透明度
    data = np.array(img)
    print(f"数组形状: {data.shape}")

    r, g, b, a = data[:,:,0], data[:,:,1], data[:,:,2], data[:,:,3]
    mask = (r > 240) & (g > 240) & (b > 240)
    print(f"白色像素数量: {np.sum(mask)}")

    data[mask, 3] = 0
    img = Image.fromarray(data)

    # 调整大小
    img = img.resize((250, 250), Image.Resampling.LANCZOS)
    print(f"最终尺寸: {img.size}")
    print("处理成功！")

except Exception as e:
    print(f"错误: {e}")
    import traceback
    traceback.print_exc()
