import os
import shutil
import argparse

def sync_xml_with_images(xml_dir, image_dir, output_dir):
    """
    根据图像目录中的文件名，查找并复制匹配的XML文件到指定目录。

    :param xml_dir: 存放XML文件的源目录。
    :param image_dir: 存放图像文件的目录。
    :param output_dir: 存放匹配到的XML文件的目标目录。
    """
    # 1. 确保输出目录存在，如果不存在则创建
    if not os.path.exists(output_dir):
        print(f"目标目录不存在，正在创建: {output_dir}")
        os.makedirs(output_dir)
    else:
        print(f"目标目录已存在: {output_dir}")

    # 2. 获取所有图像文件的基本名称（不含扩展名）
    # 使用集合(set)可以快速查找
    supported_image_exts = {'.jpg', '.jpeg', '.png', '.bmp', '.gif', '.tiff'}
    image_basenames = set()
    for filename in os.listdir(image_dir):
        # os.path.splitext('cat.jpg') -> ('cat', '.jpg')
        basename, ext = os.path.splitext(filename)
        if ext.lower() in supported_image_exts:
            image_basenames.add(basename)
    
    if not image_basenames:
        print(f"警告: 在目录 '{image_dir}' 中没有找到支持的图像文件。")
        return

    print(f"在图像目录中找到 {len(image_basenames)} 个有效图像文件。")

    # 3. 遍历XML目录，查找匹配项并复制
    matched_count = 0
    total_xml_count = 0
    print("\n开始扫描并匹配XML文件...")
    for filename in os.listdir(xml_dir):
        # 确保处理的是XML文件
        if filename.lower().endswith('.xml'):
            total_xml_count += 1
            # 获取XML文件的基本名称
            xml_basename, _ = os.path.splitext(filename)
            
            # 4. 检查XML文件的基本名称是否存在于图像基本名称集合中
            if xml_basename in image_basenames:
                # 构建源文件和目标文件的完整路径
                source_xml_path = os.path.join(xml_dir, filename)
                dest_xml_path = os.path.join(output_dir, filename)
                
                # 复制文件
                shutil.copy2(source_xml_path, dest_xml_path)
                print(f"  [匹配成功] 复制: {filename} -> {output_dir}")
                matched_count += 1

    print("\n--- 操作完成 ---")
    print(f"总共扫描XML文件: {total_xml_count}")
    print(f"成功匹配并复制的XML文件数量: {matched_count}")
    print(f"文件已保存至: {os.path.abspath(output_dir)}")


if __name__ == "__main__":
    # 设置命令行参数解析器
    # 只根据图片匹配xml
    parser = argparse.ArgumentParser(description="根据图像文件匹配并复制XML标注文件。")
    
    parser.add_argument('--xml_dir', type=str, required=True, 
                        help='存放原始XML文件的目录路径。')
    parser.add_argument('--image_dir', type=str, required=True, 
                        help='存放图像文件的目录路径。')
    parser.add_argument('--output_dir', type=str, required=True, 
                        help='用于存放匹配成功的XML文件的目标目录路径。')

    args = parser.parse_args()

    # 执行主函数
    sync_xml_with_images(args.xml_dir, args.image_dir, args.output_dir)