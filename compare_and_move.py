import os
import shutil
from pathlib import Path

def compare_and_move_files(dir1: str, dir2: str, dest_dir: str):
    """
    比较两个目录下的文件（忽略后缀名），并将不同的文件移动到目标目录。
    “不同”指的是文件名（不含后缀）只在其中一个目录中存在。

    :param dir1: 第一个要比较的目录路径。
    :param dir2: 第二个要比较的目录路径。
    :param dest_dir: 用于存放不同文件的目标目录路径。
    """
    # 1. 将字符串路径转换为 Path 对象，方便操作
    path1 = Path(dir1)
    path2 = Path(dir2)
    dest_path = Path(dest_dir)

    # 检查源目录是否存在
    if not path1.is_dir() or not path2.is_dir():
        print(f"错误：源目录 '{dir1}' 或 '{dir2}' 不存在。")
        return

    # 2. 如果目标目录不存在，则创建它（包括任何必要的父目录）
    dest_path.mkdir(parents=True, exist_ok=True)
    print(f"源目录1: {path1.resolve()}")
    print(f"源目录2: {path2.resolve()}")
    print(f"目标目录: {dest_path.resolve()}\n")

    # 3. 创建从文件名（stem）到完整文件路径的映射
    #    我们只处理文件，忽略子目录
    files_map1 = {p.stem: p for p in path1.iterdir() if p.is_file()}
    files_map2 = {p.stem: p for p in path2.iterdir() if p.is_file()}

    # 4. 获取两个目录中所有文件名的集合
    stems1 = set(files_map1.keys())
    stems2 = set(files_map2.keys())

    # 5. 使用集合运算找出各自独有的文件名
    unique_to_dir1 = stems1 - stems2
    unique_to_dir2 = stems2 - stems1
    
    if not unique_to_dir1 and not unique_to_dir2:
        print("两个目录中的文件（忽略后缀名）完全相同，没有文件需要移动。")
        return

    moved_count = 0
    
    print("开始移动文件...")

    # 6. 移动只在 dir1 中存在的文件
    for stem in unique_to_dir1:
        source_file = files_map1[stem]
        destination_file = dest_path / source_file.name
        print(f"  - 发现 '{dir1}' 中独有文件: {source_file.name}")
        try:
            shutil.move(str(source_file), str(destination_file))
            print(f"    -> 已移动到 '{dest_dir}'")
            moved_count += 1
        except shutil.Error as e:
            # 如果目标位置已存在同名文件，shutil.move 会抛出 Error
            print(f"    -> 移动失败: 目标目录中已存在同名文件 '{destination_file.name}'。错误: {e}")

    # 7. 移动只在 dir2 中存在的文件
    for stem in unique_to_dir2:
        source_file = files_map2[stem]
        destination_file = dest_path / source_file.name
        print(f"  - 发现 '{dir2}' 中独有文件: {source_file.name}")
        try:
            shutil.move(str(source_file), str(destination_file))
            print(f"    -> 已移动到 '{dest_dir}'")
            moved_count += 1
        except shutil.Error as e:
            print(f"    -> 移动失败: 目标目录中已存在同名文件 '{destination_file.name}'。错误: {e}")

    print(f"\n操作完成。总共移动了 {moved_count} 个文件。")


# --- 使用示例 ---
if __name__ == "__main__":
   

    # 定义目录名称
    DIR_A = "/data1/home/lwx/work/DataSet/DataSet_Smoke_V2/smoke_com/annotations/val"
    DIR_B = "/data1/home/lwx/work/DataSet/DataSet_Smoke_V2/smoke_com/images/val"
    DEST_DIR = "mismatch"
  
   
    source_directory_1 = DIR_A
    source_directory_2 = DIR_B
    destination_directory = DEST_DIR
    
    # 调用主函数
    compare_and_move_files(source_directory_1, source_directory_2, destination_directory)
    
