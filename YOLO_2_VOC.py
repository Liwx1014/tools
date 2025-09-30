#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
一个将YOLO格式标注转换为Pascal VOC XML格式标注的工具脚本。

此版本经过改进，可以处理没有标注文件或标注文件为空的图像（负样本），
为所有在图像目录中找到的图像生成对应的XML文件。
它使用在代码中定义的字典进行类别映射。
"""

import os
import argparse
from pathlib import Path
from PIL import Image
from tqdm import tqdm
import xml.etree.ElementTree as ET
from xml.dom import minidom

# --- 配置区: 在这里定义你的类别映射 ---
# 请根据你的YOLO class_id修改这个字典
# 键(key)是YOLO的class_id (整数)，值(value)是对应的类别名称(字符串)
CLASS_MAPPING = {
    1: 'smoke',
    # ... 在这里添加你所有的类别
}
# --- 配置区结束 ---

def prettify_xml(elem: ET.Element) -> str:
    """
    将ElementTree元素格式化为易于阅读的、带缩进的字符串。
    """
    rough_string = ET.tostring(elem, 'utf-8')
    reparsed = minidom.parseString(rough_string)
    return reparsed.toprettyxml(indent="  ")

def convert_yolo_to_voc(
    yolo_labels_dir: Path,
    images_dir: Path,
    voc_xml_dir: Path,
    class_mapping: dict[int, str]
):
    """
    执行从YOLO到VOC的转换。

    此函数会遍历`images_dir`中的所有支持的图像文件，并为每个图像生成一个VOC XML文件。
    如果找到了对应的YOLO .txt标签文件，则会将其中的边界框信息添加到XML中。
    如果.txt文件不存在或为空，则会生成一个不含<object>元素的XML文件（代表背景图片）。

    Args:
        yolo_labels_dir (Path): 包含YOLO .txt标注文件的目录。
        images_dir (Path): 包含对应图像文件的目录。
        voc_xml_dir (Path): 用于保存生成的VOC .xml文件的目录。
        class_mapping (dict): 类别ID到类别名称的映射字典。
    """
    # 确保输出目录存在
    voc_xml_dir.mkdir(parents=True, exist_ok=True)
    
    # 支持的图像格式
    supported_formats = ['.jpg', '.jpeg', '.png', '.bmp', '.webp']
    image_files = [p for p in images_dir.glob("*") if p.suffix.lower() in supported_formats]

    if not image_files:
        print(f"警告: 在目录 '{images_dir}' 中没有找到任何支持的图像文件。")
        return

    print(f"在 '{images_dir}' 中找到了 {len(image_files)} 个图像文件。开始转换为VOC XML格式...")

    # 初始化统计计数器
    converted_with_objects_count = 0
    empty_or_no_label_count = 0
    skipped_count = 0

    for image_path in tqdm(image_files, desc="正在转换图像"):
        image_stem = image_path.stem
        
        try:
            with Image.open(image_path) as img:
                img_width, img_height = img.size
                # 确定图像深度，对于灰度图等情况进行兼容
                img_depth = len(img.getbands()) if img.getbands() else 1
        except Exception as e:
            tqdm.write(f"错误: 无法读取图像 '{image_path}' 的尺寸，已跳过。错误: {e}")
            skipped_count += 1
            continue

        # --- 创建XML基本结构 (无论有无标注都执行) ---
        annotation = ET.Element("annotation")
        ET.SubElement(annotation, "folder").text = images_dir.name
        ET.SubElement(annotation, "filename").text = image_path.name
        ET.SubElement(annotation, "path").text = str(image_path.resolve())
        source = ET.SubElement(annotation, "source")
        ET.SubElement(source, "database").text = "Unknown"
        size = ET.SubElement(annotation, "size")
        ET.SubElement(size, "width").text = str(img_width)
        ET.SubElement(size, "height").text = str(img_height)
        ET.SubElement(size, "depth").text = str(img_depth)
        ET.SubElement(annotation, "segmented").text = "0"
        
        # --- 检查并处理对应的YOLO标注文件 ---
        yolo_file = yolo_labels_dir / f"{image_stem}.txt"
        has_objects = False

        if yolo_file.is_file():
            try:
                with open(yolo_file, 'r') as f:
                    for line in f:
                        parts = line.strip().split()
                        if len(parts) != 5:
                            tqdm.write(f"警告: 在文件 '{yolo_file.name}' 中发现格式不正确的行，已跳过该行。")
                            continue
                        
                        has_objects = True # 只要有一行有效数据，就认为有物体
                        
                        class_id, x_center, y_center, width_norm, height_norm = map(float, parts)
                        class_id = int(class_id)
                        
                        box_width = width_norm * img_width
                        box_height = height_norm * img_height
                        x_min = int((x_center * img_width) - (box_width / 2))
                        y_min = int((y_center * img_height) - (box_height / 2))
                        x_max = int(x_min + box_width)
                        y_max = int(y_min + box_height)
                        
                        # 确保坐标在图像范围内
                        x_min = max(0, x_min)
                        y_min = max(0, y_min)
                        x_max = min(img_width - 1, x_max)
                        y_max = min(img_height - 1, y_max)

                        # 使用字典的 .get() 方法安全地获取类别名
                        class_name = class_mapping.get(class_id)
                        if class_name is None:
                            tqdm.write(f"警告: 在文件'{yolo_file.name}'中发现无效的 class_id '{class_id}' (未在CLASS_MAPPING中定义)，已跳过该对象。")
                            continue
                        
                        obj = ET.SubElement(annotation, "object")
                        ET.SubElement(obj, "name").text = class_name
                        ET.SubElement(obj, "pose").text = "Unspecified"
                        ET.SubElement(obj, "truncated").text = "0"
                        ET.SubElement(obj, "difficult").text = "0"
                        
                        bndbox = ET.SubElement(obj, "bndbox")
                        ET.SubElement(bndbox, "xmin").text = str(x_min)
                        ET.SubElement(bndbox, "ymin").text = str(y_min)
                        ET.SubElement(bndbox, "xmax").text = str(x_max)
                        ET.SubElement(bndbox, "ymax").text = str(y_max)
            except Exception as e:
                tqdm.write(f"错误: 处理标注文件 '{yolo_file.name}' 时出错: {e}")
                # 即使标注文件读取失败，我们依然可以生成一个无物体的XML
                has_objects = False

        # 更新统计数据
        if has_objects:
            converted_with_objects_count += 1
        else:
            empty_or_no_label_count += 1
        
        # --- 写入XML文件 ---
        xml_string = prettify_xml(annotation)
        xml_output_path = voc_xml_dir / f"{image_stem}.xml"
        with open(xml_output_path, 'w', encoding='utf-8') as f:
            f.write(xml_string)

    # --- 打印最终报告 ---
    print("\n--- 转换完成 ---")
    print("转换摘要:")
    print(f"  - 包含物体的文件: {converted_with_objects_count}")
    print(f"  - 无物体或无标签的文件: {empty_or_no_label_count}")
    print(f"  - 因图像读取错误而跳过的文件: {skipped_count}")
    print(f"  - 总共处理的图像: {len(image_files)}")
    print(f"\n已在目录 '{voc_xml_dir.resolve()}' 中生成 {converted_with_objects_count + empty_or_no_label_count} 个XML文件。")
    print("--------------------")

if __name__ == '__main__':
    parser = argparse.ArgumentParser(
        description="将YOLO格式的标注文件转换为Pascal VOC XML格式。此脚本会为图像目录中的所有图像生成XML文件，即使它们没有标注（作为负样本）。",
        formatter_class=argparse.RawTextHelpFormatter # 使用RawTextHelpFormatter以保留描述中的换行
    )

    parser.add_argument('--yolo-dir', type=Path, required=True,
                        help="包含YOLO .txt标注文件的目录。")
    
    parser.add_argument('--images-dir', type=Path, required=True,
                        help="包含对应图像文件的目录。脚本将遍历此目录下的所有图像。")

    parser.add_argument('--output-dir', type=Path, required=True,
                        help="用于保存生成的VOC .xml文件的目录。")

    args = parser.parse_args()
    
    # 检查类别映射是否已配置
    if not CLASS_MAPPING:
        print("\n错误: 请先在脚本顶部的 '配置区' 定义 CLASS_MAPPING 字典。")
        print("示例: CLASS_MAPPING = {0: 'cat', 1: 'dog'}")
        exit(1)

    convert_yolo_to_voc(
        yolo_labels_dir=args.yolo_dir,
        images_dir=args.images_dir,
        voc_xml_dir=args.output_dir,
        class_mapping=CLASS_MAPPING
    )