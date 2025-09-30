import os
import shutil
import random
import argparse
from pathlib import Path
from tqdm import tqdm # 引入tqdm来显示进度条，需要先 pip install tqdm

def split_dataset(source_dir, output_dir, ratio=0.8):
    """
    将包含 images 和 annotations 的数据集划分为训练集和验证集。

    Args:
        source_dir (str): 源数据目录路径，应包含 'images' 和 'annotations' 子目录。
        output_dir (str): 输出目录路径，将在此创建 'train' 和 'val' 子目录。
        ratio (float): 训练集所占的比例，默认为0.8 (即80%训练，20%验证)。
    """
    # ------------------- 1. 设置路径 -------------------
    source_path = Path(source_dir)
    output_path = Path(output_dir)
    
    source_images_dir = source_path / 'images' 
    source_annos_dir = source_path / 'labels' 

    # 检查源目录是否存在
    if not source_images_dir.exists() or not source_annos_dir.exists():
        print(f"错误: 源目录 '{source_dir}' 中未找到 'images' 和/或 'annotations' 子目录。")
        return

    # 定义并创建输出目录结构
    train_images_dir = output_path / 'images' / 'train'
    train_annos_dir = output_path / 'labels' / 'train'
    val_images_dir = output_path / 'images' / 'val'
    val_annos_dir = output_path / 'labels' / 'val'

    print("正在创建输出目录...")
    os.makedirs(train_images_dir, exist_ok=True)
    os.makedirs(train_annos_dir, exist_ok=True)
    os.makedirs(val_images_dir, exist_ok=True)
    os.makedirs(val_annos_dir, exist_ok=True)

    # ------------------- 2. 获取并打乱文件列表 -------------------
    print("正在查找所有图片文件...")
    # 支持多种常见图像格式
    image_extensions = ['.jpg', '.jpeg', '.png']
    all_image_paths = []
    for ext in image_extensions:
        all_image_paths.extend(source_images_dir.glob(f"*{ext}"))
    
    if not all_image_paths:
        print("错误: 在 'images' 目录中未找到任何图片文件。")
        return
        
    # 关键一步：随机打乱列表，确保划分是随机的
    random.shuffle(all_image_paths)
    
    total_files = len(all_image_paths)
    print(f"共找到 {total_files} 张图片。")

    # ------------------- 3. 计算划分点并划分文件 -------------------
    split_index = int(total_files * ratio)
    train_files = all_image_paths[:split_index]
    val_files = all_image_paths[split_index:]

    print(f"划分比例: {ratio*100:.0f}% 训练 / {(1-ratio)*100:.0f}% 验证")
    print(f"训练集数量: {len(train_files)}, 验证集数量: {len(val_files)}")

    # ------------------- 4. 定义文件复制函数 -------------------
    def copy_files(file_list, dest_image_dir, dest_anno_dir):
        """
        将文件列表中的图片及其对应的标注文件复制到目标目录。
        使用tqdm来显示一个漂亮的进度条。
        """
        for image_path in tqdm(file_list, desc=f"正在复制到 {dest_image_dir.parent.name}"):
            # 获取不带后缀的文件名 (例如 'image001')
            file_stem = image_path.stem
            
            # 对应的标注文件名，这里假设标注文件是.xml格式
            # 如果是其他格式（如.txt），请修改这里的后缀
            anno_filename = f"{file_stem}.txt"
            source_anno_path = source_annos_dir / anno_filename

            # 复制图片
            shutil.copy2(image_path, dest_image_dir)
            
            # 检查并复制标注文件
            if source_anno_path.exists():
                shutil.copy2(source_anno_path, dest_anno_dir)
            else:
                print(f"\n警告: 未找到图片 '{image_path.name}' 对应的标注文件 '{anno_filename}'")

    # ------------------- 5. 执行复制操作 -------------------
    # 复制训练集文件
    copy_files(train_files, train_images_dir, train_annos_dir)
    # 复制验证集文件
    copy_files(val_files, val_images_dir, val_annos_dir)

    print("\n数据集划分完成！")
 
# ------------------- 脚本入口 -------------------
if __name__ == "__main__":
    # 使用 argparse 创建命令行参数解析器
    parser = argparse.ArgumentParser(description="将图像和标注数据集划分为训练集和验证集。")
    
    # 定义脚本接受的命令行参数
    parser.add_argument('--source_dir', type=str, required=True, 
                        help='源数据目录路径，应包含 "images" 和 "annotations" 子目录。')
    parser.add_argument('--output_dir', type=str, required=True, 
                        help='输出目录路径，脚本将在此创建 "train" 和 "val" 目录。')
    parser.add_argument('--ratio', type=float, default=0.7, 
                        help='训练集所占的比例，例如 0.8 表示80%的训练数据。默认为0.8。')

    # 解析命令行传入的参数
    args = parser.parse_args()

    # 调用主函数
    split_dataset(args.source_dir, args.output_dir, args.ratio)