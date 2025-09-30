import os
import os
import json
import argparse
import xml.etree.ElementTree as ET
import logging
import glob

def rewrite_voc_xml_11(xml_path, fn_remove, fp_add, label, save_path=None):
    # 解析XML文件
    tree = ET.parse(xml_path)
    root = tree.getroot()
    all_objs = root.findall('object')
    for bbox in fn_remove:
        for obj in all_objs:
            bbox_obj = obj.find('bndbox')
            xmin = int(float(bbox_obj.find('xmin').text))
            ymin = int(float(bbox_obj.find('ymin').text))
            xmax = int(float(bbox_obj.find('xmax').text))
            ymax = int(float(bbox_obj.find('ymax').text))

            if [xmin, ymin, xmax, ymax] == bbox:
                root.remove(obj)
    

    for bbox in fp_add:
        obj = ET.SubElement(root, "object")
        name = ET.SubElement(obj, "name")
        name.text = label
        pose = ET.SubElement(obj, "pose")
        pose.text = "Unspecified"
        truncated = ET.SubElement(obj, "truncated")
        truncated.text = "0"
        difficult = ET.SubElement(obj, "difficult")
        difficult.text = "0"

        bndbox = ET.SubElement(obj, "bndbox")
        xmin = ET.SubElement(bndbox, "xmin")
        xmin.text = str(int(bbox[0]))
        ymin = ET.SubElement(bndbox, "ymin")
        ymin.text = str(int(bbox[1]))
        xmax = ET.SubElement(bndbox, "xmax")
        xmax.text = str(int(bbox[2]))
        ymax = ET.SubElement(bndbox, "ymax")
        ymax.text = str(int(bbox[3]))

    # 保存修改后的XML文件
    if save_path is None:
        save_path = xml_path
    tree.write(save_path)

# 你的 JSON 文件所在的目录
json_folder = '/mnt/18T/liwx/H800-Mount/Code/detection_metrics/datasets/12class/analysis/structured_data'

# 使用 glob.glob 来查找所有匹配 '*.json' 的文件
# 这会返回一个包含所有匹配文件完整路径的列表
json_files_list = glob.glob(os.path.join(json_folder, '*.json'))

print("找到的JSON文件列表:")
print(json_files_list)

# 你的保存目录
save_folder = 'test_tmp'
# 确保保存目录存在
os.makedirs(save_folder, exist_ok=True)

for json_file in json_files_list:
    #if json_file.split('/')[-1] != 'tarpaulin_error_analysis.json':
    #    continue
    with open(json_file, 'r') as f:
        data = json.load(f)
        for item in data:
            fp = item['fp']
            fn = item['fn']
            fp_add = []
            fn_remove = []
            xml_path = item['original_xml_path']
            class_name = item['class_name']
            for item_fp in fp:
                if not item_fp['save']:
                    continue
                fp_add.append(item_fp['bbox'])
            for item_fn in fn:
                if item_fn['save']:
                    continue
                fn_remove.append(item_fn['bbox'])
            #if len(fp_add) == 0 and len(fn_remove) == 0:
            #    continue
            rewrite_voc_xml_11(xml_path, fn_remove, fp_add, class_name, save_path=os.path.join(save_folder, os.path.basename(xml_path)))
