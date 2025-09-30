#!/usr/bin/env python
# -*- coding: utf-8 -*-

import os
import shutil
import argparse

def find_and_move_pairs(image_dir, xml_dir, dest_dir):
    """
    在图像目录和XML目录中查找文件名一致的文件对，并将它们移动到目标目录。

    :param image_dir: 包含图像文件的目录。
    :param xml_dir: 包含XML标注文件的目录。
    :param dest_dir: 用于存放匹配文件对的目标目录。
    """
    # --- 1. 验证源目录是否存在 ---
    if not os.path.isdir(image_dir):
        print(f"错误：图像源目录不存在: {image_dir}")
        return
    if not os.path.isdir(xml_dir):
        print(f"错误：XML源目录不存在: {xml_dir}")
        return

    # --- 2. 创建目标目录结构 ---
    dest_image_dir = os.path.join(dest_dir, 'images')
    dest_xml_dir = os.path.join(dest_dir, 'annotations')
    
    os.makedirs(dest_image_dir, exist_ok=True)
    os.makedirs(dest_xml_dir, exist_ok=True)
    
    print(f"文件将被移动到以下目录:")
    print(f"  - 图像 -> {dest_image_dir}")
    print(f"  - 标注 -> {dest_xml_dir}")
    print("-" * 30)

    # --- 3. 获取并匹配文件名 ---
    # 定义支持的图像文件扩展名
    image_extensions = ('.jpg', '.jpeg', '.png', '.bmp','.npy')

    # 使用字典来存储 {文件名（无扩展名）: 完整文件名}
    # 这可以处理文件名中包含点的情况，例如 'image.1.jpg'
    image_files = {os.path.splitext(f)[0]: f for f in os.listdir(image_dir)
                   if f.lower().endswith(image_extensions) and os.path.isfile(os.path.join(image_dir, f))}
    
    xml_files = {os.path.splitext(f)[0]: f for f in os.listdir(xml_dir)
                 if f.lower().endswith('.xml') and os.path.isfile(os.path.join(xml_dir, f))}

    # 找到两个字典中共同的键（即匹配的文件名）
    common_basenames = set(image_files.keys()).intersection(xml_files.keys())

    if not common_basenames:
        print("没有找到任何匹配的图像和XML文件对。")
        return

    print(f"找到了 {len(common_basenames)} 对匹配的文件。准备开始移动...")

    # --- 4. 遍历并移动文件对 ---
    moved_pairs_count = 0
    failed_count = 0

    for basename in sorted(list(common_basenames)):
        # 获取完整的文件名
        image_filename = image_files[basename]
        xml_filename = xml_files[basename]

        # 构建源文件和目标文件的完整路径
        source_image_path = os.path.join(image_dir, image_filename)
        dest_image_path = os.path.join(dest_image_dir, image_filename)
        
        source_xml_path = os.path.join(xml_dir, xml_filename)
        dest_xml_path = os.path.join(dest_xml_dir, xml_filename)

        try:
            # 移动文件
            shutil.copy(source_image_path, dest_image_path)
            shutil.copy(source_xml_path, dest_xml_path)
            print(f"  [成功] 已移动: {image_filename} 和 {xml_filename}")
            moved_pairs_count += 1
        except Exception as e:
            print(f"  [失败] 移动 {basename} 文件对时出错: {e}")
            failed_count += 1
            # 考虑是否需要将已成功移动的文件移回，以保持原子性
            # 此处为简化，暂不处理部分移动成功的情况

    # --- 5. 输出最终报告 ---
    print("-" * 30)
    print("操作完成！")
    print(f"成功移动的文件对数量: {moved_pairs_count}")
    if failed_count > 0:
        print(f"失败的文件对数量: {failed_count}")


def main():
    """
    主函数，用于解析命令行参数。
    """
    parser = argparse.ArgumentParser(
        description="查找图像目录和XML目录中文件名一致的文件对，并将它们移动到指定的目标目录。",
        formatter_class=argparse.RawTextHelpFormatter
    )
    
    parser.add_argument('image_directory', help="包含图像文件的源目录 (例如: A/image)。")
    parser.add_argument('xml_directory', help="包含XML文件的源目录 (例如: A/annotations)。")
    parser.add_argument('destination_directory', help="用于存放匹配文件对的目标目录。")

    args = parser.parse_args()

    find_and_move_pairs(args.image_directory, args.xml_directory, args.destination_directory)


if __name__ == "__main__":
    main()