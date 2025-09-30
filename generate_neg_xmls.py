import os
import argparse
from PIL import Image
# --- 修改点 1: 更改导入方式 ---
import xml.etree.ElementTree as ET
from xml.dom import minidom

def create_xml_for_negative(image_path, output_xml_path, folder_name="train"):
    """
    为单个负样本图像生成一个不含 object 的 XML 文件。

    :param image_path: 图像文件的完整路径。
    :param output_xml_path: 要保存的XML文件的完整路径。
    :param folder_name: XML中 <folder> 标签的值。
    """
    try:
        # 1. 使用 Pillow 读取图像信息
        with Image.open(image_path) as img:
            width, height = img.size
            depth = 3 if img.mode == 'RGB' or img.mode == 'RGBA' else 1
            
    except IOError:
        print(f"  [错误] 无法读取图像文件，已跳过: {image_path}")
        return

    # --- 修改点 2: 在所有调用前加上 ET. 前缀 ---
    # 2. 构建 XML 树结构
    annotation = ET.Element('annotation')

    folder = ET.SubElement(annotation, 'folder')
    folder.text = folder_name

    filename_elem = ET.SubElement(annotation, 'filename')
    filename_elem.text = os.path.basename(image_path)

    path_elem = ET.SubElement(annotation, 'path')
    path_elem.text = os.path.abspath(image_path)

    source = ET.SubElement(annotation, 'source')
    database = ET.SubElement(source, 'database')
    database.text = 'Unknown'

    size = ET.SubElement(annotation, 'size')
    width_elem = ET.SubElement(size, 'width')
    width_elem.text = str(width)
    height_elem = ET.SubElement(size, 'height')
    height_elem.text = str(height)
    depth_elem = ET.SubElement(size, 'depth')
    depth_elem.text = str(depth)

    segmented = ET.SubElement(annotation, 'segmented')
    segmented.text = '0'
    
    # --- 修改点 3: 使用正确的函数调用 ---
    # 3. 将 XML 树转换为格式化的字符串
    # ElementTree.tostring(...) -> ET.tostring(...)
    rough_string = ET.tostring(annotation, 'utf-8')
    reparsed = minidom.parseString(rough_string)
    pretty_xml_as_string = reparsed.toprettyxml(indent="  ")

    # 4. 写入 XML 文件
    with open(output_xml_path, 'w', encoding='utf-8') as f:
        f.write(pretty_xml_as_string)


def process_directory(image_dir, output_dir, folder_tag):
    """
    遍历图像目录，为每张图片生成对应的XML文件。
    """
    os.makedirs(output_dir, exist_ok=True)
    print(f"XML 文件将保存在: {os.path.abspath(output_dir)}")
    
    supported_exts = {'.jpg', '.jpeg', '.png', '.bmp'}

    image_files = [f for f in os.listdir(image_dir) if os.path.splitext(f)[1].lower() in supported_exts]
    
    if not image_files:
        print(f"警告: 在目录 '{image_dir}' 中未找到支持的图像文件。")
        return

    print(f"找到 {len(image_files)} 个图像文件，开始生成XML...")
    
    generated_count = 0
    for filename in image_files:
        image_path = os.path.join(image_dir, filename)
        xml_basename = os.path.splitext(filename)[0] + '.xml'
        output_xml_path = os.path.join(output_dir, xml_basename)
        
        create_xml_for_negative(image_path, output_xml_path, folder_tag)
        print(f"  -> 已生成: {xml_basename}")
        generated_count += 1
        
    print("\n--- 操作完成 ---")
    print(f"成功生成 {generated_count} 个 XML 文件。")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="为目录中的所有图像（负样本）生成对应的XML标注文件。",
        formatter_class=argparse.RawTextHelpFormatter
    )
    
    parser.add_argument(
        '--image_dir', 
        type=str, 
        required=True, 
        help="包含负样本图像的源目录。"
    )
    parser.add_argument(
        '--output_dir', 
        type=str, 
        required=True, 
        help="用于存放生成的XML文件的目标目录。"
    )
    parser.add_argument(
        '--folder_tag', 
        type=str, 
        default='train', 
        help="XML文件中<folder>标签的值。\n(默认: 'train')"
    )

    args = parser.parse_args()

    if not os.path.isdir(args.image_dir):
        print(f"错误: 图像源目录不存在 -> '{args.image_dir}'")
    else:
        process_directory(args.image_dir, args.output_dir, args.folder_tag)