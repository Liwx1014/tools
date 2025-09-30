

import os
import xml.etree.ElementTree as ET
import matplotlib.pyplot as plt
import matplotlib
# matplotlib.use('Agg') # Uncomment if running in an environment without a display

# 定义类别顺序
categories = ['tarpaulin', 'coated_steel_sheet', 'dustproof_net', 'film', 'jianzhufanghuwang', 'greenhouse']
category_to_index = {category: index for index, category in enumerate(categories)}

# 统计变量初始化
class_count = {cls: 0 for cls in categories}
box_size_count = {'small': 0, 'medium': 0, 'large': 0}
flag = 'train'
# 定义输入文件夹和输出文件夹
input_folder = '/mnt/18T/liwx/H800-Mount/DataSet/DataSet_YiWu/annotations/' + flag # 替换为实际的XML文件夹路径
output_folder = '/mnt/18T/liwx/H800-Mount/DataSet/DataSet_YiWu/labels/'  + flag    # 替换为实际的输出TXT文件夹路径

# 确保输出文件夹存在
os.makedirs(output_folder, exist_ok=True)

# --- Helper function for IoU calculation ---
def calculate_iou(box1, box2):
    """
    Calculate Intersection over Union (IoU) between two bounding boxes.
    Boxes are in [xmin, ymin, xmax, ymax] format.
    """
    # Determine the coordinates of the intersection rectangle
    x_left = max(box1[0], box2[0])
    y_top = max(box1[1], box2[1])
    x_right = min(box1[2], box2[2])
    y_bottom = min(box1[3], box2[3])

    if x_right < x_left or y_bottom < y_top:
        return 0.0  # No overlap

    intersection_area = (x_right - x_left) * (y_bottom - y_top)
    box1_area = (box1[2] - box1[0]) * (box1[3] - box1[1])
    box2_area = (box2[2] - box2[0]) * (box2[3] - box2[1])
    union_area = box1_area + box2_area - intersection_area

    if union_area == 0:
        return 0.0 # Avoid division by zero

    iou = intersection_area / union_area
    return iou

# --- Helper function for Non-Maximum Suppression (NMS-like) ---
def non_max_suppression_by_area(objects_data, iou_threshold=0.75):
    """
    Performs a simplified NMS based on area.
    If IoU > threshold, keeps the larger box.
    objects_data: list of dicts, each dict containing 'box', 'area', and other info.
    """
    if not objects_data:
        return []

    # Sort boxes by area in descending order (larger boxes first)
    objects_data.sort(key=lambda x: x['area'], reverse=True)

    kept_objects = []
    suppressed = [False] * len(objects_data)

    for i in range(len(objects_data)):
        if suppressed[i]:
            continue
        kept_objects.append(objects_data[i])
        for j in range(i + 1, len(objects_data)):
            if suppressed[j]:
                continue
            iou = calculate_iou(objects_data[i]['box'], objects_data[j]['box'])
            if iou > iou_threshold:
                # Since objects_data[i] is larger (or equal) due to sorting,
                # objects_data[j] is suppressed.
                suppressed[j] = True
    return kept_objects


# 遍历输入文件夹中的所有XML文件
for filename in os.listdir(input_folder):
    if filename.endswith('.xml'):
        xml_path = os.path.join(input_folder, filename)
        # 解析XML文件
        try:
            tree = ET.parse(xml_path)
            root = tree.getroot()
        except ET.ParseError as e:
            print(f"Error: Could not parse XML file {filename}. Error: {e}. Skipping this file.")
            continue

        # 提取图像的尺寸
        size_tag = root.find('size')
        if size_tag is None:
            print(f"Warning: 'size' tag not found in {filename}. Skipping this file.")
            continue
        width_tag = size_tag.find('width')
        height_tag = size_tag.find('height')
        if width_tag is None or height_tag is None or not width_tag.text or not height_tag.text:
            print(f"Warning: 'width' or 'height' not found or empty in 'size' tag for {filename}. Skipping this file.")
            continue
        
        try:
            width = int(float(width_tag.text))
            height = int(float(height_tag.text))
        except ValueError:
            print(f"Warning: Could not parse width/height in {filename}. Skipping this file.")
            continue

        if width == 0 or height == 0:
            print(f"Warning: Width or height is zero in {filename}. Skipping this file to avoid division by zero.")
            continue
            
        # 存储临时对象数据，用于NMS
        temp_objects_data_for_nms = []

        # 遍历XML中的object标签
        for obj in root.findall('object'):
            name_tag = obj.find('name')
            if name_tag is None or not name_tag.text:
                print(f"Warning: 'name' tag not found or empty in an object in {filename}. Skipping this object.")
                continue
            name = name_tag.text
            
            if name not in category_to_index:
                # print(f"Warning: Category '{name}' in {filename} not in defined categories. Skipping this object.")
                continue
            # No need to get category_index here yet, will get it from the kept object's 'name' later

            bndbox = obj.find('bndbox')
            if bndbox is None:
                print(f"Warning: 'bndbox' not found for object '{name}' in {filename}. Skipping this object.")
                continue

            try:
                xmin_text = bndbox.find('xmin').text
                ymin_text = bndbox.find('ymin').text
                xmax_text = bndbox.find('xmax').text
                ymax_text = bndbox.find('ymax').text

                if not all([xmin_text, ymin_text, xmax_text, ymax_text]):
                    print(f"Warning: One or more bounding box coordinate tags are missing or empty for object '{name}' in {filename}. Skipping this object.")
                    continue

                xmin = int(float(xmin_text))
                ymin = int(float(ymin_text))
                xmax = int(float(xmax_text))
                ymax = int(float(ymax_text))
            except (AttributeError, ValueError) as e:
                print(f"Warning: Could not parse bounding box coordinates for object '{name}' in {filename}. Error: {e}. Skipping this object.")
                continue

            w_abs = xmax - xmin
            h_abs = ymax - ymin

            if w_abs <= 0 or h_abs <= 0:
                print(f"Warning: Non-positive width ({w_abs}) or height ({h_abs}) for object '{name}' in {filename}. Skipping this object.")
                continue

            # FEATURE 1: Filter small objects
            if w_abs < 20 or h_abs < 20:
                # print(f"Info: Skipping small object '{name}' (w={w_abs}, h={h_abs}) in {filename}.") # Optional: uncomment for verbose logging
                continue
            
            temp_objects_data_for_nms.append({
                'name': name,
                'box': [xmin, ymin, xmax, ymax],
                'w_abs': w_abs,
                'h_abs': h_abs,
                'area': w_abs * h_abs
            })

        # FEATURE 2: Apply Non-Maximum Suppression
        final_kept_objects_data = non_max_suppression_by_area(temp_objects_data_for_nms, iou_threshold=0.75)

        # 存储最终要写入TXT的归一化坐标
        objects_to_write = []

        for obj_data in final_kept_objects_data:
            name = obj_data['name']
            category_index = category_to_index[name] # Get index now
            
            xmin, ymin, xmax, ymax = obj_data['box']
            w_abs = obj_data['w_abs']
            h_abs = obj_data['h_abs']

            # 转换为中心点坐标
            x_center = (xmin + xmax) / 2.0
            y_center = (ymin + ymax) / 2.0
            
            # 归一化
            x_norm = x_center / width
            y_norm = y_center / height
            w_norm = w_abs / width
            h_norm = h_abs / height

            # 分类统计 (NOW do it for the kept objects)
            class_count[name] += 1

            # 按照绝对像素大小分类统计 (NOW do it for the kept objects)
            if w_abs >= 64 and h_abs >= 64:
                box_size_count['large'] += 1
            elif w_abs >= 32 and h_abs >= 32:
                box_size_count['medium'] += 1
            else: # Objects with w_abs < 20 or h_abs < 20 are already filtered out
                  # So 'small' here means 20 <= w_abs < 32 or 20 <= h_abs < 32 (and not medium/large)
                box_size_count['small'] += 1
            
            objects_to_write.append(f"{category_index} {x_norm} {y_norm} {w_norm} {h_norm}")

        # 输出结果到对应的TXT文件
        if objects_to_write:
            txt_filename = os.path.splitext(filename)[0] + '.txt'
            txt_path = os.path.join(output_folder, txt_filename)
            with open(txt_path, 'w') as f:
                for obj_str in objects_to_write:
                    f.write(obj_str + '\n')

# --- Rest of the script (printing statistics and plotting - largely unchanged) ---

# 打印统计信息
print("✅ 各类别数量统计 (过滤后):")
for cls, count in class_count.items():
    print(f"{cls}: {count}")

print("\n📦 小框、中框、大框数量统计 (过滤后, 基于绝对像素大小):")
print("  - 大目标: 宽 >= 64px 且 高 >= 64px")
print("  - 中目标: 宽 >= 32px 且 高 >= 32px (且非大目标)")
print("  - 小目标: 其他 (通常意味着 20px <= 宽 < 32px 或 20px <= 高 < 32px, 且非中/大目标)")
for size_cat, count in box_size_count.items():
    print(f"{size_cat}: {count}")

# 可视化：类别分布直方图
plt.figure(figsize=(12, 7))
plt.bar(class_count.keys(), class_count.values())
title = "Class Distribution Histogram_" + flag
plt.title(title + " (Filtered)")
plt.xlabel("Class")
plt.ylabel("Count")
plt.xticks(rotation=45, ha="right")
plt.tight_layout()
save_png = title + '.png'
plt.savefig(save_png)
print(f"类别分布直方图已保存到: {save_png}")

# 可视化：框大小分布饼图
# Update labels slightly to reflect the new small object definition
labels = ['Small (20-31px dim)', 'Medium (>=32px dim)', 'Large (>=64px dim)']
sizes = [box_size_count['small'], box_size_count['medium'], box_size_count['large']]
colors = ['#ff9999','#66b3ff','#99ff99']
explode_original = (0.1, 0, 0)

valid_indices = [i for i, s in enumerate(sizes) if s > 0]
if valid_indices:
    filtered_labels = [labels[i] for i in valid_indices]
    filtered_sizes = [sizes[i] for i in valid_indices]
    filtered_colors = [colors[i] for i in valid_indices]
    
    filtered_explode = [0.0] * len(filtered_labels)
    try:
        # Find the original index of 'Small' category that was intended to be exploded
        small_original_label_part = 'Small' # Original label started with 'Small'
        original_small_idx = -1
        for idx, lab in enumerate(labels): # Find original index of 'Small'
            if lab.startswith(small_original_label_part):
                original_small_idx = idx
                break
        
        if original_small_idx != -1 and original_small_idx in valid_indices:
            # Find new index of 'Small' in filtered_labels
            filtered_small_idx = -1
            for idx, lab in enumerate(filtered_labels):
                if lab.startswith(small_original_label_part):
                    filtered_small_idx = idx
                    break
            if filtered_small_idx != -1 and explode_original[original_small_idx] > 0:
                 filtered_explode[filtered_small_idx] = explode_original[original_small_idx]

    except Exception as e: # Catch any potential errors during explode logic
        print(f"Warning: Could not perfectly map explode for pie chart: {e}")
        pass 

    plt.figure(figsize=(7, 7))
    plt.pie(filtered_sizes, labels=filtered_labels, colors=filtered_colors, autopct='%1.1f%%', startangle=140, explode=tuple(filtered_explode))
    plt.title("Box Size Distribution (Filtered)")
    plt.axis('equal')
    plt.tight_layout()
    save_png_1 = "box_size_distribution_" + flag + '.png'
    plt.savefig(save_png_1)
    print(f"框大小分布饼图已保存到: {save_png_1}")

else:
    print("\n⚠️ No box size data to plot for pie chart (all counts are zero after filtering).")

# plt.show() # Uncomment for interactive display if needed
print(f"\n处理完成。输出文件已保存到: {output_folder}")