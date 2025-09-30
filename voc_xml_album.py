# -------------------------
# 导入所需的库
# -------------------------
import albumentations as A  # 用于图像增强的核心库
import cv2  # OpenCV库，用于图像的读取、写入和基本操作
import numpy as np  # 用于数值运算，特别是数组操作
import xml.etree.ElementTree as ET  # 用于解析和创建XML文件
from pathlib import Path  # 用于处理文件和目录路径，使其跨平台兼容
import os  # 用于与操作系统交互，如创建目录
import shutil  # 用于高级文件操作，如复制文件
import concurrent.futures  # 用于实现并行处理，加速数据增强过程
import argparse  # 用于从命令行解析参数，使脚本更灵活
import logging  # 用于记录程序运行信息，比print()更强大和规范

# -------------------------
# 全局配置
# -------------------------
# 配置日志记录器
# level=logging.INFO 表示只记录INFO级别及以上（WARNING, ERROR, CRITICAL）的信息
# format 指定了日志消息的格式，包含时间、日志级别和消息内容
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# -------------------------
# 核心功能函数
# -------------------------

def parse_voc_xml(xml_path):
    """
    解析PASCAL VOC格式的XML标注文件。

    Args:
        xml_path (str or Path): XML文件的路径。

    Returns:
        tuple: 一个包含两个元素的元组：
               - boxes (np.array): 所有目标框的坐标，形状为 (N, 4)，格式为 [xmin, ymin, xmax, ymax]。
               - labels (list): 对应每个目标框的类别标签列表。
    """
    # 解析XML文件树
    tree = ET.parse(xml_path)
    root = tree.getroot()
    
    boxes = []
    labels = []
    
    # 遍历XML中所有的 'object' 标签
    for obj in root.findall('object'):
        name = obj.find('name').text
        bbox = obj.find('bndbox')
        xmin = float(bbox.find('xmin').text)
        ymin = float(bbox.find('ymin').text)
        xmax = float(bbox.find('xmax').text)
        ymax = float(bbox.find('ymax').text)
        
        boxes.append([xmin, ymin, xmax, ymax])
        labels.append(name)
        
    return np.array(boxes), labels

def save_voc_xml(xml_path, img_shape, boxes, labels, output_path):
    """
    将增强后的标注信息保存为PASCAL VOC格式的XML文件。

    Args:
        xml_path (str or Path): 原始XML文件的路径，用于复制元数据。
        img_shape (tuple): 增强后图像的形状 (height, width, channels)。
        boxes (list or np.array): 增强后目标框的坐标列表。
        labels (list): 增强后目标框的标签列表。
        output_path (str or Path): 输出XML文件的保存路径。
    """
    # 创建XML根元素 <annotation>
    root = ET.Element('annotation')
    
    try:
        # 尝试解析原始XML以复制元数据（如folder, source等）
        orig_tree = ET.parse(xml_path)
        orig_root = orig_tree.getroot()
        for elem in orig_root:
            # 只复制非核心信息，size和object将重新生成
            if elem.tag not in ['object', 'size', 'filename']:
                root.append(elem)
        # 更新<filename>标签为新的文件名
        ET.SubElement(root, 'filename').text = Path(output_path).with_suffix('.jpg').name
    except ET.ParseError:
        # 如果原始XML解析失败（例如，对于没有原始XML的新增裁剪图像），则创建最基本的元数据
        ET.SubElement(root, 'folder').text = "Unknown"
        ET.SubElement(root, 'filename').text = Path(output_path).with_suffix('.jpg').name
        ET.SubElement(root, 'path').text = "Unknown"
        source = ET.SubElement(root, 'source')
        ET.SubElement(source, 'database').text = "Unknown"

    # 添加或更新图像尺寸信息 <size>
    size = ET.SubElement(root, 'size')
    ET.SubElement(size, 'width').text = str(img_shape[1])
    ET.SubElement(size, 'height').text = str(img_shape[0])
    ET.SubElement(size, 'depth').text = str(img_shape[2])

    # 遍历所有增强后的框和标签，为每一个创建 <object> 元素
    for box, label in zip(boxes, labels):
        obj = ET.SubElement(root, 'object')
        ET.SubElement(obj, 'name').text = label
        # 添加VOC标准中一些常用的默认值
        ET.SubElement(obj, 'pose').text = "Unspecified"
        ET.SubElement(obj, 'truncated').text = "0"
        ET.SubElement(obj, 'difficult').text = "0"
        
        bbox = ET.SubElement(obj, 'bndbox')
        ET.SubElement(bbox, 'xmin').text = str(int(box[0]))
        ET.SubElement(bbox, 'ymin').text = str(int(box[1]))
        ET.SubElement(bbox, 'xmax').text = str(int(box[2]))
        ET.SubElement(bbox, 'ymax').text = str(int(box[3]))

    # 将构建好的XML树写入文件
    tree = ET.ElementTree(root)
    tree.write(output_path, encoding='utf-8')

def get_augmentations(img_height, img_width):
    """
    定义并返回数据增强的pipeline。
    (版本说明: 优化了针对小目标的增强策略)

    Args:
        img_height (int): 目标图像高度。
        img_width (int): 目标图像宽度。

    Returns:
        tuple: 包含两个增强pipeline的元组 (transform, crop_transform)。
    """
    # ----------------------------------------------------------------------------------
    # _# 修改_: 重新设计增强策略，使其对小目标更友好
    # 我们将使用 A.OneOf 来确保每次只执行一种主要的几何变换路径
    # 路径1: 安全裁剪（特写），专门用来学习小目标
    # 路径2: 较为温和的全局变换，保留整体场景
    # ----------------------------------------------------------------------------------
    transform = A.Compose([
        # 步骤1: 先进行颜色和翻转等不影响目标位置的变换
        A.HorizontalFlip(p=0.5),
        A.ToGray(p=0.4), #灰度图像转换
        A.RandomBrightnessContrast(brightness_limit=0.2, contrast_limit=0.2, p=0.5),
        A.HueSaturationValue(hue_shift_limit=20, sat_shift_limit=30, val_shift_limit=20, p=0.5),
        A.OneOf([
            A.MotionBlur(blur_limit=7, p=0.5),
            A.MedianBlur(blur_limit=5, p=0.5),
            A.GaussianBlur(blur_limit=(3, 7), p=0.5),
        ], p=0.5),

        # 步骤2: 从图中随机挑选一个物体，在保证这个物体被完整包含的前提下，连同它周围的一些随机背景一起剪下来，然后放大到标准尺寸，最终制作成一个高质量的“特写”训练样本，交给模型去学习。
        A.OneOf([
            # 选项A (70%的概率): 安全裁剪，放大目标。这是学习小目标的关键！
            A.RandomSizedBBoxSafeCrop(
                height=img_height,
                width=img_width,
                erosion_rate=0.0,  # 对于极小目标，erosion_rate设为0，确保它被完整包含
                p=1.0  # 在这个分支中，总是执行
            ),          
            # 选项B (30%的概率): 较为安全的全局变换
            A.Compose([
                A.RandomScale(scale_limit=0.1, p=0.8), # 减小缩放范围，降低风险
                A.PadIfNeeded(min_height=img_height, min_width=img_width, border_mode=cv2.BORDER_CONSTANT, p=1.0),
                # _# 关键修改_: 移除了风险极高的 RandomCrop
                # 这里只做缩放和填充，保留完整的图像内容
            ], p=1.0)
        ], p=1.0), # p=1.0 确保上面两个选项必须执行一个
    ], 
    bbox_params=A.BboxParams(
        format='pascal_voc',
        label_fields=['labels'],
        min_visibility=0.2, #只要有超过80%的区域被切掉，这个框就会被丢弃
    ))

    # _# 修改_: crop_transform 不再需要了，因为它的逻辑已经被合并到主transform中
    # 为了保持代码结构，我们可以返回同一个transform两次，或者直接修改process_one_image的逻辑
    return transform, transform # 返回同一个transform

# -------------------------------------------------------------
# 您还需要稍微修改 process_one_image 函数，因为它之前的逻辑是两步变换
# -------------------------------------------------------------
def process_one_image(args):
    """
    处理单张图片的完整增强流程。
    (版本说明: 简化为单步增强流程，逻辑更清晰)
    """
    image_path, xml_path, output_image_dir, output_xml_dir, aug_times, target_classes, img_height, img_width = args
    
    # _# 修改_: 现在我们只有一个统一的、更强大的transform
    transform, _ = get_augmentations(img_height, img_width)

    try:
        image = cv2.imread(str(image_path))
        if image is None:
            logging.warning(f"无法读取图像 {image_path}, 跳过...")
            return

        boxes, labels = parse_voc_xml(xml_path)
        if len(boxes) == 0:
            logging.warning(f"图像 {image_path} 中没有标注框, 跳过增强...")
            return

        for i in range(aug_times):
            try:
                # _# 修改_: 现在只调用一次transform即可
                transformed = transform(image=image, bboxes=boxes, labels=labels)
                
                if len(transformed['bboxes']) == 0:
                    continue

                # 直接保存增强后的结果
                aug_img_name = f"aug_{i}_{Path(image_path).name}"
                aug_xml_name = f"aug_{i}_{Path(xml_path).name}"
                output_image_path = os.path.join(output_image_dir, aug_img_name)
                output_xml_path = os.path.join(output_xml_dir, aug_xml_name)
                
                cv2.imwrite(output_image_path, transformed['image'])
                save_voc_xml(xml_path, transformed['image'].shape, transformed['bboxes'], transformed['labels'], output_xml_path)

            except Exception as e:
                logging.error(f"处理 {Path(image_path).name} 的第 {i+1} 次增强时出错: {e}", exc_info=True)

    except Exception as e:
        logging.error(f"处理图片 {Path(image_path).name} 时发生严重错误: {e}", exc_info=True)


def main(args):
    """
    主函数，负责协调整个数据增强流程。
    """
    # 1. 创建输出目录结构
    output_image_dir = os.path.join(args.output_dir, 'JPEGImages')
    output_xml_dir = os.path.join(args.output_dir, 'Annotations')
    os.makedirs(output_image_dir, exist_ok=True)
    os.makedirs(output_xml_dir, exist_ok=True)

    # 2. 查找所有支持的图像文件
    image_files = list(Path(args.image_dir).glob('*.jpg')) + list(Path(args.image_dir).glob('*.jpeg')) + list(Path(args.image_dir).glob('*.png'))
    logging.info(f"找到 {len(image_files)} 个图像文件。")

    # 3. 首先将所有原始文件复制到输出目录，确保增强后的数据集是完整的
    logging.info("开始复制原始文件...")
    for image_path in image_files:
        shutil.copy2(str(image_path), output_image_dir)
        xml_path = Path(args.xml_dir) / f"{image_path.stem}.xml"
        if xml_path.exists():
            shutil.copy2(str(xml_path), output_xml_dir)

    # 4. 准备并行处理任务
    logging.info(f"开始进行 {args.aug_times} 倍数据增强，使用并行处理...")
    tasks = []
    for image_path in image_files:
        xml_path = Path(args.xml_dir) / f"{image_path.stem}.xml"
        if not xml_path.exists():
            logging.warning(f"未找到对应的XML文件 {xml_path}，跳过此图像的增强。")
            continue
        # 将每个图像的处理任务打包成一个元组，包含所有 process_one_image 函数需要的参数
        tasks.append((str(image_path), str(xml_path), output_image_dir, output_xml_dir, args.aug_times, args.target_classes, args.img_height, args.img_width))
    
    # 5. 使用进程池执行所有任务
    # ProcessPoolExecutor 会自动管理一个CPU核心池，将tasks列表中的任务分配给空闲的进程
    # 这极大地提高了处理大量文件的速度
    with concurrent.futures.ProcessPoolExecutor(max_workers=args.workers) as executor:
        # executor.map 会将 process_one_image 函数应用到 tasks 列表的每一个元素上
        executor.map(process_one_image, tasks)
        
    logging.info("数据增强处理完成！")


# -------------------------
# 脚本入口点
# -------------------------
if __name__ == "__main__":
    # 使用 argparse 创建一个命令行参数解析器
    parser = argparse.ArgumentParser(description="使用Albumentations对VOC数据集进行并行数据增强")
    
    # 定义脚本接受的命令行参数
    parser.add_argument('--image_dir', type=str, required=True, help='原始图片文件夹路径 (例如: data/images)')
    parser.add_argument('--xml_dir', type=str, required=True, help='原始XML标注文件夹路径 (例如: data/annotations)')
    parser.add_argument('--output_dir', type=str, required=True, help='增强后数据集的输出文件夹路径 (例如: augmented_data)')
    parser.add_argument('--aug_times', type=int, default=2, help='每张图片被增强的次数')
    parser.add_argument('--target_classes', nargs='+', default=["car", "truck", "bicyle", "human"], help='需要进行额外裁剪增强的目标类别列表，用空格分隔')
    parser.add_argument('--img_height', type=int, default=1020, help='所有输出图像将被统一调整到的高度')
    parser.add_argument('--img_width', type=int, default=1920,help='所有输出图像将被统一调整到的宽度')
    parser.add_argument('--workers', type=int, default=os.cpu_count(), help='用于并行处理的CPU核心数，默认为全部可用核心')
    
    # 解析命令行传入的参数
    cli_args = parser.parse_args()
    
    # 修正一个潜在问题：如果只提供一个目标类别，argparse可能不会将其视为列表
    if not isinstance(cli_args.target_classes, list):
        cli_args.target_classes = [cli_args.target_classes]
        
    # 打印最终使用的配置信息
    logging.info(f"配置信息: {cli_args}")
    
    # 调用主函数，开始执行
    main(cli_args)