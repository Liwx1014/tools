import os
import re
from PIL import Image
import xml.etree.ElementTree as ET
from xml.dom import minidom

'''
这个脚本具有以下特点：
自动查找图片：脚本会自动根据.txt文件的名字，在指定的图片目录中查找对应的图片文件（支持.jpg, .jpeg, .png等常见格式）。
自动读取图片尺寸：为了生成完整的XML文件，脚本需要知道图片的宽度、高度和通道数。它会使用Pillow库自动打开图片并获取这些信息。
格式健壮：能够处理class_name x1,y1,x2,y2或class_name x1 y1 x2 y2等包含逗号或空格的坐标格式。
结构清晰：代码有详细的注释，方便您理解和修改。
输出美观：生成的XML文件会自动格式化，带有缩进，方便人工阅读。
'''
# --- 配置区 ---

# 1. TXT标注文件所在的目录
TXT_DIR = '/mnt/18T/liwx/H800-Mount/Code/Experiment/ultralytics-yolov11/test_label'

# 2. 对应的图片文件所在的目录
IMAGE_DIR = '/mnt/18T/liwx/H800-Mount/DataSet/ify_competition/offical_data/test'

# 3. 生成的XML文件要保存的目录
XML_DIR = '/mnt/18T/liwx/H800-Mount/DataSet/ify_competition/offical_data/test_annotations'

# 4. 图片文件的可能扩展名列表
IMAGE_EXTENSIONS = ['.jpg', '.jpeg', '.png', '.bmp']

# --- 配置区结束 ---


def prettify_xml(elem):
    """
    返回一个美化（带缩进）的XML字符串。
    """
    rough_string = ET.tostring(elem, 'utf-8')
    reparsed = minidom.parseString(rough_string)
    return reparsed.toprettyxml(indent="  ")

def find_image_file(base_filename, image_dir):
    """
    根据基础文件名在图片目录中查找对应的图片文件。
    """
    for ext in IMAGE_EXTENSIONS:
        image_path = os.path.join(image_dir, base_filename + ext)
        if os.path.exists(image_path):
            return image_path
    return None

def convert_txt_to_xml(txt_path, image_path, xml_path):
    """
    将单个TXT文件转换为XML文件。
    """
    # 1. 获取图片信息
    try:
        image = Image.open(image_path)
        img_width, img_height = image.size
        # 通常为3 (RGB) 或 1 (灰度)
        img_depth = len(image.getbands())
    except IOError:
        print(f"错误：无法打开图片文件 {image_path}")
        return

    # 2. 创建XML根节点和基本结构 (PASCAL VOC格式)
    annotation = ET.Element('annotation')
    
    ET.SubElement(annotation, 'folder').text = os.path.basename(os.path.dirname(image_path))
    ET.SubElement(annotation, 'filename').text = os.path.basename(image_path)
    ET.SubElement(annotation, 'path').text = os.path.abspath(image_path)

    source = ET.SubElement(annotation, 'source')
    ET.SubElement(source, 'database').text = 'Unknown'

    size = ET.SubElement(annotation, 'size')
    ET.SubElement(size, 'width').text = str(img_width)
    ET.SubElement(size, 'height').text = str(img_height)
    ET.SubElement(size, 'depth').text = str(img_depth)

    ET.SubElement(annotation, 'segmented').text = '0'

    # 3. 读取TXT文件并添加<object>节点
    with open(txt_path, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue

            # 使用正则表达式来灵活解析，可以处理多种分隔符
            # 匹配模式：(类名) (任意空白) (数字) (任意空白或逗号) (数字) ...
            parts = re.split(r'[,\s]+', line, maxsplit=5)
            if len(parts) < 5:
                print(f"警告：跳过格式不正确的行 -> {line} in {txt_path}")
                continue
            
            class_name = parts[0]
            try:
                x1, y1, x2, y2 = map(int, map(float, parts[1:5]))
            except ValueError:
                print(f"警告：跳过坐标格式不正确的行 -> {line} in {txt_path}")
                continue

            obj = ET.SubElement(annotation, 'object')
            ET.SubElement(obj, 'name').text = class_name
            ET.SubElement(obj, 'pose').text = 'Unspecified'
            ET.SubElement(obj, 'truncated').text = '0'
            ET.SubElement(obj, 'difficult').text = '0'
            
            bndbox = ET.SubElement(obj, 'bndbox')
            ET.SubElement(bndbox, 'xmin').text = str(x1)
            ET.SubElement(bndbox, 'ymin').text = str(y1)
            ET.SubElement(bndbox, 'xmax').text = str(x2)
            ET.SubElement(bndbox, 'ymax').text = str(y2)

    # 4. 生成美化后的XML并写入文件
    pretty_xml_string = prettify_xml(annotation)
    with open(xml_path, 'w', encoding='utf-8') as f:
        f.write(pretty_xml_string)


def main():
    """
    主函数，执行转换过程。
    """
    # 检查输入目录是否存在
    if not os.path.isdir(TXT_DIR):
        print(f"错误：TXT标注目录 '{TXT_DIR}' 不存在！")
        return
    if not os.path.isdir(IMAGE_DIR):
        print(f"错误：图片目录 '{IMAGE_DIR}' 不存在！")
        return

    # 创建输出目录
    os.makedirs(XML_DIR, exist_ok=True)
    print(f"XML输出目录已确认/创建：'{XML_DIR}'")

    # 获取所有txt文件
    txt_files = [f for f in os.listdir(TXT_DIR) if f.endswith('.txt')]
    if not txt_files:
        print(f"在 '{TXT_DIR}' 目录中没有找到 .txt 文件。")
        return

    print(f"\n开始转换... 共找到 {len(txt_files)} 个TXT文件。")

    converted_count = 0
    skipped_count = 0

    # 遍历所有txt文件进行转换
    for txt_filename in txt_files:
        base_filename = os.path.splitext(txt_filename)[0]
        txt_path = os.path.join(TXT_DIR, txt_filename)
        
        # 查找对应的图片
        image_path = find_image_file(base_filename, IMAGE_DIR)
        
        if image_path:
            xml_path = os.path.join(XML_DIR, base_filename + '.xml')
            print(f"  处理中: {txt_filename} -> {os.path.basename(xml_path)}")
            convert_txt_to_xml(txt_path, image_path, xml_path)
            converted_count += 1
        else:
            print(f"警告：未找到 '{txt_filename}' 对应的图片，已跳过。")
            skipped_count += 1
            
    print("\n转换完成！")
    print(f"成功转换: {converted_count} 个文件")
    print(f"跳过 (未找到图片): {skipped_count} 个文件")


if __name__ == '__main__':
    main()