import os
import argparse

def rename_paired_files(image_dir, anno_dir, start_index=1, prefix="", padding=5, dry_run=True):
    """
    重命名图像和其对应的XML标注文件。

    :param image_dir: 图像文件所在的目录。
    :param anno_dir: XML标注文件所在的目录。
    :param start_index: 新文件名的起始编号。
    :param prefix: 新文件名的前缀 (可选)。
    :param padding: 新文件名中数字部分的位数（用0填充）。
    :param dry_run: 如果为True，则只打印将要进行的操作，而不实际执行。
    """

    # 1. 安全检查：确保目录存在
    if not os.path.isdir(image_dir):
        print(f"错误: 图像目录 '{image_dir}' 不存在。")
        return
    if not os.path.isdir(anno_dir):
        print(f"错误: 标注目录 '{anno_dir}' 不存在。")
        return

    if dry_run:
        print("--- 正在以 '试运行(Dry Run)' 模式执行 ---")
        print("--- 不会修改任何文件，只会显示计划的操作 ---")
    else:
        print("--- !!! 警告: 正在以 '真实' 模式执行 !!! ---")
        print("--- !!! 文件将被实际重命名 !!! ---")


    # 2. 获取并排序图像文件列表，确保重命名顺序一致
    image_files = sorted(os.listdir(image_dir))
    
    current_index = start_index
    renamed_count = 0
    skipped_count = 0

    # 3. 遍历所有图像文件
    for image_filename in image_files:
        # 分离文件名和扩展名
        base_name, image_ext = os.path.splitext(image_filename)
        
        # 构建对应的XML文件名
        xml_filename = base_name + ".xml"
        
        # 构建完整路径
        old_image_path = os.path.join(image_dir, image_filename)
        old_xml_path = os.path.join(anno_dir, xml_filename)

        # 4. 检查图像和XML文件是否都存在
        if os.path.isfile(old_image_path) and os.path.isfile(old_xml_path):
            # 构建新的文件名
            # 格式化数字，例如：1 -> "00001" (当 padding=5 时)
            new_base_name = f"{prefix}{current_index:0{padding}d}"
            new_image_filename = new_base_name + image_ext
            new_xml_filename = new_base_name + ".xml"

            # 构建新的完整路径
            new_image_path = os.path.join(image_dir, new_image_filename)
            new_xml_path = os.path.join(anno_dir, new_xml_filename)

            # 打印操作日志
            print(f"\n计划重命名配对 {current_index}:")
            print(f"  - 图片: '{image_filename}' -> '{new_image_filename}'")
            print(f"  - 标注: '{xml_filename}' -> '{new_xml_filename}'")

            # 5. 如果不是试运行，则执行重命名
            if not dry_run:
                try:
                    os.rename(old_image_path, new_image_path)
                    os.rename(old_xml_path, new_xml_path)
                    print("  -> 操作成功!")
                except OSError as e:
                    print(f"  -> 操作失败: {e}")
            
            renamed_count += 1
            current_index += 1
        else:
            # 如果XML文件不存在，则跳过并警告
            if not os.path.isfile(old_xml_path):
                print(f"\n[警告] 跳过 '{image_filename}', 因为找不到对应的标注文件 '{xml_filename}'")
                skipped_count += 1

    print("\n--- 任务完成 ---")
    print(f"总共处理配对文件: {renamed_count} 个")
    print(f"总共跳过文件: {skipped_count} 个")
    if dry_run:
        print("\n提示: 要真正重命名文件, 请在运行时添加 '--execute' 参数。")


if __name__ == "__main__":
    # --- 用户配置区域 ---
    # 假设你的目录结构是:
    # .
    # ├── A
    # │   ├── image
    # │   └── annotations
    # └── rename_files.py (本脚本)
    
    BASE_DIR = "/mnt/18T/liwx/H800-Mount/DataSet/ify_competition/offical_data/A"
    IMAGE_DIR = os.path.join(BASE_DIR, "images")
    ANNOTATIONS_DIR = os.path.join(BASE_DIR, "annotations")
    
    # 新文件命名规则
    START_NUMBER = 1      # 起始编号
    NAME_PREFIX = "test_"      # 文件名前缀, 例如 "drone_" 会生成 "drone_00001.jpg"
    ZERO_PADDING = 5      # 数字部分的位数, 5 -> 00001, 6 -> 000001
    
    # --- 命令行参数解析 ---
    parser = argparse.ArgumentParser(description="重命名配对的图像和XML文件。")
    parser.add_argument(
        '--execute',
        action='store_true',
        help="执行真正的重命名操作。如果不加此参数，脚本将只进行试运行(Dry Run)。"
    )
    args = parser.parse_args()

    # 根据命令行参数决定是否为 dry_run
    # 如果用户没有提供 --execute 参数，args.execute 会是 False, 那么 is_dry_run 就是 True
    is_dry_run = not args.execute
    
    rename_paired_files(
        image_dir=IMAGE_DIR,
        anno_dir=ANNOTATIONS_DIR,
        start_index=START_NUMBER,
        prefix=NAME_PREFIX,
        padding=ZERO_PADDING,
        dry_run=is_dry_run
    )