import cv2
import numpy as np
import os
import shutil
from tqdm import tqdm

def classify_day_night_histogram(image_path, dark_threshold=10, dark_percentage_threshold=0.98):
    """
    使用亮度直方图分析法判断白天或黑夜。
    这是一个核心的分类函数，只返回结果，不进行打印等副作用操作。

    Args:
        image_path (str): 图像文件路径。
        dark_threshold (int): 定义“暗像素”的亮度上限 (0-255)。
        dark_percentage_threshold (float): 暗像素占比的阈值 (0.0-1.0)。这个值越大，要求更“黑”才算夜晚

    Returns:
        int: "day:0", "night:1"
    """
    try:
        img = cv2.imread(image_path)
        if img is None:
            return f"error: image could not be read"
            
        gray_img = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        
        hist = cv2.calcHist([gray_img], [0], None, [256], [0, 256])
        
        total_pixels = gray_img.shape[0] * gray_img.shape[1]
        if total_pixels == 0:
            return "error: image has zero pixels"

        dark_pixels = np.sum(hist[:dark_threshold])
        dark_percentage = dark_pixels / total_pixels
        
        if dark_percentage > dark_percentage_threshold:
            return "night"
        else:
            return "day"
            
    except Exception as e:
        return f"error: {e}"

def sort_images_by_time_of_day(source_dir, output_dir, dark_thresh, dark_percent_thresh):
    """
    遍历源目录中的所有图像，进行分类，并复制到目标目录下的相应子文件夹。

    Args:
        source_dir (str): 包含待分类图像的源文件夹。
        output_dir (str): 用于存放分类后图像的目标文件夹。
        dark_thresh (int): 传递给分类函数的暗像素亮度阈值。
        dark_percent_thresh (float): 传递给分类函数的暗像素百分比阈值。
    """
    # --- 1. 输入验证和目录设置 ---
    if not os.path.isdir(source_dir):
        print(f"错误: 源目录 '{source_dir}' 不存在。")
        return

    # 创建目标子目录
    day_dir = os.path.join(output_dir, 'day')
    night_dir = os.path.join(output_dir, 'night')
    error_dir = os.path.join(output_dir, 'error')

    os.makedirs(day_dir, exist_ok=True)
    os.makedirs(night_dir, exist_ok=True)
    os.makedirs(error_dir, exist_ok=True)
    
    print(f"源目录: {source_dir}")
    print(f"目标目录: {output_dir}")
    print(f"  - 白天图像将存入: {day_dir}")
    print(f"  - 夜间图像将存入: {night_dir}")
    print("-" * 30)

    # --- 2. 发现所有图像文件 ---
    allowed_extensions = {'.jpg', '.jpeg', '.png', '.bmp', '.tiff'}
    image_files = [f for f in os.listdir(source_dir) 
                   if os.path.splitext(f)[1].lower() in allowed_extensions]

    if not image_files:
        print("在源目录中没有找到任何支持的图像文件。")
        return

    # --- 3. 遍历、分类和复制 ---
    day_count = 0
    night_count = 0
    error_count = 0

    # 使用tqdm创建进度条，提供更好的用户体验
    for filename in tqdm(image_files, desc="正在分类图像"):
        source_path = os.path.join(source_dir, filename)
        
        # 调用核心分类函数
        result = classify_day_night_histogram(source_path, dark_thresh, dark_percent_thresh)
        
        # 根据分类结果决定目标路径并复制文件
        if result == "day":
            dest_path = os.path.join(day_dir, filename)
            shutil.copy2(source_path, dest_path) # copy2 会保留元数据
            day_count += 1
        elif result == "night":
            dest_path = os.path.join(night_dir, filename)
            shutil.copy2(source_path, dest_path)
            night_count += 1
        else: # 处理错误情况
            dest_path = os.path.join(error_dir, filename)
            shutil.copy2(source_path, dest_path)
            error_count += 1
            # 在tqdm进度条上方打印错误信息
            tqdm.write(f"警告: 处理 '{filename}' 时出错. 原因: {result}. 已移至 'error' 文件夹.")

    # --- 4. 输出总结报告 ---
    print("\n" + "=" * 30)
    print("分类完成！")
    print(f"总共处理图像: {len(image_files)}")
    print(f"  - 白天图像: {day_count}")
    print(f"  - 夜间图像: {night_count}")
    print(f"  - 错误文件: {error_count}")
    print("=" * 30)


# --- 主程序入口 ---
if __name__ == "__main__":
    
    # --- 用户配置区 ---
    
    # 1. 设置源文件夹 (包含你所有待分类图片的文件夹)
    # Windows 示例: r"C:\Users\YourUser\Desktop\all_my_photos"
    # Linux/macOS 示例: "/home/user/pictures/mixed_collection"
    SOURCE_DIRECTORY = "/data1/datasets/SXDKY/check/confirmed/images"
    
    # 2. 设置目标文件夹 (分类后的 'day' 和 'night' 文件夹会自动创建在这里)
    # Windows 示例: r"C:\Users\YourUser\Desktop\sorted_photos"
    # Linux/macOS 示例: "/home/user/pictures/sorted_by_time"
    OUTPUT_DIRECTORY = "./classified_images"

    # 3. 调整分类阈值 (根据你的数据进行微调)
    # - DARK_PIXEL_THRESHOLD:   亮度低于此值的像素算作“暗像素”。(0-255)
    # - DARK_PERCENTAGE_THRESHOLD: 当暗像素比例超过此值时，判定为夜晚。(0.0-1.0)
    DARK_PIXEL_THRESHOLD = 10
    DARK_PERCENTAGE_THRESHOLD = 0.95
    
    # --- 执行主函数 ---
    
    # (可选) 创建一个虚拟的源文件夹用于测试
    if not os.path.exists(SOURCE_DIRECTORY):
        print(f"正在创建测试文件夹: {SOURCE_DIRECTORY}")
        os.makedirs(SOURCE_DIRECTORY)
        cv2.imwrite(os.path.join(SOURCE_DIRECTORY, 'test_day_1.jpg'), np.full((100, 100, 3), 220, dtype=np.uint8))
        cv2.imwrite(os.path.join(SOURCE_DIRECTORY, 'test_night_1.jpg'), np.full((100, 100, 3), 20, dtype=np.uint8))
        cv2.imwrite(os.path.join(SOURCE_DIRECTORY, 'test_night_with_light.png'), cv2.circle(np.full((100,100,3), 30, np.uint8), (50,50), 10, (255,255,0), -1))
        with open(os.path.join(SOURCE_DIRECTORY, 'not_an_image.txt'), 'w') as f: f.write('hello')

    sort_images_by_time_of_day(
        source_dir=SOURCE_DIRECTORY,
        output_dir=OUTPUT_DIRECTORY,
        dark_thresh=DARK_PIXEL_THRESHOLD,
        dark_percent_thresh=DARK_PERCENTAGE_THRESHOLD
    )