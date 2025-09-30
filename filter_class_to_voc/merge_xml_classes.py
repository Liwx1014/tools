import os
import argparse
from pathlib import Path
import xml.etree.ElementTree as ET
from tqdm import tqdm

# --- 类别合并规则定义 ---
# 定义你想如何合并类别。
# 字典的键 (key) 是新的大类名称。
# 字典的值 (value) 是一个包含所有需要被合并到这个大类的原始类别名称的列表。
# 注意：这里的名称需要与你XML文件中的 <name> 标签内容完全一致（区分大小写）。
CATEGORY_MAPPING = {
    "Car": [
        "car",
       

    ],
    "Bike": [
        "bike",  # 注意：这里假设你的XML里是'Bicycle'
   

    ],
    "Truck": [
        "truck"
    ],
    "Human": [
        "human"
    ]
}

def get_new_class_name(original_name, reverse_mapping):
    """根据原始类别名称查找新的大类名称"""
    return reverse_mapping.get(original_name, original_name)

def process_single_xml(xml_path, output_path, reverse_mapping, stats_counter):
    """
    处理单个XML文件，合并类别并保存到新位置。
    """
    try:
        tree = ET.parse(xml_path)
        root = tree.getroot()
        
        class_changed = False
        
        # 遍历XML中所有的 <object> 标签
        for obj in root.findall('object'):
            name_tag = obj.find('name')
            if name_tag is None:
                continue
            
            original_name = name_tag.text
            stats_counter['original_classes'][original_name] += 1

            # 查找这个原始类别是否需要被合并
            new_name = get_new_class_name(original_name, reverse_mapping)
            
            # 如果类别名称发生了改变
            if new_name != original_name:
                name_tag.text = new_name
                class_changed = True
                stats_counter['merged_events'] += 1
                stats_counter['merged_details'][(original_name, new_name)] += 1
            
            stats_counter['final_classes'][new_name] += 1
        
        # 只有在类别发生改变时才打印提示，避免刷屏
        if class_changed:
            tqdm.write(f"合并: {xml_path.name} -> {', '.join(f'{orig}->{new}' for (orig, new), _ in stats_counter['merged_details'].items() if xml_path.name in str(_))}")

        # 创建输出文件的父目录（如果不存在）
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        # 将修改后的XML树写入新文件
        tree.write(output_path, encoding='utf-8')
        stats_counter['processed_files'] += 1
        
    except ET.ParseError:
        tqdm.write(f"错误: 无法解析XML文件 {xml_path}, 已跳过。")
        stats_counter['skipped_files'] += 1
    except Exception as e:
        tqdm.write(f"处理文件 {xml_path} 时发生未知错误: {e}, 已跳过。")
        stats_counter['skipped_files'] += 1


def main(input_dirs, output_dir):
    """
    主函数，遍历输入目录并处理所有XML文件。
    """
    input_paths = [Path(d) for d in input_dirs]
    output_path = Path(output_dir)

    print("--- 类别合并规则 ---")
    # 创建一个反向映射，用于快速查找：原始类别 -> 新的大类
    # 例如：{'Car': 'Car', 'Van': 'Car', 'Bicycle': 'Bike', ...}
    reverse_mapping = {}
    for new_class, original_classes in CATEGORY_MAPPING.items():
        print(f"大类 '{new_class}' 将包含: {', '.join(original_classes)}")
        for original_class in original_classes:
            if original_class in reverse_mapping:
                print(f"警告: 原始类别 '{original_class}' 在多个大类中定义，将使用最后一个定义 '{new_class}'。")
            reverse_mapping[original_class] = new_class
    print("-" * 22)
    
    # 初始化统计计数器
    from collections import Counter
    stats_counter = {
        'processed_files': 0,
        'skipped_files': 0,
        'merged_events': 0,
        'original_classes': Counter(),
        'final_classes': Counter(),
        'merged_details': Counter()
    }
    
    # 收集所有输入目录中的XML文件
    xml_files = []
    for path in input_paths:
        if not path.is_dir():
            print(f"错误: 输入路径 '{path}' 不是一个有效的目录，已忽略。")
            continue
        # 使用 rglob 递归查找所有 .xml 文件
        xml_files.extend(list(path.rglob("*.xml")))

    if not xml_files:
        print("错误: 在指定的输入目录中没有找到任何 .xml 文件。")
        return

    print(f"找到 {len(xml_files)} 个XML文件待处理。")
    
    # 使用tqdm创建进度条
    for xml_path in tqdm(xml_files, desc="处理XML文件"):
        # 计算输出路径，保持相对目录结构
        relative_path = xml_path.relative_to(xml_path.parents[len(xml_path.parts) - len(next(p for p in input_paths if xml_path.is_relative_to(p)).parts)])
        output_xml_path = output_path / relative_path
        
        process_single_xml(xml_path, output_xml_path, reverse_mapping, stats_counter)

    # 打印最终的统计报告
    print("\n--- 处理完成 ---")
    print(f"成功处理文件数: {stats_counter['processed_files']}")
    print(f"跳过（错误）文件数: {stats_counter['skipped_files']}")
    print(f"总共发生类别合并事件数: {stats_counter['merged_events']}")
    
    print("\n--- 原始类别统计 ---")
    for name, count in sorted(stats_counter['original_classes'].items()):
        print(f"{name:<20}: {count}")
        
    print("\n--- 合并后类别统计 ---")
    for name, count in sorted(stats_counter['final_classes'].items()):
        print(f"{name:<20}: {count}")

    print(f"\n修改后的XML文件已保存到: {output_path.resolve()}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="合并XML标注文件中的类别。")
    parser.add_argument(
        "-i", "--input",
        dest="input_dirs",
        required=True,
        nargs='+',  # 允许接收一个或多个输入目录
        help="一个或多个包含原始XML文件的输入目录。可以递归查找。"
    )
    parser.add_argument(
        "-o", "--output",
        dest="output_dir",
        required=True,
        help="用于保存修改后XML文件的输出目录。原始目录结构将被保留。"
    )
    
    args = parser.parse_args()
    main(args.input_dirs, args.output_dir)