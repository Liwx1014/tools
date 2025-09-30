#!/usr/bin/env python
# -*- coding: utf-8 -*-

import os
import shutil
import argparse

def copy_and_overwrite_files(source_dir, dest_dir):
    """
    将源目录中的所有 .xml 文件复制到目标目录，覆盖同名文件。

    :param source_dir: 包含更新后文件的源目录。
    :param dest_dir: 需要被更新的原始文件目录。
    """
    # --- 1. 验证目录是否存在 ---
    if not os.path.isdir(source_dir):
        print(f"错误：源目录不存在: {source_dir}")
        return
    if not os.path.isdir(dest_dir):
        print(f"错误：目标目录不存在: {dest_dir}")
        return

    print(f"源目录: {source_dir}")
    print(f"目标目录: {dest_dir}")
    print("-" * 30)

    # --- 2. 查找源目录中所有要复制的 .xml 文件 ---
    try:
        # 只处理文件，忽略子目录
        files_to_copy = [f for f in os.listdir(source_dir) 
                         if f.lower().endswith('.xml') and os.path.isfile(os.path.join(source_dir, f))]
    except OSError as e:
        print(f"错误：读取源目录时发生错误: {e}")
        return

    if not files_to_copy:
        print("在源目录中没有找到任何 .xml 文件进行复制。")
        return

    print(f"准备从源目录复制 {len(files_to_copy)} 个 .xml 文件到目标目录...")

    # --- 3. 遍历并执行复制/覆盖操作 ---
    copied_count = 0
    failed_count = 0

    for filename in sorted(files_to_copy):
        source_path = os.path.join(source_dir, filename)
        destination_path = os.path.join(dest_dir, filename)

        try:
            # shutil.copy2 会覆盖目标文件，并保留元数据（如修改时间）
            shutil.copy2(source_path, destination_path)
            print(f"  [成功] 已复制并覆盖: {filename}")
            copied_count += 1
        except Exception as e:
            print(f"  [失败] 复制 {filename} 时出错: {e}")
            failed_count += 1
    
    # --- 4. 输出最终报告 ---
    print("-" * 30)
    print("操作完成！")
    print(f"成功复制的文件数量: {copied_count}")
    if failed_count > 0:
        print(f"失败的文件数量: {failed_count}")
    print(f"总计尝试复制 {len(files_to_copy)} 个文件。")


def main():
    """
    主函数，用于解析命令行参数。
    """
    parser = argparse.ArgumentParser(
        description="将一个源目录中的所有XML文件复制到目标目录，覆盖同名文件以完成更新。",
        formatter_class=argparse.RawTextHelpFormatter
    )
    
    parser.add_argument('source_directory', help="包含更新后XML文件的源目录。")
    parser.add_argument('destination_directory', help="将被更新的原始XML文件所在的目标目录。")

    args = parser.parse_args()

    copy_and_overwrite_files(args.source_directory, args.destination_directory)


if __name__ == "__main__":
    main()