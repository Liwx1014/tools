import os
import json
import shutil
import argparse
from pathlib import Path
from tqdm import tqdm

# --- VOC 格式模板 (保持不变) ---
VOC_HEAD = """\
<annotation>
    <folder>JPEGImages</folder>
    <filename>{filename}</filename>
    <path>{path}</path>
    <source>
        <database>Object365</database>
    </source>
    <size>
        <width>{width}</width>
        <height>{height}</height>
        <depth>{depth}</depth>
    </size>
    <segmented>0</segmented>
"""
VOC_OBJECT = """\
    <object>
        <name>{name}</name>
        <pose>Unspecified</pose>
        <truncated>0</truncated>
        <difficult>0</difficult>
        <bndbox>
            <xmin>{xmin}</xmin>
            <ymin>{ymin}</ymin>
            <xmax>{xmax}</xmax>
            <ymax>{ymax}</ymax>
        </bndbox>
    </object>
"""
VOC_TAIL = """\
</annotation>
"""

def convert_object365_to_voc(input_dir, output_dir, classes_to_select, dict_file, dataset_split, limit):
    """
    主转换函数：从Object365数据集中挑选包含指定类别的图片，
    并将其标注和图片转换为PASCAL VOC格式，可设置生成的图片总数上限。
    """
    # --- 1. 初始化路径 (保持不变) ---
    input_path = Path(input_dir)
    output_path = Path(output_dir)
    json_path = input_path / 'annotations' / 'train'/ f'{dataset_split}.json'
    images_root_path = input_path / 'images'/ 'train' / 'extracted'
    voc_annotations_path = output_path / 'Annotations'
    voc_images_path = output_path / 'JPEGImages'
    voc_annotations_path.mkdir(parents=True, exist_ok=True)
    voc_images_path.mkdir(parents=True, exist_ok=True)
    
    print(f"输入JSON: {json_path}")
    print(f"输入图像根目录: {images_root_path}")
    print(f"输出XML目录: {voc_annotations_path}")
    print(f"输出图像目录: {voc_images_path}")

    # --- 2. 加载类别字典 (保持不变) ---
    all_class_info = {}
    with open(dict_file, 'r', encoding='utf-8') as f:
        for line in f:
            parts = line.strip().split(':')
            if len(parts) == 2:
                cat_id, name = parts
                if cat_id.isdigit(): all_class_info[int(cat_id)] = name
                elif name.isdigit(): all_class_info[int(name)] = cat_id

    selected_class_ids = {}
    if not classes_to_select:
        print("警告: 未指定 -c/--classes，将转换所有类别。")
        selected_class_ids = all_class_info
    else:
        print(f"正在筛选类别: {classes_to_select}")
        name_to_id_case_insensitive = {v.lower(): k for k, v in all_class_info.items()}
        for class_name_from_cmd in classes_to_select:
            class_name_lower = class_name_from_cmd.lower()
            if class_name_lower in name_to_id_case_insensitive:
                cat_id = name_to_id_case_insensitive[class_name_lower]
                correct_class_name = all_class_info[cat_id]
                selected_class_ids[cat_id] = correct_class_name
            else:
                print(f"警告: 类别 '{class_name_from_cmd}' 在字典文件中未找到，将被忽略。")
    
    if not selected_class_ids:
        print("错误：没有找到任何有效类别进行转换。程序退出。")
        return

    # --- [核心修改 1] 3. 初始化数量限制逻辑 ---
    use_limit = limit > 0
    if use_limit:
        print(f"已启用数量限制：将生成最多 {limit} 个XML文件（图片）。")
    # 移除了 class_counts 相关的所有代码

    # --- 4. 加载并预处理JSON数据 (保持不变) ---
    print("正在加载和解析JSON文件，这可能需要一些时间...")
    with open(json_path, 'r') as f:
        data = json.load(f)

    image_id_to_info = {img['id']: img for img in data['images']}
    
    image_id_to_annotations = {}
    print("正在筛选包含指定类别的标注...")
    # 注意：这里我们仍然需要预筛选，以确保我们只处理包含目标类别的图片
    for anno in tqdm(data['annotations'], desc="筛选标注"):
        if anno['category_id'] in selected_class_ids:
            image_id = anno['image_id']
            if image_id not in image_id_to_annotations:
                image_id_to_annotations[image_id] = []
            image_id_to_annotations[image_id].append(anno)
    
    print(f"找到 {len(image_id_to_annotations)} 张包含指定类别的图片。")

    # --- 5. 生成XML文件并复制图片 ---
    processed_image_count = 0
    
    # [核心修改 2] 改变循环和终止条件
    for image_id, annotations in tqdm(image_id_to_annotations.items(), desc="处理图片和生成XML"):
        # 终止条件：当处理并保存的图片数量达到上限时，就跳出循环
        if use_limit and processed_image_count >= limit:
            break

        # 路径查找部分保持不变
        image_info = image_id_to_info[image_id]
        file_name_from_json = image_info['file_name']
        path_parts = Path(file_name_from_json).parts
        try:
            patch_index = next(i for i, part in enumerate(path_parts) if part.startswith('patch'))
            actual_rel_path = Path(*path_parts[patch_index:])
        except StopIteration:
            actual_rel_path = Path(file_name_from_json)
        source_image_path = images_root_path / actual_rel_path
        if not source_image_path.exists():
            continue
        
        # [核心修改 3] 移除 worth_processing 判断，因为我们不再关心每个类别的数量
        # 现在，只要这张图片在我们的筛选列表里，我们就处理它，直到达到总数上限。
        
        new_base_name = '_'.join(actual_rel_path.with_suffix('').parts)
        new_image_name = f"{new_base_name}.jpg"
        new_xml_name = f"{new_base_name}.xml"

        target_image_path = voc_images_path / new_image_name
        target_xml_path = voc_annotations_path / new_xml_name

        xml_content = VOC_HEAD.format(
            filename=new_image_name, path=str(target_image_path.resolve()),
            width=image_info['width'], height=image_info['height'], depth=3
        )

        for anno in annotations:
            # 只要是我们在命令行-c中指定的类别，就全部写入XML
            if anno['category_id'] in selected_class_ids:
                class_name = selected_class_ids[anno['category_id']]
                bbox = anno['bbox']
                xmin = max(int(bbox[0]), 0)
                ymin = max(int(bbox[1]), 0)
                xmax = min(int(bbox[0] + bbox[2]), image_info['width'])
                ymax = min(int(bbox[1] + bbox[3]), image_info['height'])
                
                xml_content += VOC_OBJECT.format(name=class_name, xmin=xmin, ymin=ymin, xmax=xmax, ymax=ymax)
        
        xml_content += VOC_TAIL

        # 写入文件和复制图片
        with open(target_xml_path, 'w', encoding='utf-8') as f:
            f.write(xml_content)
        shutil.copy2(source_image_path, target_image_path)
        
        # 增加已处理图片的计数器
        processed_image_count += 1

    # --- 6. 最终总结 ---
    print("\n转换完成！")
    if use_limit and processed_image_count >= limit:
        print(f"已生成 {processed_image_count} 张图片，达到数量上限 {limit}，转换提前结束。")
    
    print(f"总共处理并保存了 {processed_image_count} 张图片及其XML标注。")
    # [核心修改 4] 移除类别计数的总结
    
    print(f"文件保存在: {output_path}")

def make_parser():
    parser = argparse.ArgumentParser(description="将Object365数据集转换为PASCAL VOC格式")
    parser.add_argument("-i", "--input-dir", required=True, help="Object365数据集的根目录。")
    parser.add_argument("-o", "--output-dir", required=True, help="转换后VOC格式数据的输出目录。")
    parser.add_argument("-c", "--classes", nargs='*', default=[], help="要筛选的类别名称列表 (例如: person car dog)。留空则转换所有类别。")
    parser.add_argument("-d", "--dict-file", default="./object365_dict.txt", help="类别ID和名称的映射文件路径。")
    parser.add_argument("-s", "--split", default="train", choices=["train", "val"], help="要转换的数据集划分（train 或 val）。")
    # [核心修改 5] 修改 --limit 参数的帮助信息
    parser.add_argument("-l", "--limit", type=int, default=0, help="要生成的图片(XML文件)的总数上限。默认: 0 (无限制)。")
    return parser

if __name__ == '__main__':
    parser = make_parser()
    args = parser.parse_args()

    # (这部分保持不变)
    input_path = Path(args.input_dir)
    if not Path(args.dict_file).is_file():
        print(f"错误：找不到类别字典文件 '{args.dict_file}'。请使用 --dict-file 参数指定正确路径。")
    else:
        convert_object365_to_voc(
            input_dir=args.input_dir, output_dir=args.output_dir,
            classes_to_select=args.classes, dict_file=args.dict_file,
            dataset_split=args.split, limit=args.limit
        )