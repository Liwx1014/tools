#!/usr/bin/env python
# -*- coding: utf-8 -*-

import os
import shutil
import argparse

def find_and_copy_common_files_separated(dir_a, dir_b, dest_dir_parent):
    """
    对比目录A和目录B中的XML文件，如果文件名相同，则将它们分别从A和B
    拷贝到目标目录下的 'from_A' 和 'from_B' 子目录中。

    :param dir_a: 目录A的路径 (源)
    :param dir_b: 目录B的路径 (源)
    :param dest_dir_parent: 存放结果的主目标目录路径
    """
    # --- 1. 验证输入目录是否存在 ---
    if not os.path.isdir(dir_a):
        print(f"错误：目录 A 不存在: {dir_a}")
        return
    if not os.path.isdir(dir_b):
        print(f"错误：目录 B 不存在: {dir_b}")
        return

    # --- 2. 创建目标子目录 ---
    # 定义两个子目录的路径
    dest_dir_a = os.path.join(dest_dir_parent, 'from_original')
    dest_dir_b = os.path.join(dest_dir_parent, 'from_changed')
    
    # 使用 exist_ok=True 避免在目录已存在时报错
    os.makedirs(dest_dir_a, exist_ok=True)
    os.makedirs(dest_dir_b, exist_ok=True)
    
    print(f"结果将分别存放在以下两个目录中:")
    print(f"  - 源 A -> {dest_dir_a}")
    print(f"  - 源 B -> {dest_dir_b}")

    # --- 3. 获取两个目录下的所有XML文件名 ---
    # 使用集合(set)可以高效地进行交集运算
    try:
        files_a = {f for f in os.listdir(dir_a) 
                   if f.lower().endswith('.xml') and os.path.isfile(os.path.join(dir_a, f))}
        
        files_b = {f for f in os.listdir(dir_b) 
                   if f.lower().endswith('.xml') and os.path.isfile(os.path.join(dir_b, f))}
    except OSError as e:
        print(f"错误：读取目录时发生错误: {e}")
        return

    # --- 4. 找到同名文件 ---
    common_filenames = files_a.intersection(files_b)

    if not common_filenames:
        print("\n在目录 A 和 B 中没有找到任何同名的 .xml 文件。")
        return

    print(f"\n找到了 {len(common_filenames)} 个同名的 .xml 文件。准备开始拷贝...")

    # --- 5. 遍历同名文件并执行拷贝 ---
    processed_count = 0
    for filename in sorted(list(common_filenames)):
        print(f"处理文件: {filename}")
        
        # 定义源文件和目标文件的完整路径
        source_path_a = os.path.join(dir_a, filename)
        destination_path_a = os.path.join(dest_dir_a, filename)
        
        source_path_b = os.path.join(dir_b, filename)
        destination_path_b = os.path.join(dest_dir_b, filename)

        try:
            # 拷贝来自目录A的文件
            shutil.copy2(source_path_a, destination_path_a)
            print(f"  - [成功] 拷贝 A -> {destination_path_a}")
            
            # 拷贝来自目录B的文件
            shutil.copy2(source_path_b, destination_path_b)
            print(f"  - [成功] 拷贝 B -> {destination_path_b}")
            
            processed_count += 1
        except Exception as e:
            print(f"  - [失败] 拷贝 {filename} 时出错: {e}")

    print("\n处理完成！")
    print(f"总计成功处理了 {processed_count} / {len(common_filenames)} 个同名文件。")
    print(f"请到 '{dest_dir_parent}' 目录查看结果。")


def main():
    """
    主函数，用于解析命令行参数。
    """
    parser = argparse.ArgumentParser(
        description="对比A、B两个目录中的XML文件，并将同名文件分别从A和B拷贝到目标目录下的 'from_A' 和 'from_B' 子文件夹中。",
        formatter_class=argparse.RawTextHelpFormatter
    )
    
    parser.add_argument('dir_a', help="目录A的路径。")
    parser.add_argument('dir_b', help="目录B的路径。")
    parser.add_argument('dest_dir', help="主目标目录的路径，脚本将在此目录下创建 'from_A' 和 'from_B' 两个子目录。")

    args = parser.parse_args()

    find_and_copy_common_files_separated(args.dir_a, args.dir_b, args.dest_dir)


if __name__ == "__main__":
    main()