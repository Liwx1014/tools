import shutil
from pathlib import Path
from tqdm import tqdm

def copy_and_rename_images(source_dir, dest_dir, prefix="image_", padding=5):
    """
    递归地遍历源目录，将所有找到的图像文件复制并重命名到目标目录。
    新文件名为：[prefix][序号].[ext]

    :param source_dir: 源目录路径 (可以是字符串或Path对象)。
    :param dest_dir: 目标目录路径 (可以是字符串或Path对象)。
    :param prefix: 新文件名的前缀，默认为 "image_"。
    :param padding: 序号的位数（用0填充），默认为5 (例如 00001)。
    """
    # 1. 路径处理与检查
    source_path = Path(source_dir)
    dest_path = Path(dest_dir)

    if not source_path.is_dir():
        print(f"错误：源目录 '{source_path}' 不存在或不是一个目录。")
        return

    # 2. 创建目标目录
    dest_path.mkdir(parents=True, exist_ok=True)
    print(f"目标目录 '{dest_path}' 已准备好。")
    
    # 3. 定义图像扩展名
    image_extensions = {'.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tiff', '.webp'}

    # 4. 查找所有图像文件
    print("正在搜索图像文件...")
    image_files = [
        file for file in source_path.rglob('*') 
        if file.suffix.lower() in image_extensions and file.is_file()
    ]
    
    if not image_files:
        print("在源目录中没有找到任何图像文件。")
        return

    # 5. [重要] 对文件列表进行排序，确保命名顺序的可复现性
    image_files.sort()
    print(f"共找到 {len(image_files)} 张图像，将按字母顺序复制并重命名...")

    # 6. 复制并重命名文件
    copied_count = 0
    file_index = 1 # 从 1 开始编号
    for image_file in tqdm(image_files, desc="复制并重命名"):
        # 构造新的文件名，例如：'image_00001.jpg'
        new_filename = f"{prefix}{file_index:0{padding}d}{image_file.suffix}"
        target_file = dest_path / new_filename
        
        try:
            shutil.copy2(image_file, target_file)
            copied_count += 1
            file_index += 1 # 仅在成功复制后才增加序号
        except Exception as e:
            print(f"\n错误：复制文件 '{image_file}' 时发生错误: {e}")

    print("\n处理完成！")
    print(f"成功复制并重命名: {copied_count} 张图像。")
    print(f"文件被保存到了目录: '{dest_path}'")

# --- 使用示例 ---
if __name__ == "__main__":
    # --- 请在这里配置你的路径和参数 ---

    # 1. 源目录，包含所有需要处理的子目录和图像
    source_directory = '/mnt/18T/fz/workspace/Competition/smoke/'
    
    # 2. 目标目录，用于存放所有处理后的图像
    destination_directory = "unlabeled_images"
    
    # 3. 新文件名的前缀
    file_prefix = "shinei"

    # --- 运行主函数 ---
    copy_and_rename_images(
        source_dir=source_directory, 
        dest_dir=destination_directory, 
        prefix=file_prefix,
        padding=5  # 你可以修改序号的位数，5位可以支持到99999张图片
    )