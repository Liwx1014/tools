# filter_and_move_annotations.py

import os
import shutil
import argparse
import xml.etree.ElementTree as ET
from ultralytics import YOLO
from tqdm import tqdm

def parse_xml_has_objects(xml_path):
    """
    解析XML文件，判断是否存在<object>标签。
    
    Args:
        xml_path (str): XML文件路径。
        
    Returns:
        bool: 如果存在<object>标签则返回True，否则返回False。
    """
    if not os.path.exists(xml_path):
        return False
    try:
        tree = ET.parse(xml_path)
        root = tree.getroot()
        return len(root.findall('object')) > 0
    except ET.ParseError:
        print(f"\n[Warning] XML文件解析失败: {xml_path}")
        return False

def filter_inconsistent_annotations(model_path, image_dir, annotation_dir, output_dir, confidence_threshold):
    """
    过滤并移动模型检测结果与XML标注不一致的图像和标注文件。

    Args:
        model_path (str): 预训练的YOLO模型路径 (.pt文件)。
        image_dir (str): 待检查的图像目录。
        annotation_dir (str): 对应的XML标注目录。
        output_dir (str): 存放不一致文件的输出目录。
        confidence_threshold (float): 模型检测的置信度阈值。
    """
    # 1. 加载模型
    print(f"正在加载模型: {model_path}...")
    try:
        model = YOLO(model_path)
    except Exception as e:
        print(f"错误：无法加载模型。请检查模型路径和文件是否正确。 {e}")
        return

    # 2. 创建输出目录
    output_image_dir = os.path.join(output_dir, "images")
    output_annotation_dir = os.path.join(output_dir, "annotations")
    os.makedirs(output_image_dir, exist_ok=True)
    os.makedirs(output_annotation_dir, exist_ok=True)
    print(f"不一致的文件将被移动到: {output_dir}")

    # 3. 获取所有图像文件
    image_files = [f for f in os.listdir(image_dir) if f.lower().endswith(('.png', '.jpg', '.jpeg'))]
    
    if not image_files:
        print("错误：在图像目录中未找到任何图像文件。")
        return

    inconsistent_count = 0

    # 4. 遍历所有图像文件
    for image_name in tqdm(image_files, desc="处理进度"):
        image_path = os.path.join(image_dir, image_name)
        base_name = os.path.splitext(image_name)[0]
        xml_path = os.path.join(annotation_dir, base_name + ".xml")

        # 检查XML文件是否存在
        if not os.path.exists(xml_path):
            print(f"\n[跳过] 图像 '{image_name}' 缺少对应的XML标注文件。")
            continue

        # a. 模型检测
        results = model(image_path, conf=confidence_threshold, verbose=False)
        model_has_boxes = len(results[0].boxes) > 0

        # b. 读取XML标注
        xml_has_boxes = parse_xml_has_objects(xml_path)

        # c. 逻辑判断
        condition1 = model_has_boxes and not xml_has_boxes
        condition2 = not model_has_boxes and xml_has_boxes

        if condition1 or condition2:
            inconsistent_count += 1
            reason = "模型检测到目标，但XML无标注" if condition1 else "模型未检测到目标，但XML有标注"
            tqdm.write(f"发现不一致并移动: {image_name} ({reason})")

            # d. 【修改点】移动文件到输出目录，而不是复制
            try:
                
                shutil.move(image_path, output_image_dir)
                shutil.move(xml_path, output_annotation_dir)
            except FileNotFoundError:
                tqdm.write(f"[警告] 移动文件时出错，文件可能已被处理: {image_name}")
            except Exception as e:
                tqdm.write(f"[错误] 移动文件时发生未知错误: {e}")

    print("\n--------------------")
    print("过滤完成！")
    print(f"总共检查了 {len(image_files)} 张图像。")
    print(f"发现了 {inconsistent_count} 个不一致的样本，并已将其从原始目录移动。")
    print(f"详情请查看目录: {output_dir}")
    print("--------------------")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description="过滤并移动YOLO模型检测与XML标注不一致的数据。")
    parser.add_argument('--model', type=str, required=True, help="YOLO模型文件的路径 (例如 'yolov8n.pt')。")
    parser.add_argument('--images', type=str, required=True, help="原始图像目录的路径 (例如 'A/images')。")
    parser.add_argument('--annotations', type=str, required=True, help="XML标注目录的路径 (例如 'A/annotations')。")
    parser.add_argument('--output', type=str, required=True, help="存放筛选出的异常文件的目录。")
    parser.add_argument('--conf', type=float, default=0.25, help="模型检测的置信度阈值。默认为 0.25。")

    args = parser.parse_args()

    filter_inconsistent_annotations(
        model_path=args.model,
        image_dir=args.images,
        annotation_dir=args.annotations,
        output_dir=args.output,
        confidence_threshold=args.conf
    )