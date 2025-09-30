import os
import argparse

def rename_images(image_dir, prefix='xinnengyuan', start_index=1):
    """
    批量重命名指定目录下的图像文件。

    :param image_dir: 包含图像文件的目录路径。
    :param prefix: 新文件名的前缀。
    :param start_index: 重命名的起始编号。
    """
    # 1. 检查目录是否存在
    if not os.path.isdir(image_dir):
        print(f"错误: 目录不存在 -> '{image_dir}'")
        return

    # 2. 定义支持的图像文件扩展名
    supported_exts = {'.jpg', '.jpeg', '.png', '.bmp', '.gif', '.tiff'}

    # 3. 获取所有图像文件并按字母顺序排序
    try:
        # 列出所有文件，并筛选出图像文件
        image_files = [
            f for f in os.listdir(image_dir) 
            if os.path.splitext(f)[1].lower() in supported_exts
        ]
        
        # 按文件名排序，确保重命名顺序一致
        image_files.sort()

        if not image_files:
            print(f"在目录 '{image_dir}' 中没有找到支持的图像文件。")
            return
            
    except OSError as e:
        print(f"错误: 无法访问目录 '{image_dir}'. 原因: {e}")
        return

    # 4. 计算为了对齐而需要的补零位数
    # 例如，如果有150张图，总数是 150 + start_index - 1，需要3位数 (001, 010, 150)
    total_files = len(image_files)
    # 计算最大编号的位数，用于补零
    max_num = total_files + start_index - 1
    padding_width = len(str(max_num))
    
    print(f"找到 {total_files} 个图像文件。将使用 '{prefix}_' 前缀进行重命名。")
    print(f"数字将从 {start_index} 开始，并补全至 {padding_width} 位。")

    # 5. 遍历并重命名文件
    renamed_count = 0
    for i, filename in enumerate(image_files):
        # 计算新的序号
        current_num = start_index + i
        
        # 获取文件扩展名 (例如: '.jpg')
        extension = os.path.splitext(filename)[1]
        
        # 创建新的文件名 (例如: 'xinnengyuan_001.jpg')
        new_name = f"{prefix}_{str(current_num).zfill(padding_width)}{extension}"
        
        # 获取旧文件和新文件的完整路径
        old_path = os.path.join(image_dir, filename)
        new_path = os.path.join(image_dir, new_name)
        
        # 确保不会重命名为自身
        if old_path == new_path:
            print(f"跳过: '{filename}' 已经是目标名称。")
            continue
            
        # 执行重命名
        try:
            os.rename(old_path, new_path)
            print(f"  重命名: '{filename}' -> '{new_name}'")
            renamed_count += 1
        except OSError as e:
            print(f"  [失败] 无法重命名 '{filename}'. 原因: {e}")

    print("\n--- 操作完成 ---")
    print(f"成功重命名 {renamed_count} / {total_files} 个文件。")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="批量重命名目录中的图像文件，并按顺序编号。",
        formatter_class=argparse.RawTextHelpFormatter # 保持帮助信息格式
    )
    
    parser.add_argument(
        '--dir', 
        type=str, 
        required=True, 
        help="要重命名图像的目标目录路径。"
    )
    parser.add_argument(
        '--prefix', 
        type=str, 
        default='OutDoor-Neg', 
        help="新文件名的前缀。\n(默认: 'xinnengyuan')"
    )
    parser.add_argument(
        '--start', 
        type=int, 
        default=1, 
        help="编号的起始数字。\n(默认: 1)"
    )

    args = parser.parse_args()

    rename_images(args.dir, args.prefix, args.start)