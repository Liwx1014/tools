import os
import xml.etree.ElementTree as ET
from xml.dom import minidom
from PIL import Image

'''
本脚本实现将VOC格式的txt文件转为xml文件
txt文件格式：
    <xmin> <ymin> <xmax> <ymax> <label>
'''

# --- 配置区域 START ---

# 1. 存放 TXT 文件的目录
TXT_DIR = "/mnt/18T/liwx/H800-Mount/DataSet/DataSet_Smoke_V2/14-forest_smoke/Annotations"

# 2. 存放图片的目录 (用于获取图片尺寸)
IMG_DIR = "/mnt/18T/liwx/H800-Mount/DataSet/DataSet_Smoke_V2/14-forest_smoke/images"

# 3. 输出 XML 文件的目录
XML_DIR = "/mnt/18T/liwx/H800-Mount/DataSet/DataSet_Smoke_V2/14-forest_smoke/annotations"

# 4. 统一的类别名称
# 脚本会将 txt 文件中所有的 class_id 都转换为这个指定的类别名称。
# 例如，无论原始 class_id 是 1, 2 还是 10，最终在 XML 中都将是 "target"。
UNIFIED_CLASS_NAME = "smoke"  # 你可以修改为任何你需要的名称，例如 "person", "car" 等

# --- 配置区域 END ---


def create_xml_annotation(filename, img_size, objects):
    """
    根据给定的信息创建 VOC 格式的 XML 文件结构。
    
    :param filename: 图片文件名 (例如 '0001.jpg')
    :param img_size: 一个包含 (width, height, depth) 的元组
    :param objects: 一个包含多个标注框信息的列表，每个元素是一个字典
                    例如: [{'name': 'target', 'xmin': 1, 'ymin': 2, 'xmax': 3, 'ymax': 4}]
    :return: 一个 ElementTree 对象
    """
    # 创建根节点
    root = ET.Element("annotation")

    # 文件信息
    ET.SubElement(root, "folder").text = os.path.basename(IMG_DIR)
    ET.SubElement(root, "filename").text = filename
    ET.SubElement(root, "path").text = os.path.join(IMG_DIR, filename)

    # 图片来源（可留空）
    source = ET.SubElement(root, "source")
    ET.SubElement(source, "database").text = "Unknown"

    # 图片尺寸
    size = ET.SubElement(root, "size")
    ET.SubElement(size, "width").text = str(img_size[0])
    ET.SubElement(size, "height").text = str(img_size[1])
    ET.SubElement(size, "depth").text = str(img_size[2])

    ET.SubElement(root, "segmented").text = "0"

    # 标注框对象
    for obj in objects:
        ob = ET.SubElement(root, "object")
        ET.SubElement(ob, "name").text = obj['name']
        ET.SubElement(ob, "pose").text = "Unspecified"
        ET.SubElement(ob, "truncated").text = "0"
        ET.SubElement(ob, "difficult").text = "0"
        
        bbox = ET.SubElement(ob, "bndbox")
        ET.SubElement(bbox, "xmin").text = str(obj['xmin'])
        ET.SubElement(bbox, "ymin").text = str(obj['ymin'])
        ET.SubElement(bbox, "xmax").text = str(obj['xmax'])
        ET.SubElement(bbox, "ymax").text = str(obj['ymax'])

    return ET.ElementTree(root)


def find_image_file(base_filename, img_dir):
    """
    在图片目录中查找与 TXT 文件同名的图片文件。
    
    :param base_filename: 不带扩展名的文件名 (例如 '0001')
    :param img_dir: 图片目录
    :return: 完整的图片文件名 (例如 '0001.jpg') 或 None
    """
    supported_formats = ['.jpg', '.jpeg', '.png', '.bmp']
    for fmt in supported_formats:
        img_path = os.path.join(img_dir, base_filename + fmt)
        if os.path.exists(img_path):
            return os.path.basename(img_path)
    return None

def main():
    """
    主执行函数
    """
    # 确保输出目录存在
    if not os.path.exists(XML_DIR):
        os.makedirs(XML_DIR)
        print(f"创建输出目录: {XML_DIR}")

    txt_files = [f for f in os.listdir(TXT_DIR) if f.endswith('.txt')]
    if not txt_files:
        print(f"错误: 在目录 '{TXT_DIR}' 中没有找到任何 .txt 文件。")
        return

    print(f"找到 {len(txt_files)} 个 TXT 文件，开始转换...")

    for txt_file in txt_files:
        base_filename = os.path.splitext(txt_file)[0]
        txt_path = os.path.join(TXT_DIR, txt_file)

        # 查找对应的图片文件
        image_filename = find_image_file(base_filename, IMG_DIR)
        if not image_filename:
            print(f"警告: 找不到 '{base_filename}' 对应的图片文件，跳过 {txt_file}")
            continue

        image_path = os.path.join(IMG_DIR, image_filename)

        # 获取图片尺寸
        try:
            with Image.open(image_path) as img:
                width, height = img.size
                # 通常深度为3（RGB），但有些可能是1（灰度图）
                depth = len(img.getbands())
                img_size = (width, height, depth)
        except IOError:
            print(f"错误: 无法打开或读取图片 '{image_path}'，跳过。")
            continue

        # 读取 TXT 文件并解析标注框
        objects = []
        with open(txt_path, 'r') as f:
            lines = f.readlines()

        if not lines:
            print(f"警告: TXT 文件 '{txt_path}' 为空，将生成一个没有 object 的 XML 文件。")
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
                
            try:
                # 假设格式为 x1 y1 x2 y2 class_id (以空格分隔)
                # 也可兼容逗号分隔
                parts = line.replace(',', ' ').split()
                if len(parts) != 5:
                    print(f"警告: 在文件 {txt_file} 中发现格式不正确的行: '{line}'，已跳过。")
                    continue
                
                x1, y1, x2, y2 = map(int, map(float, parts[:4]))
                
                # 按照要求，将所有类别统一处理
                # class_id = parts[4] # 原始ID被忽略
                
                objects.append({
                    'name': UNIFIED_CLASS_NAME, # 使用统一的类别名称
                    'xmin': x1,
                    'ymin': y1,
                    'xmax': x2,
                    'ymax': y2
                })
            except ValueError:
                print(f"警告: 在文件 {txt_file} 中发现无法解析的行: '{line}'，已跳过。")
                continue

        # 创建 XML 树
        xml_tree = create_xml_annotation(image_filename, img_size, objects)
        
        # 美化 XML 格式
        xml_string = ET.tostring(xml_tree.getroot(), 'utf-8')
        reparsed = minidom.parseString(xml_string)
        pretty_xml_string = reparsed.toprettyxml(indent="    ")

        # 写入 XML 文件
        xml_filename = base_filename + '.xml'
        xml_filepath = os.path.join(XML_DIR, xml_filename)
        with open(xml_filepath, 'w', encoding='utf-8') as f:
            f.write(pretty_xml_string)

    print("\n转换完成！")
    print(f"所有 XML 文件已保存在: {XML_DIR}")


if __name__ == "__main__":
    main()