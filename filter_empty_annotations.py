import os
import shutil
import argparse
import xml.etree.ElementTree as ET
from pathlib import Path

def check_xml_for_class(xml_path, class_to_find):
    """
    检查一个XML文件中是否包含指定的类别。

    :param xml_path: XML文件的路径。
    :param class_to_find: 要查找的类别名称 (str)。
    :return: 如果找到了该类别，返回 True；否则返回 False。
    """
    try:
        tree = ET.parse(xml_path)
        root = tree.getroot()
        
        # PASCAL VOC 格式中，类别名称通常在 object > name 标签下
        for obj in root.findall('object'):
            name_tag = obj.find('name')
            if name_tag is not None and name_tag.text == class_to_find:
                return True  # 找到了，立即返回 True
    except ET.ParseError:
        print(f"  [警告] XML文件解析失败，已跳过: {xml_path}")
        return True # 默认当成包含，避免误删
    except Exception as e:
        print(f"  [错误] 处理XML文件时发生未知错误 {xml_path}: {e}")
        return True

    return False # 遍历完所有 object 都没有找到

def find_corresponding_image(image_dir, base_name):
    """
    根据基本文件名在图像目录中查找对应的图像文件。
    支持多种常见的图像后缀。

    :param image_dir: 图像目录。
    :param base_name: 不带后缀的文件名。
    :return: 找到的图像文件的完整路径，否则返回 None。
    """
    supported_exts = ['.jpg', '.jpeg', '.png', '.bmp', '.gif']
    for ext in supported_exts:
        image_path = os.path.join(image_dir, f"{base_name}{ext}")
        if os.path.exists(image_path):
            return image_path
    return None


def process_files(xml_dir, image_dir, output_dir, target_class):
    """
    主处理函数。
    """
    # 1. 创建输出子目录
    output_annotation_dir = os.path.join(output_dir, 'annotation')
    output_image_dir = os.path.join(output_dir, 'image')
    
    os.makedirs(output_annotation_dir, exist_ok=True)
    os.makedirs(output_image_dir, exist_ok=True)
    
    print(f"输出目录已准备好:")
    print(f"  - 图像将存放在: {output_image_dir}")
    print(f"  - 标注将存放在: {output_annotation_dir}")
    
    # 2. 遍历所有XML文件
    xml_files = [f for f in os.listdir(xml_dir) if f.lower().endswith('.xml')]
    if not xml_files:
        print(f"警告: 在目录 '{xml_dir}' 中没有找到XML文件。")
        return

    print(f"\n开始扫描 {len(xml_files)} 个XML文件，寻找不含 '{target_class}' 类的标注...")

    copied_count = 0
    for xml_filename in xml_files:
        xml_path = os.path.join(xml_dir, xml_filename)
        
        # 检查XML是否包含目标类别
        contains_class = check_xml_for_class(xml_path, target_class)
        
        # 如果不包含该类别，则执行复制操作
        if not contains_class:
            base_name = Path(xml_filename).stem # 使用 pathlib 获取不带后缀的文件名
            
            # 查找对应的图像文件
            image_path = find_corresponding_image(image_dir, base_name)
            
            if image_path:
                # 找到了图像，执行复制
                print(f"  [找到目标] '{xml_filename}' 不含 '{target_class}' 类。")
                
                # 复制XML文件
                dest_xml_path = os.path.join(output_annotation_dir, xml_filename)
                shutil.copy2(xml_path, dest_xml_path)
                
                # 复制图像文件
                image_filename = os.path.basename(image_path)
                dest_image_path = os.path.join(output_image_dir, image_filename)
                shutil.copy2(image_path, dest_image_path)
                
                print(f"    -> 已复制 '{xml_filename}' 和 '{image_filename}'")
                copied_count += 1
            else:
                # XML满足条件，但找不到对应的图像
                print(f"  [警告] '{xml_filename}' 不含 '{target_class}' 类，但未在 '{image_dir}' 中找到对应图像。")

    print("\n--- 操作完成 ---")
    print(f"总共处理XML文件: {len(xml_files)}")
    print(f"成功复制的 (图像, 标注) 对数量: {copied_count}")
    print(f"文件已保存至: {os.path.abspath(output_dir)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="查找不包含特定类别的XML标注文件，并将其与对应的图像一起复制到新目录。"
    )
    
    parser.add_argument('--xml_dir', type=str, required=True, 
                        help='存放原始XML文件的目录路径。')
    parser.add_argument('--image_dir', type=str, required=True, 
                        help='存放图像文件的目录路径。')
    parser.add_argument('--output_dir', type=str, required=True, 
                        help='用于存放结果的根目录。脚本会在此目录下创建 "image" 和 "annotation" 子目录。')
    parser.add_argument('--class_name', type=str, default='smoke', 
                        help='要检查的类别名称。脚本会找出不包含此类别标注的XML文件。默认为 "fire"。')

    args = parser.parse_args()

    # 检查输入目录是否存在
    if not os.path.isdir(args.xml_dir):
        print(f"错误: XML目录不存在 -> {args.xml_dir}")
        exit(1)
    if not os.path.isdir(args.image_dir):
        print(f"错误: 图像目录不存在 -> {args.image_dir}")
        exit(1)

    process_files(args.xml_dir, args.image_dir, args.output_dir, args.class_name)