import shutil
from pathlib import Path

def copy_dataset_A_to_B(dir_a_base: str, dir_b_base: str):
    """
    将 A/image 和 A/annotation 目录下的所有内容复制到
    B/images 和 B/annotations。

    如果目标位置已存在同名文件，它将被源文件覆盖。

    :param dir_a_base: 源目录 A 的根路径。
    :param dir_b_base: 目标目录 B 的根路径。
    """
    # 1. 定义所有相关路径
    path_a = Path(dir_a_base)
    path_b = Path(dir_b_base)

    a_img_path = path_a / "images_sub_1"
    a_ann_path = path_a / "annotations_sub_1"
    b_img_path = path_b / "images" / 'val'
    b_ann_path = path_b / "annotations" / "val"

    # 2. 确保所有目录都存在，如果不存在则创建
    print("--- 检查并创建目录 ---")
    for p in [a_img_path, a_ann_path, b_img_path, b_ann_path]:
        p.mkdir(parents=True, exist_ok=True)
        print(f"目录已就绪: {p}")

    # --- 开始从 A 复制到 B ---
    print("\n--- 开始从 A 复制到 B ---")
    
    # 3. 复制 A/image -> B/images
    copied_images_count = 0
    # 使用 .glob('*') 来获取所有文件和目录，然后用 is_file() 过滤
    for file_a in a_img_path.glob('*'):
        if file_a.is_file():
            shutil.copy2(file_a, b_img_path)
            copied_images_count += 1
    print(f"从 '{a_img_path.name}' 复制了 {copied_images_count} 个文件到 '{b_img_path.name}'")
    
    # 4. 复制 A/annotation -> B/annotations
    copied_annotations_count = 0
    for file_a in a_ann_path.glob('*'):
        if file_a.is_file():
            shutil.copy2(file_a, b_ann_path)
            copied_annotations_count += 1
    print(f"从 '{a_ann_path.name}' 复制了 {copied_annotations_count} 个文件到 '{b_ann_path.name}'")

    print("\n--- 操作完成 ---")


# --- 使用示例 ---
if __name__ == "__main__":
 

    # 使用我们创建的测试目录
    source_dataset_dir = '/data1/home/lwx/work/DataSet/DataSet_smoke/Smoke_Only/smoke_train_filtered/split'
    target_dataset_dir = '/data1/home/lwx/work/DataSet/DataSet_Smoke_V2/smoke_com'
    
    # 调用主函数
    copy_dataset_A_to_B(source_dataset_dir, target_dataset_dir)

