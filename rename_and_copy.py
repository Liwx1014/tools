import os
import shutil

def process_and_copy_files(source_images_dir, source_annotations_dir, dest_dir, prefix="SX"):
    """
    从不同的源目录读取图像和标注文件，找到匹配对，
    按指定格式重命名并复制到目标目录。

    Args:
        source_images_dir (str): 包含原始图像文件的目录路径。
        source_annotations_dir (str): 包含原始XML标注文件的目录路径。
        dest_dir (str): 用于存放处理后文件的目录路径。
        prefix (str): 新文件名的前缀，默认为 "SX"。
    """
    # --- 1. 检查和创建目录 ---
    # 检查源目录是否存在
    if not os.path.isdir(source_images_dir):
        print(f"错误: 图像源目录 '{source_images_dir}' 不存在或不是一个目录。")
        return
    if not os.path.isdir(source_annotations_dir):
        print(f"错误: 标注源目录 '{source_annotations_dir}' 不存在或不是一个目录。")
        return

    # 创建目标目录，如果它不存在的话
    os.makedirs(dest_dir, exist_ok=True)
    print(f"图像源目录: {source_images_dir}")
    print(f"标注源目录: {source_annotations_dir}")
    print(f"目标目录: {dest_dir}\n")

    # --- 2. 发现文件并匹配 ---
    # 定义我们关心的文件扩展名
    image_extensions = {'.jpg', '.jpeg', '.png', '.bmp'}
    
    # 使用字典来存储 {基本文件名: 完整文件名} 的映射
    image_files_map = {
        os.path.splitext(f)[0]: f 
        for f in os.listdir(source_images_dir) 
        if os.path.splitext(f)[1].lower() in image_extensions
    }
    
    annotation_files_map = {
        os.path.splitext(f)[0]: f 
        for f in os.listdir(source_annotations_dir) 
        if os.path.splitext(f)[1].lower() == '.xml'
    }

    # 找出同时存在于两个目录中的文件的基本名称（交集）
    image_base_names = set(image_files_map.keys())
    annotation_base_names = set(annotation_files_map.keys())
    
    common_base_names = sorted(list(image_base_names.intersection(annotation_base_names)))

    if not common_base_names:
        print("错误: 在图像和标注目录中没有找到任何名称匹配的文件对。")
        return

    # --- (可选) 打印诊断信息，报告未匹配的文件 ---
    lonely_images = image_base_names - annotation_base_names
    if lonely_images:
        print(f"注意: 发现 {len(lonely_images)} 个有图像但无标注的文件。这些文件将被忽略。")
        # 如果需要，可以取消下面的注释来查看具体文件列表
        # for base in sorted(list(lonely_images))[:5]: print(f"  - {image_files_map[base]}")

    lonely_annotations = annotation_base_names - image_base_names
    if lonely_annotations:
        print(f"注意: 发现 {len(lonely_annotations)} 个有标注但无图像的文件。这些文件将被忽略。")
        # 如果需要，可以取消下面的注释来查看具体文件列表
        # for base in sorted(list(lonely_annotations))[:5]: print(f"  - {annotation_files_map[base]}")
    
    print("-" * 30)
    
    # --- 3. 重命名和复制 ---
    print(f"找到 {len(common_base_names)} 个匹配的文件对。开始处理...")
    
    total_files_copied = 0
    # 遍历所有匹配的文件对
    for i, base_name in enumerate(common_base_names, 1):
        # 生成新的5位数、前面补零的编号 (例如: 1 -> "00001")
        new_id = f"{i:05d}"
        new_base_name = f"{prefix}_{new_id}"

        # --- 处理图像文件 ---
        original_image_filename = image_files_map[base_name]
        _, image_extension = os.path.splitext(original_image_filename)
        new_image_filename = new_base_name + image_extension
        
        source_image_path = os.path.join(source_images_dir, original_image_filename)
        dest_image_path = os.path.join(dest_dir, new_image_filename)
        
        shutil.copy2(source_image_path, dest_image_path)
        
        # --- 处理标注文件 ---
        original_xml_filename = annotation_files_map[base_name]
        new_xml_filename = new_base_name + ".xml"

        source_xml_path = os.path.join(source_annotations_dir, original_xml_filename)
        dest_xml_path = os.path.join(dest_dir, new_xml_filename)

        shutil.copy2(source_xml_path, dest_xml_path)

        print(f"  处理 '{base_name}':")
        print(f"    - 复制: '{original_image_filename}' -> '{new_image_filename}'")
        print(f"    - 复制: '{original_xml_filename}' -> '{new_xml_filename}'")
        
        total_files_copied += 2

    print(f"\n处理完成！")
    print(f"总共处理了 {len(common_base_names)} 个文件对。")
    print(f"总共复制了 {total_files_copied} 个文件到 '{dest_dir}'。")


# --- 主程序入口 ---
if __name__ == "__main__":
    # --- 请在这里修改您的路径 ---
    
    # 源文件夹：分别指定图像和XML文件的存放位置
    # 示例:
    # SOURCE_IMAGES_DIR = r"D:\datasets\raw_data\images"
    # SOURCE_ANNOTATIONS_DIR = r"D:\datasets\raw_data\annotations"
    # sub_dir = "yanwu"
    # sub_dir_xml = sub_dir + "_xml"
    SOURCE_IMAGES_DIR = "/data1/datasets/山西省电科院样本/比赛标注/images" # <--- 修改为你的图像文件夹
    SOURCE_ANNOTATIONS_DIR = "/data1/datasets/山西省电科院样本/比赛标注/xmls" # <--- 修改为你的标注文件夹
    
    # 目标文件夹：处理后的文件将被保存在这里
    DESTINATION_DIRECTORY = "/data1/datasets/SXDKY2" # <--- 修改为你的目标文件夹

    # --- 执行主函数 ---
    process_and_copy_files(
        source_images_dir=SOURCE_IMAGES_DIR,
        source_annotations_dir=SOURCE_ANNOTATIONS_DIR,
        dest_dir=DESTINATION_DIRECTORY,
        prefix= "SX-Competition-" 
    )