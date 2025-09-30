# check_mismatches_v2.py

import os
import shutil
import argparse
from collections import defaultdict

def find_and_isolate_mismatches(image_dir, annotation_dir, output_dir):
    """
    检查图像和标注目录中的文件名是否匹配，并将不匹配的文件移动到隔离区。
    同时处理与图像文件同名的 .npy 文件。

    Args:
        image_dir (str): 图像目录路径。
        annotation_dir (str): 标注目录路径。
        output_dir (str): 隔离区目录路径。
    """
    print("--- 开始检查文件名不匹配项 (包含 .npy 文件) ---")

    # 1. 创建隔离区目录
    quarantine_images_dir = os.path.join(output_dir, 'images')
    quarantine_annotations_dir = os.path.join(output_dir, 'annotations')
    os.makedirs(quarantine_images_dir, exist_ok=True)
    os.makedirs(quarantine_annotations_dir, exist_ok=True)
    print(f"隔离区已准备就绪: {output_dir}")

    # 2. 获取所有文件的原始名称和主干名
    try:
        # --- 修改 ---
        # 我们只关心非 .npy 文件作为匹配的“主文件”
        image_files_all = os.listdir(image_dir)
        image_files_main = [f for f in image_files_all if not f.lower().endswith('.npy')]
        annotation_files = os.listdir(annotation_dir)
    except FileNotFoundError as e:
        print(f"错误: 目录不存在 - {e}. 请检查您的路径。")
        return

    # 使用字典来存储主干名到完整文件名的映射
    image_map = defaultdict(list)
    for f in image_files_main:
        basename = os.path.splitext(f)[0]
        image_map[basename].append(f)

    annotation_map = defaultdict(list)
    for f in annotation_files:
        basename = os.path.splitext(f)[0]
        annotation_map[basename].append(f)

    image_basenames = set(image_map.keys())
    annotation_basenames = set(annotation_map.keys())

    # 3. 计算不匹配的主干名
    orphan_image_bases = image_basenames - annotation_basenames
    orphan_annotation_bases = annotation_basenames - image_basenames

    moved_count = 0

    # 4. 移动孤儿图像文件及其关联的 .npy 文件
    if orphan_image_bases:
        print("\n发现以下图像文件没有对应的标注文件，正在移动...")
        for basename in orphan_image_bases:
            # 移动主图像文件
            for filename in image_map[basename]:
                src_path = os.path.join(image_dir, filename)
                dst_path = os.path.join(quarantine_images_dir, filename)
                shutil.move(src_path, dst_path)
                print(f"  -> 已移动图像: {filename}")
                moved_count += 1
            
            # --- 新增 ---
            # 检查并移动同名的 .npy 文件
            npy_filename = f"{basename}.npy"
            npy_src_path = os.path.join(image_dir, npy_filename)
            if os.path.exists(npy_src_path):
                npy_dst_path = os.path.join(quarantine_images_dir, npy_filename)
                shutil.move(npy_src_path, npy_dst_path)
                print(f"  -> 已移动关联的 .npy 文件: {npy_filename}")
                moved_count += 1
    
    # 5. 移动孤儿标注文件
    if orphan_annotation_bases:
        print("\n发现以下标注文件没有对应的图像文件，正在移动...")
        for basename in orphan_annotation_bases:
            for filename in annotation_map[basename]:
                src_path = os.path.join(annotation_dir, filename)
                dst_path = os.path.join(quarantine_annotations_dir, filename)
                shutil.move(src_path, dst_path)
                print(f"  -> 已移动标注: {filename}")
                moved_count += 1
    
    # 6. 打印总结报告
    print("\n--- 检查完成 ---")
    if moved_count == 0:
        print("恭喜！所有文件名均一一对应，未发现不匹配项。")
    else:
        print(f"总共移动了 {moved_count} 个不匹配的文件到隔离区。")
        print(f"详情请查看目录: {os.path.abspath(output_dir)}")
    print("------------------")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description="检查并隔离文件名不匹配的图像（含.npy）和标注文件。")
    parser.add_argument('--images', type=str, required=True, help="图像目录的路径 (例如 'A/images')。")
    parser.add_argument('--annotations', type=str, required=True, help="标注目录的路径 (例如 'A/annotations')。")
    parser.add_argument('--output', type=str, required=True, help="用于存放不匹配文件的隔离区目录。")
    args = parser.parse_args()
    find_and_isolate_mismatches(
        image_dir=args.images,
        annotation_dir=args.annotations,
        output_dir=args.output
    )