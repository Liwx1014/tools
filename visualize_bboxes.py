import os
import cv2
import random
import argparse
import xml.etree.ElementTree as ET
from pathlib import Path
import numpy as np # 提前导入

# --- 全局颜色映射表，确保同一类别颜色固定 ---
COLOR_MAP = {}

def get_color_for_class(class_name):
    """为每个类别生成一个唯一的、固定的颜色。"""
    if class_name not in COLOR_MAP:
        random.seed(hash(class_name))
        color = [random.randint(0, 255) for _ in range(3)]
        COLOR_MAP[class_name] = tuple(color)
    return COLOR_MAP[class_name]

# =================================================================
# --- 修改部分在这里 ---
# =================================================================
def parse_voc_xml(xml_path):
    """
    解析PASCAL VOC格式的XML文件，提取所有对象。
    :param xml_path: XML文件的路径。
    :return: 包含所有对象信息的列表，每个对象是一个字典。
    """
    objects = []
    try:
        tree = ET.parse(xml_path)
        root = tree.getroot()
        for obj in root.findall('object'):
            class_name = obj.find('name').text
            bndbox = obj.find('bndbox')
            
            # --- 关键修改：先转float，再转int ---
            xmin = int(float(bndbox.find('xmin').text))
            ymin = int(float(bndbox.find('ymin').text))
            xmax = int(float(bndbox.find('xmax').text))
            ymax = int(float(bndbox.find('ymax').text))
            
            objects.append({
                'name': class_name,
                'box': [xmin, ymin, xmax, ymax]
            })
    # 增加对 ValueError 的捕获
    except (ET.ParseError, FileNotFoundError, AttributeError, ValueError) as e:
        print(f"  [警告] 解析XML文件失败: {xml_path}. 错误: {e}")
        return None
    return objects
# =================================================================
# --- 修改结束 ---
# =================================================================

def draw_boxes_on_image(image_path, objects):
    """
    在图像上绘制边界框和类别标签。
    :param image_path: 原始图像的路径。
    :param objects: 从XML解析出的对象列表。
    :return: 绘制了标注的图像 (OpenCV格式的numpy数组)。
    """
    image = cv2.imdecode(np.fromfile(image_path, dtype=np.uint8), cv2.IMREAD_COLOR)

    if objects is None:
        return image

    for obj in objects:
        class_name = obj['name']
        box = obj['box']
        xmin, ymin, xmax, ymax = box
        color = get_color_for_class(class_name)
        cv2.rectangle(image, (xmin, ymin), (xmax, ymax), color, 2)
        label = f"{class_name}"
        (label_width, label_height), baseline = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)
        label_ymin = max(ymin - label_height - 5, 0)
        cv2.rectangle(image, (xmin, label_ymin), (xmin + label_width, ymin), color, -1)
        cv2.putText(image, label, (xmin, ymin - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        
    return image

def visualize_dataset(image_dir, xml_dir, output_dir, max_count=20):
    """
    主函数，遍历数据集并生成可视化结果。
    """
    image_dir = Path(image_dir)
    xml_dir = Path(xml_dir)
    output_dir = Path(output_dir)

    output_dir.mkdir(parents=True, exist_ok=True)
    print(f"可视化结果将保存到: {output_dir.resolve()}")

    image_paths = list(image_dir.glob('*.jpg')) + list(image_dir.glob('*.png')) + list(image_dir.glob('*.jpeg'))
    
    if not image_paths:
        print(f"错误: 在目录 '{image_dir}' 中未找到任何图像文件。")
        return

    random.shuffle(image_paths)
    
    files_to_process = image_paths[:max_count]
    
    print(f"共找到 {len(image_paths)} 张图片，将可视化其中的 {len(files_to_process)} 张。")
    
    for i, image_path in enumerate(files_to_process):
        print(f"[{i+1}/{len(files_to_process)}] 正在处理: {image_path.name}")

        xml_path = xml_dir / f"{image_path.stem}.xml"

        if not xml_path.exists():
            print(f"  [警告] 未找到对应的标注文件，已跳过: {xml_path}")
            continue

        objects = parse_voc_xml(xml_path)
        visualized_image = draw_boxes_on_image(str(image_path), objects)
        output_path = output_dir / image_path.name
        cv2.imencode(output_path.suffix, visualized_image)[1].tofile(str(output_path))
        print(f"  -> 可视化结果已保存至: {output_path}")

    print("\n--- 操作完成 ---")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="可视化VOC数据集的标注框。",
        formatter_class=argparse.RawTextHelpFormatter
    )
    
    parser.add_argument('--image_dir', type=str, required=True, help="源图像文件所在的目录 (A/images)。")
    parser.add_argument('--xml_dir', type=str, required=True, help="源XML标注文件所在的目录 (A/annotations)。")
    parser.add_argument('--output_dir', type=str, required=True, help="用于保存可视化结果的目标目录。")
    parser.add_argument(
        '--count', 
        type=int, 
        default=4000,
        help="要可视化的最大图片数量。\n(默认: 20)"
    )

    args = parser.parse_args()
    
    visualize_dataset(args.image_dir, args.xml_dir, args.output_dir, args.count)