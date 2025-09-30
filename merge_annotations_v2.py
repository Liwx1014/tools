#!/usr/bin/env python
# -*- coding: utf-8 -*-

import os
import argparse
import xml.etree.ElementTree as ET
from xml.dom import minidom

# --- Helper Functions ---

def prettify_xml(elem):
    """
    将 ElementTree 元素转换为带缩进的美化字符串，并移除多余的空行。
    """
    rough_string = ET.tostring(elem, 'utf-8')
    reparsed = minidom.parseString(rough_string)
    pretty_string_with_blanks = reparsed.toprettyxml(indent="  ", encoding='utf-8')
    decoded_string = pretty_string_with_blanks.decode('utf-8')
    non_blank_lines = [line for line in decoded_string.splitlines() if line.strip()]
    final_string = '\n'.join(non_blank_lines)
    return final_string.encode('utf-8')

def calculate_iou(box1, box2):
    """计算两个边界框的IoU (Intersection over Union)。"""
    x1_inter = max(box1[0], box2[0])
    y1_inter = max(box1[1], box2[1])
    x2_inter = min(box1[2], box2[2])
    y2_inter = min(box1[3], box2[3])
    inter_area = max(0, x2_inter - x1_inter) * max(0, y2_inter - y1_inter)
    if inter_area == 0:
        return 0.0
    box1_area = (box1[2] - box1[0]) * (box1[3] - box1[1])
    box2_area = (box2[2] - box2[0]) * (box2[3] - box2[1])
    union_area = box1_area + box2_area - inter_area
    return inter_area / union_area

def is_nested(box1, box2):
    """
    检查两个边界框是否完全互相嵌套（一个包含另一个）。
    box = [xmin, ymin, xmax, ymax]
    """
    is_1_in_2 = (box1[0] >= box2[0] and box1[1] >= box2[1] and
                 box1[2] <= box2[2] and box1[3] <= box2[3])
    is_2_in_1 = (box2[0] >= box1[0] and box2[1] >= box1[1] and
                 box2[2] <= box1[2] and box2[3] <= box1[3])
    return is_1_in_2 or is_2_in_1

def extract_objects(root):
    """从XML根节点提取所有object信息。"""
    objects = []
    for obj_elem in root.findall('object'):
        try:
            name = obj_elem.find('name').text
            bndbox_elem = obj_elem.find('bndbox')
            box = [
                int(float(bndbox_elem.find('xmin').text)),
                int(float(bndbox_elem.find('ymin').text)),
                int(float(bndbox_elem.find('xmax').text)),
                int(float(bndbox_elem.find('ymax').text))
            ]
            objects.append({'name': name, 'box': box, 'element': obj_elem})
        except (AttributeError, ValueError) as e:
            print(f"  [警告] 解析 object 时跳过一个格式错误的标签: {e}")
    return objects

# --- Core Logic ---

def merge_with_advanced_logic(xml_a_path, xml_b_path, output_path, config):
    """
    使用IoU和嵌套逻辑智能合并标注。
    """
    try:
        tree_a = ET.parse(xml_a_path)
        root_a = tree_a.getroot()
        objects_a = extract_objects(root_a)

        tree_b = ET.parse(xml_b_path)
        root_b = tree_b.getroot()
        objects_b = extract_objects(root_b)

        final_objects = []
        protected_objects_from_a = []
        for obj_a in objects_a:
            if obj_a['name'] in config['protected_classes'] or obj_a['name'] != config['target_class']:
                final_objects.append(obj_a['element'])
                if obj_a['name'] in config['protected_classes']:
                    protected_objects_from_a.append(obj_a)

        for obj_b in objects_b:
            if obj_b['name'] != config['target_class']:
                continue

            is_conflict_with_protected = False
            for protected_obj in protected_objects_from_a:
                # 同时进行嵌套和IoU检查
                nested = is_nested(obj_b['box'], protected_obj['box'])
                iou = calculate_iou(obj_b['box'], protected_obj['box'])
                
                if nested or iou > config['iou_threshold']:
                    reason = "完全嵌套" if nested else f"IoU过高 ({iou:.2f})"
                    print(f"  [忽略] B中的'{obj_b['name']}'与A中的受保护类别'{protected_obj['name']}'冲突 ({reason})。保留原始标注。")
                    is_conflict_with_protected = True
                    break
            
            if not is_conflict_with_protected:
                final_objects.append(obj_b['element'])

        for obj_elem in root_a.findall('object'):
            root_a.remove(obj_elem)
        for obj_elem in final_objects:
            root_a.append(obj_elem)

        with open(output_path, 'wb') as f:
            f.write(prettify_xml(root_a))
        
        return True, "智能合并成功"

    except Exception as e:
        import traceback
        traceback.print_exc()
        return False, f"发生错误: {e}"

def process_directories(dir_a, dir_b, output_dir, config):
    """处理整个目录。"""
    if not os.path.isdir(dir_a) or not os.path.isdir(dir_b):
        print("错误：一个或多个输入目录不存在。")
        return

    os.makedirs(output_dir, exist_ok=True)
    print(f"输出目录: {output_dir}")
    print(f"配置: 目标类别='{config['target_class']}', 受保护类别={config['protected_classes']}, IoU阈值={config['iou_threshold']}")

    files_a = {f for f in os.listdir(dir_a) if f.lower().endswith('.xml')}
    files_b = {f for f in os.listdir(dir_b) if f.lower().endswith('.xml')}
    common_files = sorted(list(files_a.intersection(files_b)))

    if not common_files:
        print("\n未找到同名文件。")
        return

    print(f"\n找到 {len(common_files)} 个同名文件，开始合并...")
    success_count, fail_count = 0, 0

    for filename in common_files:
        path_a = os.path.join(dir_a, filename)
        path_b = os.path.join(dir_b, filename)
        path_out = os.path.join(output_dir, filename)

        print(f"处理文件: {filename}")
        success, message = merge_with_advanced_logic(path_a, path_b, path_out, config)
        if success:
            success_count += 1
        else:
            print(f"  [失败] {message}")
            fail_count += 1
    
    print("\n处理完成！")
    print(f"成功: {success_count}, 失败: {fail_count}")

def main():
    parser = argparse.ArgumentParser(
        description="【V3.1-高级逻辑】使用IoU和嵌套逻辑，智能合并标注。会完全替换目标类别，同时保护指定类别不被修改或覆盖。",
        formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument('dir_a', help="【原始目录】(from_A)")
    parser.add_argument('dir_b', help="【更新目录】(from_B)")
    parser.add_argument('output_dir', help="【输出目录】")
    parser.add_argument('--target_class', default='smoke', help="要更新的目标类别，默认为 'smoke'。")
    parser.add_argument('--protected_classes', nargs='+', default=['chimney_smog'], 
                        help="受保护的类别列表。默认为 'chimney_smog'。")
    parser.add_argument('--iou_threshold', type=float, default=0.7, 
                        help="IoU阈值。如果IoU超过此值，则认为冲突。默认为 0.7。")

    args = parser.parse_args()
    
    config = {
        'target_class': args.target_class,
        'protected_classes': args.protected_classes,
        'iou_threshold': args.iou_threshold
    }

    process_directories(args.dir_a, args.dir_b, args.output_dir, config)

if __name__ == "__main__":
    main()