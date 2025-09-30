import cv2
import os
import glob
import argparse
import random

# 为不同的类别定义一个颜色映射
# 使用 .get(class_name, default_color) 可以在类别不存在时提供一个默认颜色
# 这里我们用一个函数动态生成随机颜色，这样就不需要预先定义所有类别#
#
#  f"{class_name} {confidence:.6f} {int(x1)} {int(y1)} {int(x2)} {int(y2)
CLASS_COLORS = {}

def get_color(class_name):
    """为给定的类别名称分配一个随机但固定的颜色"""
    if class_name not in CLASS_COLORS:
        # 使用hash确保同一类别名称总是生成相同的颜色
        # 我们用名称的hash值作为随机种子
        random.seed(hash(class_name))
        color = [random.randint(0, 255) for _ in range(3)]
        CLASS_COLORS[class_name] = tuple(color)
    return CLASS_COLORS[class_name]

def visualize(image_dir, label_dir, output_dir):
    """
    读取图像和标签文件，并将检测框可视化后保存。

    :param image_dir: 存放原始图像的目录。
    :param label_dir: 存放txt格式标签文件的目录。
    :param output_dir: 存放可视化结果的目录。
    """
    # 确保输出目录存在
    os.makedirs(output_dir, exist_ok=True)
    print(f"结果将保存到: {output_dir}")

    # 支持的图像格式
    supported_formats = ['.jpg', '.jpeg', '.png', '.bmp', '.tiff']

    # 查找所有的txt标签文件
    label_files = glob.glob(os.path.join(label_dir, '*.txt'))
    
    if not label_files:
        print(f"警告: 在 '{label_dir}' 目录中没有找到.txt文件。")
        return

    print(f"找到了 {len(label_files)} 个标签文件。开始处理...")

    # 遍历所有标签文件
    for label_path in label_files:
        # --- 1. 找到对应的图像文件 ---
        base_name = os.path.splitext(os.path.basename(label_path))[0]
        image_path = None
        for fmt in supported_formats:
            potential_path = os.path.join(image_dir, base_name + fmt)
            if os.path.exists(potential_path):
                image_path = potential_path
                break
        
        if not image_path:
            print(f"警告: 找不到标签文件 '{os.path.basename(label_path)}' 对应的图像，已跳过。")
            continue

        # --- 2. 读取图像 ---
        image = cv2.imread(image_path)
        if image is None:
            print(f"错误: 无法读取图像 '{image_path}'，已跳过。")
            continue
            
        print(f"正在处理: {os.path.basename(image_path)}")

        # --- 3. 读取并解析标签文件 ---
        with open(label_path, 'r') as f:
            lines = f.readlines()

        for line in lines:
            line = line.strip()
            if not line:
                continue
                
            try:
                parts = line.split()
                class_name = parts[0]
                confidence = float(parts[1])
                x1 = int(parts[2])
                y1 = int(parts[3])
                x2 = int(parts[4])
                y2 = int(parts[5])

                # --- 4. 绘制边界框和标签 ---
                color = get_color(class_name)
                
                # 绘制矩形框
                cv2.rectangle(image, (x1, y1), (x2, y2), color, thickness=2)

                # 准备标签文本
                label_text = f"{class_name} {confidence:.2f}"
                
                # 计算文本大小，用于绘制背景
                (text_width, text_height), baseline = cv2.getTextSize(label_text, cv2.FONT_HERSHEY_SIMPLEX, 0.7, 2)

                # 绘制文本背景框
                cv2.rectangle(image, (x1, y1 - text_height - baseline - 5), (x1 + text_width, y1), color, -1)
                
                # 绘制文本
                cv2.putText(image, label_text, (x1, y1 - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)

            except (IndexError, ValueError) as e:
                print(f"警告: 无法解析行 '{line}' 在文件 '{label_path}' 中。错误: {e}")

        # --- 5. 保存结果图像 ---
        output_path = os.path.join(output_dir, os.path.basename(image_path))
        cv2.imwrite(output_path, image)

    print("处理完成！")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="将TXT格式的检测结果可视化到图像上。")
    parser.add_argument('--image-dir', type=str, required=True, help='存放原始图像的目录路径。')
    parser.add_argument('--label-dir', type=str, required=True, help='存放TXT标签文件的目录路径。')
    parser.add_argument('--output-dir', type=str, default='./output', help='存放可视化结果的目录路径（默认为 ./output）。')
    
    args = parser.parse_args()

    visualize(args.image_dir, args.label_dir, args.output_dir)

    