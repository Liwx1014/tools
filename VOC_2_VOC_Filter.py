# 作者：CSDN-笑脸惹桃花 https://blog.csdn.net/qq_67105081?type=blog
# github:peng-xiaobai https://github.com/peng-xiaobai/Dataset-Conversion

import os
import xml.etree.ElementTree as ET
import matplotlib.pyplot as plt
import matplotlib
# matplotlib.use('Agg') # Uncomment if running in an environment without a display

# 定义类别顺序
categories = ['tarpaulin', 'coated_steel_sheet', 'dustproof_net', 'film', 'jianzhufanghuwang', 'greenhouse']
category_to_index = {category: index for index, category in enumerate(categories)} # Still useful for stats

# 统计变量初始化
class_count = {cls: 0 for cls in categories}
box_size_count = {'small': 0, 'medium': 0, 'large': 0}
flag = 'test'
# 定义输入文件夹和输出文件夹
input_folder = '/data1/home/lwx/work/DataSet/DataSet_YiWu/annotations/' + flag # 替换为实际的XML文件夹路径
# MODIFIED: Output folder will now store modified XML files
output_folder = '/data1/home/lwx/work/DataSet/DataSet_YiWu/annotations_filtered/' + flag # 替换为输出过滤后XML的文件夹路径

# 确保输出文件夹存在
os.makedirs(output_folder, exist_ok=True)

# --- Helper function for IoU calculation ---
def calculate_iou(box1, box2):
    """
    Calculate Intersection over Union (IoU) between two bounding boxes.
    Boxes are in [xmin, ymin, xmax, ymax] format.
    """
    x_left = max(box1[0], box2[0])
    y_top = max(box1[1], box2[1])
    x_right = min(box1[2], box2[2])
    y_bottom = min(box1[3], box2[3])

    if x_right < x_left or y_bottom < y_top:
        return 0.0

    intersection_area = (x_right - x_left) * (y_bottom - y_top)
    box1_area = (box1[2] - box1[0]) * (box1[3] - box1[1])
    box2_area = (box2[2] - box2[0]) * (box2[3] - box2[1])
    union_area = box1_area + box2_area - intersection_area

    if union_area == 0:
        return 0.0

    iou = intersection_area / union_area
    return iou

# --- Helper function for Non-Maximum Suppression (NMS-like) ---
def non_max_suppression_by_area(objects_data_list, iou_threshold=0.75):
    """
    Performs a simplified NMS based on area.
    If IoU > threshold, keeps the larger box.
    objects_data_list: list of dicts, each dict containing 'element' (ET.Element), 'box', 'area'.
    Returns a list of the kept object dictionaries.
    """
    if not objects_data_list:
        return []

    objects_data_list.sort(key=lambda x: x['area'], reverse=True)

    kept_objects_indices = []
    suppressed = [False] * len(objects_data_list)

    for i in range(len(objects_data_list)):
        if suppressed[i]:
            continue
        kept_objects_indices.append(i)
        for j in range(i + 1, len(objects_data_list)):
            if suppressed[j]:
                continue
            iou = calculate_iou(objects_data_list[i]['box'], objects_data_list[j]['box'])
            if iou > iou_threshold:
                suppressed[j] = True
    
    return [objects_data_list[i] for i in kept_objects_indices]


# 遍历输入文件夹中的所有XML文件
xml_file_count = 0
processed_file_count = 0

for filename in os.listdir(input_folder):
    if filename.endswith('.xml'):
        xml_file_count += 1
        xml_path = os.path.join(input_folder, filename)
        
        try:
            tree = ET.parse(xml_path)
            root = tree.getroot()
        except ET.ParseError as e:
            print(f"Error: Could not parse XML file {filename}. Error: {e}. Skipping this file.")
            continue

        # 提取图像的尺寸 (Needed for context, though not for normalization in this version)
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
            img_width = int(float(width_tag.text))
            img_height = int(float(height_tag.text))
        except ValueError:
            print(f"Warning: Could not parse width/height in {filename}. Skipping this file.")
            continue

        if img_width == 0 or img_height == 0:
            print(f"Warning: Image width or height is zero in {filename}. Skipping this file.")
            continue
            
        # Store objects that pass the initial size filter, along with their original XML element
        objects_passing_size_filter = []

        original_object_elements = list(root.findall('object')) # Iterate over a copy

        for obj_element in original_object_elements:
            name_tag = obj_element.find('name')
            if name_tag is None or not name_tag.text:
                # print(f"Warning: 'name' tag not found or empty in an object in {filename}. Skipping this object element.")
                continue # This object won't be considered
            name = name_tag.text
            
            if name not in categories: # Use 'categories' (list) for quick check
                # print(f"Warning: Category '{name}' in {filename} not in defined categories. Skipping this object element.")
                continue

            bndbox = obj_element.find('bndbox')
            if bndbox is None:
                # print(f"Warning: 'bndbox' not found for object '{name}' in {filename}. Skipping this object element.")
                continue

            try:
                xmin_text = bndbox.find('xmin').text
                ymin_text = bndbox.find('ymin').text
                xmax_text = bndbox.find('xmax').text
                ymax_text = bndbox.find('ymax').text

                if not all([xmin_text, ymin_text, xmax_text, ymax_text]):
                    # print(f"Warning: One or more bounding box coordinate tags are missing or empty for object '{name}' in {filename}. Skipping this object element.")
                    continue

                xmin = int(float(xmin_text))
                ymin = int(float(ymin_text))
                xmax = int(float(xmax_text))
                ymax = int(float(ymax_text))
            except (AttributeError, ValueError) as e:
                # print(f"Warning: Could not parse bounding box coordinates for object '{name}' in {filename}. Error: {e}. Skipping this object element.")
                continue

            w_abs = xmax - xmin
            h_abs = ymax - ymin

            if w_abs <= 0 or h_abs <= 0:
                # print(f"Warning: Non-positive width ({w_abs}) or height ({h_abs}) for object '{name}' in {filename}. Skipping this object element.")
                continue

            # FEATURE 1: Filter small objects
            if w_abs < 20 or h_abs < 20:
                # print(f"Info: Filtering out small object '{name}' (w={w_abs}, h={h_abs}) in {filename}.")
                continue # Skip this object, it won't be added to objects_passing_size_filter
            
            objects_passing_size_filter.append({
                'element': obj_element, # Store the original ET.Element
                'name': name,
                'box': [xmin, ymin, xmax, ymax], # Absolute coordinates
                'w_abs': w_abs,
                'h_abs': h_abs,
                'area': w_abs * h_abs
            })

        # FEATURE 2: Apply Non-Maximum Suppression to the objects that passed the size filter
        final_kept_objects_data = non_max_suppression_by_area(objects_passing_size_filter, iou_threshold=0.75)

        # Rebuild XML:
        # 1. Remove all original <object> elements from the root
        for obj_node in root.findall('object'): # Find all current object tags
            root.remove(obj_node)
        
        # 2. Add back only the kept objects
        for obj_data in final_kept_objects_data:
            root.append(obj_data['element']) # Append the original ET.Element for kept objects

            # Update statistics based on the final kept objects
            name = obj_data['name']
            w_abs = obj_data['w_abs']
            h_abs = obj_data['h_abs']

            class_count[name] += 1
            if w_abs >= 64 and h_abs >= 64:
                box_size_count['large'] += 1
            elif w_abs >= 32 and h_abs >= 32:
                box_size_count['medium'] += 1
            else: # Objects with w_abs < 20 or h_abs < 20 are already filtered out
                box_size_count['small'] += 1
        
        # Save the modified XML tree
        output_xml_path = os.path.join(output_folder, filename)
        try:
            tree.write(output_xml_path, encoding='utf-8', xml_declaration=True)
            processed_file_count +=1
        except Exception as e:
            print(f"Error writing XML file {output_xml_path}: {e}")


print(f"\nProcessed {processed_file_count} out of {xml_file_count} XML files.")
# --- Rest of the script (printing statistics and plotting - largely unchanged) ---

# 打印统计信息
print("\n✅ 各类别数量统计 (基于最终输出的XML文件):")
for cls, count in class_count.items():
    print(f"{cls}: {count}")

print("\n📦 小框、中框、大框数量统计 (基于最终输出的XML文件, 绝对像素大小):")
print("  - 大目标: 宽 >= 64px 且 高 >= 64px")
print("  - 中目标: 宽 >= 32px 且 高 >= 32px (且非大目标)")
print("  - 小目标: 其他 (通常意味着 20px <= 宽 < 32px 或 20px <= 高 < 32px, 且非中/大目标)")
for size_cat, count in box_size_count.items():
    print(f"{size_cat}: {count}")

# 可视化：类别分布直方图
plt.figure(figsize=(12, 7))
plt.bar(class_count.keys(), class_count.values())
title = "Class_Distribution_Histogram_Filtered_XML_" + flag
plt.title(title)
plt.xlabel("Class")
plt.ylabel("Count")
plt.xticks(rotation=45, ha="right")
plt.tight_layout()
save_png = os.path.join(output_folder, title + '.png') # Save plot in output folder
plt.savefig(save_png)
print(f"类别分布直方图已保存到: {save_png}")

# 可视化：框大小分布饼图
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
        small_original_label_part = 'Small' 
        original_small_idx = -1
        for idx, lab in enumerate(labels):
            if lab.startswith(small_original_label_part):
                original_small_idx = idx
                break
        
        if original_small_idx != -1: # If 'Small' category definition exists
            # Check if the 'Small' category is still present after filtering counts
            filtered_small_idx = -1
            for idx, lab in enumerate(filtered_labels):
                if lab.startswith(small_original_label_part):
                    filtered_small_idx = idx
                    break
            
            if filtered_small_idx != -1 and original_small_idx < len(explode_original) and explode_original[original_small_idx] > 0 :
                 filtered_explode[filtered_small_idx] = explode_original[original_small_idx]

    except Exception as e: 
        print(f"Warning: Could not perfectly map explode for pie chart: {e}")
        pass 

    plt.figure(figsize=(7, 7))
    plt.pie(filtered_sizes, labels=filtered_labels, colors=filtered_colors, autopct='%1.1f%%', startangle=140, explode=tuple(filtered_explode))
    title_pie = "Box_Size_Distribution_Filtered_XML_" + flag
    plt.title(title_pie)
    plt.axis('equal')
    plt.tight_layout()
    save_png_1 = os.path.join(output_folder, title_pie + '.png') # Save plot in output folder
    plt.savefig(save_png_1)
    print(f"框大小分布饼图已保存到: {save_png_1}")

else:
    print("\n⚠️ No box size data to plot for pie chart (all counts are zero after filtering).")

# plt.show() # Uncomment for interactive display if needed
print(f"\n处理完成。过滤后的XML文件和统计图表已保存到: {output_folder}")