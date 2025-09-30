import os
import argparse
from pathlib import Path

# --- 配置区 ---
# 定义允许的图像文件扩展名（请使用小写）
ALLOWED_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.bmp','.npy'}

def clean_dataset(base_dir: Path):
    """
    清理指定目录下的图像、标签和标注文件。

    Args:
        base_dir (Path): 包含 'images', 'labels', 'annotations' 的根目录。
    """
    # 检查必要的子目录是否存在
    image_dir = base_dir / 'images'  / 'train'
    label_dir = base_dir / 'labels' / 'train'
    annotation_dir = base_dir / 'annotations' / 'train'

    if not image_dir.is_dir():
        print(f"错误: 图像目录 '{image_dir}' 不存在。脚本已退出。")
        return

    print(f"开始扫描图像目录: {image_dir}")
    print(f"允许的图像格式: {ALLOWED_EXTENSIONS}")
    
    deleted_count = 0
    
    # 遍历图像目录下的所有文件
    for image_path in image_dir.glob('*'):
        # 只处理文件，跳过子目录
        if not image_path.is_file():
            continue

        # 获取文件扩展名并转为小写，以便不区分大小写地比较
        file_extension = image_path.suffix.lower()

        # 如果文件扩展名不在允许的列表中
        if file_extension not in ALLOWED_EXTENSIONS:
            # 1. 删除不合规的图像文件
            try:
                print(f"\n[删除图像] -> 格式不符: {image_path}")
                image_path.unlink() # 使用 unlink 删除文件
                deleted_count += 1
            except OSError as e:
                print(f"  错误: 删除图像失败: {e}")
                continue # 如果删除失败，则不继续删除关联文件

            # 2. 获取文件名（不含扩展名），用于查找关联文件
            file_stem = image_path.stem

            # 3. 尝试删除对应的标签文件 (在 labels 目录)
            if label_dir.is_dir():
                # 使用 glob 查找所有以 file_stem 开头的文件，以处理 .txt, .xml 等不同扩展名
                for label_file in label_dir.glob(f'{file_stem}.*'):
                    if label_file.is_file():
                        try:
                            print(f"[删除标签] -> 关联文件: {label_file}")
                            label_file.unlink()
                        except OSError as e:
                            print(f"  错误: 删除标签文件失败: {e}")

            # 4. 尝试删除对应的标注文件 (在 annotations 目录)
            if annotation_dir.is_dir():
                for annotation_file in annotation_dir.glob(f'{file_stem}.*'):
                     if annotation_file.is_file():
                        try:
                            print(f"[删除标注] -> 关联文件: {annotation_file}")
                            annotation_file.unlink()
                        except OSError as e:
                            print(f"  错误: 删除标注文件失败: {e}")
                            
    if deleted_count == 0:
        print("\n检查完成，没有发现需要清理的非标准格式图像文件。")
    else:
        print(f"\n清理完成！总共删除了 {deleted_count} 个非标准格式的图像及其关联文件。")


if __name__ == '__main__':
    # 使用 argparse 使脚本更灵活
    parser = argparse.ArgumentParser(
        description="清理数据集，删除非标准格式的图像及其对应的标签和标注文件。",
        formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument(
        '-target_dir', 
        type=str, 
        help="目标数据集的根目录 (例如: 'A')"
    )
    
    args = parser.parse_args()
    
    # 将字符串路径转换为 Path 对象，更健壮
    target_path = Path(args.target_dir)

    if not target_path.is_dir():
        print(f"错误: 提供的目录 '{target_path}' 不存在或不是一个目录。")
    else:
        # 添加一个确认步骤，防止误操作
        user_input = input(f"你确定要清理目录 '{target_path}' 吗？此操作不可撤销！[y/N]: ")
        if user_input.lower() == 'y':
            clean_dataset(target_path)
        else:
            print("操作已取消。")