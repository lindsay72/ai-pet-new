"""
测试SVG转PNG
"""
from PIL import Image
import io

# 尝试使用svglib和reportlab
try:
    from svglib.svglib import svg2rlg
    from reportlab.graphics import renderPM

    # 读取SVG并转换为PNG
    drawing = svg2rlg(r'D:\Data\Desktop\待机.svg')

    if drawing:
        # 转换为PNG并保存
        renderPM.drawToFile(drawing, 'D:/project/ai-pet-new/daiji_converted.png', fmt='PNG', dpi=72)
        print("SVG转换成功！")

        # 检查转换后的图片
        img = Image.open('D:/project/ai-pet-new/daiji_converted.png')
        print(f"转换后模式: {img.mode}")
        print(f"转换后尺寸: {img.size}")
    else:
        print("SVG读取失败")

except ImportError:
    print("需要安装: pip install svglib reportlab")
except Exception as e:
    print(f"错误: {e}")
