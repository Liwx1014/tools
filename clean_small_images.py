#!/usr/bin/env python
# -*- coding: utf-8 -*-

import os
import argparse
from PIL import Image

def find_and_delete_small_images(
    image_dir, 
    min_size=100, 
    delete_labels=True, 
    label_dir=None, 
    label_ext='.txt', 
    dry_run=False
):
    """
    遍历目录，删除宽度或高度小于指定尺寸的图片及其关联的标注文件。

    :param image_dir: 要检查的图像目录。
    :param min_size: 最小尺寸阈值（像素）。
    :param delete_labels: 是否删除关联的标注文件。
    :param label_dir: 标注文件所在的目录（如果与图像目录不同）。
    :param label_ext: 标注文件的扩展名（例如 '.txt' 或 '.xml'）。
    :param dry_run: 如果为True，则只打印将要删除的文件，不实际执行删除。
    """
    if not os.path.isdir(image_dir):
        print(f"错误：图像目录不存在: {image_dir}")
        return

    # 如果需要删除标注但未指定目录，则假定与图像目录相同
    if delete_labels and label_dir is None:
        label_dir = image_dir
    
    if delete_labels and not os.path.isdir(label_dir):
        print(f"警告：指定的标注目录不存在: {label_dir}。将只处理图片。")
        delete_labels = False

    print("--- 开始检查小尺寸图片 ---")
    print(f"图像目录: {image_dir}")
    print(f"尺寸阈值: 宽或高 < {min_size} 像素")
    if delete_labels:
        print(f"关联标注目录: {label_dir} (扩展名: {label_ext})")
    if dry_run:
        print("\n*** 当前为试运行模式 (Dry Run)，不会删除任何文件。***\n")

    # 支持的图像格式
    image_extensions = ('.jpg', '.jpeg', '.png', '.bmp', '.gif', '.tiff')
    
    deleted_images_count = 0
    deleted_labels_count = 0

    image_filenames = sorted([f for f in os.listdir(image_dir) if f.lower().endswith(image_extensions)])

    for filename in image_filenames:
        image_path = os.path.join(image_dir, filename)
        
        try:
            with Image.open(image_path) as img:
                width, height = img.size
            
            if width < min_size or height < min_size:
                print(f"发现小尺寸图片: {filename} (尺寸: {width}x{height})")
                deleted_images_count += 1
                
                # 删除图片
                if not dry_run:
                    os.remove(image_path)
                    print(f"  - [已删除] 图片: {image_path}")
                else:
                    print(f"  - [将删除] 图片: {image_path}")

                # 如果需要，删除关联的标注文件
                if delete_labels:
                    basename, _ = os.path.splitext(filename)
                    label_filename = basename + label_ext
                    label_path = os.path.join(label_dir, label_filename)
                    
                    if os.path.exists(label_path):
                        deleted_labels_count += 1
                        if not dry_run:
                            os.remove(label_path)
                            print(f"  - [已删除] 标注: {label_path}")
                        else:
                            print(f"  - [将删除] 标注: {label_path}")
                    else:
                        print(f"  - [警告] 未找到对应的标注文件: {label_path}")
        
        except (IOError, SyntaxError) as e:
            # 捕获损坏图片导致的错误
            print(f"警告：无法打开或处理图片 {filename}，可能已损坏。错误: {e}")
        except Exception as e:
            print(f"处理 {filename} 时发生未知错误: {e}")

    print("\n--- 清理完成 ---")
    if dry_run:
        print("试运行结束。")
        print(f"总计发现 {deleted_images_count} 张小尺寸图片。")
        if delete_labels:
            print(f"总计发现 {deleted_labels_count} 个关联的标注文件。")
    else:
        print(f"总计删除了 {deleted_images_count} 张图片。")
        if delete_labels:
            print(f"总计删除了 {deleted_labels_count} 个关联的标注文件。")

def main():
    parser = argparse.ArgumentParser(
        description="删除指定目录中宽度或高度小于给定阈值的图片及其关联的标注文件。",
        formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument('image_directory', help="要检查的图像文件目录。")
    parser.add_argument('--min_size', type=int, default=100,
                        help="最小尺寸阈值。任何宽度或高度小于此值的图片都将被删除。默认为 100。")
    parser.add_argument('--delete_labels', action='store_true',
                        help="同时删除与小尺寸图片同名的标注文件。")
    parser.add_argument('--label_dir', type=str, default=None,
                        help="标注文件所在的目录。如果未提供，则假定与图像目录相同。")
    parser.add_argument('--label_ext', type=str, default='.txt',
                        help="标注文件的扩展名（包括点）。默认为 '.txt' (适用于YOLO)。")
    parser.add_argument('--dry-run', action='store_true',
                        help="试运行模式。只打印将要删除的文件列表，不执行实际删除操作。")

    args = parser.parse_args()

    find_and_delete_small_images(
        image_dir=args.image_directory,
        min_size=args.min_size,
        delete_labels=args.delete_labels,
        label_dir=args.label_dir,
        label_ext=args.label_ext,
        dry_run=args.dry_run
    )

if __name__ == "__main__":
    main()