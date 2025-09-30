import os
import json
import shutil
import argparse
from pathlib import Path
from tqdm import tqdm

# --- VOC 格式模板 (无需修改) ---
VOC_HEAD = """\
<annotation>
    <folder>JPEGImages</folder>
    <filename>{filename}</filename>
    <path>{path}</path>
    <source>
        <database>Unknown</database>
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

def convert_coco_to_voc(json_file, image_dir, output_dir, classes_to_select=None, limit=0):
    """
    主转换函数：将COCO格式的JSON转换为PASCAL VOC格式。
    """
    # --- 1. 初始化路径 ---
    json_path = Path(json_file)
    image_root_path = Path(image_dir)
    output_path = Path(output_dir)
    
    voc_annotations_path = output_path / 'Annotations'
    voc_images_path = output_path / 'JPEGImages'

    voc_annotations_path.mkdir(parents=True, exist_ok=True)
    voc_images_path.mkdir(parents=True, exist_ok=True)
    
    print(f"输入JSON: {json_path}")
    print(f"输入图像根目录: {image_root_path}")
    print(f"输出XML目录: {voc_annotations_path}")
    print(f"输出图像目录: {voc_images_path}")

    # --- 2. 加载并解析JSON数据 ---
    print("正在加载和解析JSON文件...")
    with open(json_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    # 创建 category_id -> category_name 的映射
    id_to_name = {cat['id']: cat['name'] for cat in data.get('categories', [])}
    if not id_to_name:
        print("错误：JSON文件中没有找到 'categories' 信息。")
        return

    # --- 3. 筛选需要的类别 ---
    selected_class_ids = set()
    if classes_to_select:
        print(f"正在筛选类别: {classes_to_select}")
        # 创建 name -> id 的反向映射以便查找
        name_to_id = {v.lower(): k for k, v in id_to_name.items()}
        for name in classes_to_select:
            if name.lower() in name_to_id:
                selected_class_ids.add(name_to_id[name.lower()])
            else:
                print(f"警告: 类别 '{name}' 在JSON中未找到，将被忽略。")
        if not selected_class_ids:
            print("错误：没有找到任何有效类别进行转换。程序退出。")
            return
        print(f"已选择类别ID: {selected_class_ids}")
    else:
        print("未指定类别，将转换所有类别。")
        selected_class_ids = set(id_to_name.keys())

    # --- 4. 预处理数据 ---
    # 创建 image_id -> image_info 的映射
    image_id_to_info = {img['id']: img for img in data['images']}
    
    # 创建 image_id -> [annotations] 的映射，只包含我们感兴趣的类别
    image_id_to_annotations = {}
    print("正在筛选包含指定类别的标注...")
    for anno in tqdm(data['annotations'], desc="筛选标注"):
        if anno['category_id'] in selected_class_ids:
            image_id = anno['image_id']
            if image_id not in image_id_to_annotations:
                image_id_to_annotations[image_id] = []
            image_id_to_annotations[image_id].append(anno)
    
    print(f"找到 {len(image_id_to_annotations)} 张包含指定类别的图片。")

    # --- 5. 生成XML文件并复制图片 ---
    use_limit = limit > 0
    if use_limit:
        print(f"已启用数量限制：将生成最多 {limit} 个XML文件（图片）。")
        
    processed_count = 0
    for image_id, annotations in tqdm(image_id_to_annotations.items(), desc="生成XML和复制图片"):
        if use_limit and processed_count >= limit:
            print(f"\n已达到数量上限 {limit}，提前结束。")
            break
            
        if image_id not in image_id_to_info:
            tqdm.write(f"警告：找不到ID为 {image_id} 的图片信息，跳过此标注。")
            continue
            
        image_info = image_id_to_info[image_id]
        
        # 构建源图片路径
        source_image_path = image_root_path / image_info['file_name']
        if not source_image_path.exists():
            tqdm.write(f"警告：找不到图片文件 {source_image_path}, 跳过此图片。")
            continue
            
        # 准备输出文件名 (移除路径，只保留文件名)
        base_name = Path(image_info['file_name']).name
        xml_name = Path(base_name).with_suffix('.xml').name
        
        target_xml_path = voc_annotations_path / xml_name
        target_image_path = voc_images_path / base_name

        # --- 生成XML内容 ---
        xml_content = VOC_HEAD.format(
            filename=base_name,
            path=str(target_image_path.resolve()),
            width=image_info['width'],
            height=image_info['height'],
            depth=3
        )

        for anno in annotations:
            # 再次确认类别ID是我们需要的 (安全冗余)
            if anno['category_id'] in selected_class_ids:
                class_name = id_to_name[anno['category_id']]
                bbox = anno['bbox']
                
                # COCO bbox is [x, y, width, height]
                xmin = int(bbox[0])
                ymin = int(bbox[1])
                xmax = int(bbox[0] + bbox[2])
                ymax = int(bbox[1] + bbox[3])
                
                xml_content += VOC_OBJECT.format(
                    name=class_name,
                    xmin=xmin,
                    ymin=ymin,
                    xmax=xmax,
                    ymax=ymax
                )
        
        xml_content += VOC_TAIL
        
        # --- 写入XML并复制图片 ---
        with open(target_xml_path, 'w', encoding='utf-8') as f:
            f.write(xml_content)
        
        shutil.copy2(source_image_path, target_image_path)
        processed_count += 1
        
    print("\n--- 转换完成 ---")
    print(f"总共处理并保存了 {processed_count} 张图片及其XML标注。")
    print(f"文件保存在: {output_path.resolve()}")


def make_parser():
    parser = argparse.ArgumentParser(description="将COCO格式的JSON标注文件转换为PASCAL VOC格式。")
    parser.add_argument("-j", "--json", required=True, help="输入的COCO格式JSON标注文件路径。")
    parser.add_argument("-i", "--images", required=True, help="存放原始图片的目录路径。")
    parser.add_argument("-o", "--output", required=True, help="转换后VOC格式数据的输出目录。")
    parser.add_argument("-c", "--classes", nargs='*', help="要筛选的类别名称列表(用空格分隔)。如果留空，则转换所有类别。")
    parser.add_argument("-l", "--limit", type=int, default=0, help="要生成的图片(XML文件)的总数上限。默认: 0 (无限制)。")
    return parser


if __name__ == '__main__':
    parser = make_parser()
    args = parser.parse_args()
    
    convert_coco_to_voc(
        json_file=args.json,
        image_dir=args.images,
        output_dir=args.output,
        classes_to_select=args.classes,
        limit=args.limit
    )