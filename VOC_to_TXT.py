# voc_to_txt.py

import os
import xml.etree.ElementTree as ET
import argparse
from tqdm import tqdm
'''
该脚本实现将将VOC格式的XML文件转换为VOC格式的TXT文件。
VOC:绝对像素坐标 <xmin>, <ymin>, <xmax>, <ymax>
Usage:
    python voc_to_txt.py --xml_path /path/to/xml/file.xml --txt_path /path/to/txt/file.txt

Args:
    xml_path (str): 输入的XML文件路径。
    txt_path (str): 输出的TXT文件路径。

'''
def convert_voc_to_txt(xml_path, txt_path):
    """
    将单个VOC XML文件转换为指定格式的TXT文件。

    Args:
        xml_path (str): 输入的XML文件路径。
        txt_path (str): 输出的TXT文件路径。
    """
    # 固定的置信度
    CONFIDENCE = 0.8

    try:
        # 解析XML文件
        tree = ET.parse(xml_path)
        root = tree.getroot()

        # 打开（或创建）TXT文件用于写入
        with open(txt_path, 'w') as txt_file:
            # 遍历XML中的每个<object>标签
            for obj in root.findall('object'):
                # 获取类别名称并转换为小写
                class_name = obj.find('name').text.lower()
                
                # 获取边界框<bndbox>
                bndbox = obj.find('bndbox')
                x1 = int(float(bndbox.find('xmin').text))
                y1 = int(float(bndbox.find('ymin').text))
                x2 = int(float(bndbox.find('xmax').text))
                y2 = int(float(bndbox.find('ymax').text))

                # 按照指定格式写入TXT文件
                # 格式: class_name confidence x1 y1 x2 y2
                line = f"{class_name} {CONFIDENCE:.6f} {x1} {y1} {x2} {y2}\n"
                txt_file.write(line)

    except ET.ParseError as e:
        print(f"Error parsing {xml_path}: {e}")
    except Exception as e:
        print(f"An unexpected error occurred with {xml_path}: {e}")


def main():
    """
    主函数，处理命令行参数并遍历目录执行转换。
    """
    # 设置命令行参数解析
    parser = argparse.ArgumentParser(description="Convert VOC XML annotations to TXT format.")
    parser.add_argument('--xml_dir', type=str, required=True, help="Path to the directory containing VOC XML files.")
    parser.add_argument('--txt_dir', type=str, required=True, help="Path to the directory to save the output TXT files.")
    
    args = parser.parse_args()

    xml_dir = args.xml_dir
    txt_dir = args.txt_dir

    # 检查输入目录是否存在
    if not os.path.isdir(xml_dir):
        print(f"Error: XML directory not found at '{xml_dir}'")
        return

    # 如果输出目录不存在，则创建它
    os.makedirs(txt_dir, exist_ok=True)
    print(f"Output directory '{txt_dir}' is ready.")

    # 获取所有XML文件列表
    xml_files = [f for f in os.listdir(xml_dir) if f.endswith('.xml')]

    if not xml_files:
        print(f"Warning: No XML files found in '{xml_dir}'")
        return

    print(f"Found {len(xml_files)} XML files. Starting conversion...")

    # 使用tqdm创建进度条并遍历文件
    for xml_file in tqdm(xml_files, desc="Converting"):
        xml_path = os.path.join(xml_dir, xml_file)
        
        # 生成对应的TXT文件名
        txt_filename = os.path.splitext(xml_file)[0] + '.txt'
        txt_path = os.path.join(txt_dir, txt_filename)
        
        # 执行转换
        convert_voc_to_txt(xml_path, txt_path)

    print("Conversion completed successfully!")


if __name__ == '__main__':
    main()