import os

# --- 配置区域 ---

# 根目录、图像和标注文件所在的目录
# 脚本应放在根目录下 (例如 A 文件夹)
base_dir = '/mnt/18T/liwx/H800-Mount/DataSet/DataSet_Smoke_V2/smoke_0714' 
image_dir = os.path.join(base_dir, 'images',"train")
annotation_dir = os.path.join(base_dir, 'annotations',"train")

# 要查找和替换的文件名前缀
old_prefix = '微信图片'
new_prefix = 'NightCity'

# 脚本会自动检测标注文件的扩展名 (如 .xml, .txt, .json)
# 如果你的标注文件扩展名不在此列表中，请添加进去
possible_annotation_extensions = ['.xml', '.txt', '.json']

# --- 脚本主逻辑 ---

def rename_dataset_files():
    """
    重命名图像、对应的标注文件以及可选的 .npy 文件。
    """
    print("开始处理文件重命名任务 (包括 .npy 文件)...")

    # 确保目标目录存在
    if not os.path.isdir(image_dir):
        print(f"错误：找不到图像目录 '{image_dir}'")
        return
    if not os.path.isdir(annotation_dir):
        print(f"错误：找不到标注目录 '{annotation_dir}'")
        return

    # 获取所有以旧前缀开头的图像文件（排除 .npy 文件，以防万一）
    # 并排序以保证命名顺序一致
    image_files = sorted([
        f for f in os.listdir(image_dir) 
        if f.startswith(old_prefix) and not f.endswith('.npy')
    ])

    if not image_files:
        print(f"在 '{image_dir}' 目录中没有找到以 '{old_prefix}' 开头的图像文件。")
        return

    count = 1
    renamed_sets = 0
    for image_filename in image_files:
        # 分离文件名和扩展名
        base_name, img_ext = os.path.splitext(image_filename)
        
        # 1. 查找对应的标注文件
        annotation_filename = None
        annotation_ext = None
        for ext in possible_annotation_extensions:
            potential_anno_file = base_name + ext
            if os.path.exists(os.path.join(annotation_dir, potential_anno_file)):
                annotation_filename = potential_anno_file
                annotation_ext = ext
                break

        # 只要找到了标注文件，就继续处理
        if annotation_filename:
            # 构建新的文件名
            new_base_name = f"{new_prefix}_{count}"
            
            # --- 准备所有文件的旧路径和新路径 ---
            
            # 图像文件
            old_image_path = os.path.join(image_dir, image_filename)
            new_image_path = os.path.join(image_dir, new_base_name + img_ext)
            
            # 标注文件
            old_annotation_path = os.path.join(annotation_dir, annotation_filename)
            new_annotation_path = os.path.join(annotation_dir, new_base_name + annotation_ext)

            # .npy 文件 (可选)
            old_npy_path = os.path.join(image_dir, base_name + '.npy')
            new_npy_path = os.path.join(image_dir, new_base_name + '.npy')
            npy_exists = os.path.exists(old_npy_path)

            # --- 执行重命名 ---
            
            # 重命名图像
            os.rename(old_image_path, new_image_path)
            print(f"成功: {image_filename} -> {os.path.basename(new_image_path)}")
            
            # 重命名标注
            os.rename(old_annotation_path, new_annotation_path)
            print(f"      {annotation_filename} -> {os.path.basename(new_annotation_path)}")

            # 如果存在，重命名 .npy 文件
            if npy_exists:
                os.rename(old_npy_path, new_npy_path)
                print(f"      {os.path.basename(old_npy_path)} -> {os.path.basename(new_npy_path)}")
            
            count += 1
            renamed_sets += 1
            print("-" * 20) # 分隔符，让输出更清晰
        else:
            print(f"警告: 找到了图像 '{image_filename}'，但在 '{annotation_dir}' 中未找到对应的标注文件。已跳过。")

    print(f"\n任务完成！总共重命名了 {renamed_sets} 组文件。")

if __name__ == '__main__':
    # 在运行前，强烈建议备份您的数据！
    # input("请按 Enter 键开始执行重命名操作，或按 Ctrl+C 取消...")
    rename_dataset_files()