
# 版本：定制优化版 V4
# 描述：此脚本专门针对您提供的XML结构进行了优化，确保高效、稳定地完成转换。
# 功能：
# 1. 精准解析指定XML格式。
# 2. 自动处理嵌套边界框，只保留最大框。
# 3. 为没有目标的图像生成对应的空 .txt 文件。
# 4. 对数据异常（如空标签、无效坐标）提供清晰的警告。
# 5. 生成类别和框尺寸的统计报告与可视化图表。

import os
import xml.etree.ElementTree as ET
import matplotlib.pyplot as plt
import matplotlib

# --- 1. 配置区域 ---
# 如果您在没有图形界面的服务器上运行，请取消下一行注释
# matplotlib.use('Agg')

# 定义您要转换的类别。程序会自动为它们分配从0开始的索引。
# 例如：['smoke', 'fire'] 将使 smoke=0, fire=1
#CATEGORIES = ['Car',"Bike","Truck","Human"]
CATEGORIES = ['smoke']
#CATEGORIES = ["DiaoChe", "ShuiNiBengChe", "FanDouChe", "TuiTuJi", "WaJueJi", "TaDiao", "FengYeYunShuChe", "DaZhuangJi", "ShanHuo", "YanWu", "XianShangYiWu", "XianXiaYiWu"]
# 设置数据集的模式 ('train', 'val', 'test' 等)
# 这会影响输入/输出文件夹的路径和图表标题
DATA_FLAG = 'val'

# 定义输入和输出文件夹的根路径
INPUT_ROOT ='/data1/datasets/pp_smoke_train/annotations'
OUTPUT_ROOT = '/data1/datasets/pp_smoke_train/labels'  

# 根据FLAG自动构建完整路径
input_folder = os.path.join(INPUT_ROOT, DATA_FLAG)
output_folder = os.path.join(OUTPUT_ROOT, DATA_FLAG)

# --- 2. 初始化 ---
category_to_index = {category: index for index, category in enumerate(CATEGORIES)}
class_count = {cls: 0 for cls in CATEGORIES}
box_size_count = {'small': 0, 'medium': 0, 'large': 0}
nested_files_detected = set() # 使用集合以自动去重

# 确保输出文件夹存在
os.makedirs(output_folder, exist_ok=True)
print(f"🚀 开始处理 '{DATA_FLAG}' 数据集...")
print(f"源文件夹: {input_folder}")
print(f"目标文件夹: {output_folder}")
print(f"待处理类别: {CATEGORIES}")

# --- 3. 核心转换逻辑 ---
for filename in os.listdir(input_folder):
    if not filename.endswith('.xml'):
        continue

    xml_path = os.path.join(input_folder, filename)

    try:
        tree = ET.parse(xml_path)
        root = tree.getroot()
    except ET.ParseError as e:
        print(f"❌ 错误: 无法解析XML文件 {filename}。原因: {e}。已跳过。")
        continue

    # --- 解析图像尺寸 ---
    size_tag = root.find('size')
    if size_tag is None:
        print(f"⚠️ 警告: 在 {filename} 中未找到 '<size>' 标签。已跳过。")
        continue
    
    width_tag = size_tag.find('width')
    height_tag = size_tag.find('height')

    if width_tag is None or height_tag is None or not width_tag.text or not height_tag.text:
        print(f"⚠️ 警告: {filename} 中的 '<width>' 或 '<height>' 标签缺失或内容为空。已跳过。")
        continue

    try:
        # .strip() 用于去除数字前后的空格，增强鲁棒性
        width = int(float(width_tag.text.strip()))
        height = int(float(height_tag.text.strip()))
        if width <= 0 or height <= 0:
            print(f"⚠️ 警告: {filename} 的宽度或高度为零或负数。已跳过。")
            continue
    except (ValueError, TypeError):
        print(f"⚠️ 警告: 无法将 {filename} 中的宽度/高度 '{width_tag.text}', '{height_tag.text}' 转换为数字。已跳过。")
        continue

    # --- 解析所有对象并暂存 ---
    parsed_objects = []
    for i, obj in enumerate(root.findall('object')):
        obj_identifier = f"对象 #{i+1} in {filename}"

        name_tag = obj.find('name')
        if name_tag is None or not name_tag.text:
            print(f"⚠️ 警告: {obj_identifier} 缺少 '<name>' 标签。已跳过此对象。")
            continue
        
        name = name_tag.text.strip()
        if name not in category_to_index:
            # print(f"ℹ️ 信息: {obj_identifier} 的类别 '{name}' 不在指定类别列表中。已跳过此对象。")
            continue

        bndbox = obj.find('bndbox')
        if bndbox is None:
            print(f"⚠️ 警告: {obj_identifier} (类别: {name}) 缺少 '<bndbox>'。已跳过此对象。")
            continue

        try:
            # 兼容整数和浮点数形式的坐标
            xmin = float(bndbox.find('xmin').text.strip())
            ymin = float(bndbox.find('ymin').text.strip())
            xmax = float(bndbox.find('xmax').text.strip())
            ymax = float(bndbox.find('ymax').text.strip())
        except (AttributeError, ValueError, TypeError):
            print(f"⚠️ 警告: {obj_identifier} (类别: {name}) 的坐标不完整或无效。已跳过此对象。")
            continue

        if xmin >= xmax or ymin >= ymax:
            print(f"⚠️ 警告: {obj_identifier} (类别: {name}) 的坐标无效 (xmin>=xmax 或 ymin>=ymax)。已跳过此对象。")
            continue
        
        parsed_objects.append({
            'name': name,
            'xmin': xmin, 'ymin': ymin, 'xmax': xmax, 'ymax': ymax,
            'area': (xmax - xmin) * (ymax - ymin)
        })

    # --- 处理嵌套框 ---
    final_objects = []
    if len(parsed_objects) > 1:
        indices_to_remove = set()
        for i in range(len(parsed_objects)):
            for j in range(i + 1, len(parsed_objects)):
                box1, box2 = parsed_objects[i], parsed_objects[j]
                
                # 判断 box1 是否在 box2 内
                is_1_in_2 = (box1['xmin'] >= box2['xmin'] and box1['ymin'] >= box2['ymin'] and
                             box1['xmax'] <= box2['xmax'] and box1['ymax'] <= box2['ymax'])
                # 判断 box2 是否在 box1 内
                is_2_in_1 = (box2['xmin'] >= box1['xmin'] and box2['ymin'] >= box1['ymin'] and
                             box2['xmax'] <= box1['xmax'] and box2['ymax'] <= box1['ymax'])
                
                if is_1_in_2:
                    indices_to_remove.add(i)
                    nested_files_detected.add(filename)
                elif is_2_in_1:
                    indices_to_remove.add(j)
                    nested_files_detected.add(filename)
        
        final_objects = [obj for i, obj in enumerate(parsed_objects) if i not in indices_to_remove]
    else:
        final_objects = parsed_objects

    # --- 生成YOLO格式并写入文件 ---
    txt_filename = os.path.splitext(filename)[0] + '.txt'
    txt_path = os.path.join(output_folder, txt_filename)

    with open(txt_path, 'w') as f:
        for obj in final_objects:
            # 在这里进行最后的统计和计算
            name = obj['name']
            class_count[name] += 1
            
            w_abs = obj['xmax'] - obj['xmin']
            h_abs = obj['ymax'] - obj['ymin']
            if w_abs >= 64 and h_abs >= 64: box_size_count['large'] += 1
            elif w_abs >= 32 and h_abs >= 32: box_size_count['medium'] += 1
            else: box_size_count['small'] += 1

            # 归一化
            x_center = (obj['xmin'] + obj['xmax']) / 2.0
            y_center = (obj['ymin'] + obj['ymax']) / 2.0
            x_norm = x_center / width
            y_norm = y_center / height
            w_norm = w_abs / width
            h_norm = h_abs / height
            
            category_index = category_to_index[name]
            f.write(f"{category_index} {x_norm:.6f} {y_norm:.6f} {w_norm:.6f} {h_norm:.6f}\n")

print("\n✅ 转换完成！")

# --- 4. 统计与可视化 ---
print("\n" + "="*50)
print(f"📊 数据集 '{DATA_FLAG}' 统计报告")
print("="*50)

print("\n类别数量统计:")
if sum(class_count.values()) == 0:
    print("  未找到任何有效的目标。")
else:
    for cls, count in class_count.items():
        print(f"  - {cls}: {count}")

print("\n框尺寸分布统计:")
print(f"  - 小目标 (<32px): {box_size_count['small']}")
print(f"  - 中目标 (>=32px): {box_size_count['medium']}")
print(f"  - 大目标 (>=64px): {box_size_count['large']}")

if nested_files_detected:
    print("\n🔍 以下文件检测到并处理了嵌套框:")
    for file in sorted(list(nested_files_detected)):
        print(f"  - {file}")
else:
    print("\n👍 所有文件中均未检测到嵌套框。")

# --- 可视化：类别分布直方图 ---
if sum(class_count.values()) > 0:
    plt.figure(figsize=(10, 6))
    plt.bar(class_count.keys(), class_count.values(), color='skyblue')
    title = f"Class Distribution ({DATA_FLAG})"
    plt.title(title, fontsize=16)
    plt.xlabel("Class", fontsize=12)
    plt.ylabel("Count", fontsize=12)
    plt.xticks(rotation=45, ha="right")
    plt.tight_layout()
    plt.savefig(f"class_distribution_{DATA_FLAG}.png")
    print(f"\n📈 类别分布图已保存为: class_distribution_{DATA_FLAG}.png")

# --- 可视化：框大小分布饼图 ---
sizes = [box_size_count['small'], box_size_count['medium'], box_size_count['large']]
if sum(sizes) > 0:
    labels = [f'Small (<32px)\n{sizes[0]}', f'Medium (>=32px)\n{sizes[1]}', f'Large (>=64px)\n{sizes[2]}']
    colors = ['#ff9999','#66b3ff','#99ff99']
    explode = (0.05, 0, 0)
    
    plt.figure(figsize=(7, 7))
    plt.pie(sizes, labels=labels, colors=colors, autopct='%1.1f%%', startangle=140, explode=explode, textprops={'fontsize': 12})
    title = f"Box Size Distribution ({DATA_FLAG})"
    plt.title(title, fontsize=16)
    plt.axis('equal')
    plt.tight_layout()
    plt.savefig(f"box_size_distribution_{DATA_FLAG}.png")
    print(f"📈 框尺寸分布图已保存为: box_size_distribution_{DATA_FLAG}.png")

# plt.show() # 如果需要交互式显示，请取消此行注释