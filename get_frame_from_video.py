import cv2
import os

# --- 1. 配置区域 ---

# 包含视频文件的输入目录
INPUT_VIDEO_DIR = '/data1/home/lwx/work/DataSet/DataSet_smoke/video'

# 保存提取帧的输出目录 (脚本将自动创建)
OUTPUT_FRAME_DIR = '/data1/home/lwx/work/DataSet/DataSet_smoke/video/extracted_frames_1'

# 每秒要提取的帧数
FRAMES_PER_SECOND_TO_EXTRACT = 1

# --- 2. 内部设置 ---

# 定义支持的视频文件扩展名（小写）
SUPPORTED_VIDEO_FORMATS = ('.mp4', '.avi', '.mov', '.mkv', '.flv', '.wmv')

# --- 3. 主处理逻辑 ---

def extract_frames_from_videos():
    """
    遍历指定目录中的所有视频文件，按设定的速率提取帧，并保存到输出目录。
    """
    # 检查输入目录是否存在
    if not os.path.isdir(INPUT_VIDEO_DIR):
        print(f"错误: 输入目录 '{INPUT_VIDEO_DIR}' 不存在。")
        return

    # 创建输出目录
    os.makedirs(OUTPUT_FRAME_DIR, exist_ok=True)
    print(f"帧将被保存到: '{OUTPUT_FRAME_DIR}'")

    # 获取所有视频文件
    video_files = [f for f in os.listdir(INPUT_VIDEO_DIR) if f.lower().endswith(SUPPORTED_VIDEO_FORMATS)]

    if not video_files:
        print(f"在目录 '{INPUT_VIDEO_DIR}' 中没有找到支持的视频文件。")
        return

    print(f"找到 {len(video_files)} 个视频文件，开始处理...")
    print("-" * 40)
    
    # 全局帧计数器，用于生成唯一且递增的文件名
    global_frame_count = 1

    for video_file in video_files:
        video_path = os.path.join(INPUT_VIDEO_DIR, video_file)
        print(f"正在处理视频: {video_file}")

        # 使用 OpenCV 打开视频文件
        cap = cv2.VideoCapture(video_path)

        # 检查视频是否成功打开
        if not cap.isOpened():
            print(f"  -> 错误: 无法打开视频文件 {video_file}。跳过。")
            continue

        # 获取视频的原始帧率 (FPS)
        original_fps = cap.get(cv2.CAP_PROP_FPS)

        if original_fps == 0:
            print(f"  -> 警告: 无法获取视频 {video_file} 的帧率。使用默认值 30 FPS。")
            original_fps = 30 # 使用一个合理的默认值

        # 计算需要跳过的帧数
        # 如果要提取的帧数大于等于原始帧率，则每一帧都提取
        if FRAMES_PER_SECOND_TO_EXTRACT >= original_fps:
            frame_skip_interval = 1
        else:
            frame_skip_interval = round(original_fps / FRAMES_PER_SECOND_TO_EXTRACT)
        
        print(f"  -> 视频帧率: {original_fps:.2f} FPS. 每 {frame_skip_interval} 帧提取 1 帧。")

        current_frame_num = 0
        extracted_this_video = 0
        
        while True:
            # 读取一帧
            ret, frame = cap.read()

            # 如果 ret 为 False，表示视频已结束
            if not ret:
                break
            
            current_frame_num += 1

            # 判断是否是需要提取的帧
            if current_frame_num % frame_skip_interval == 0:
                # 构建输出文件名，使用0填充以保持文件顺序
                # 例如：000001.jpg, 000002.jpg, ...
                output_filename = f"{global_frame_count:06d}.jpg"
                output_path = os.path.join(OUTPUT_FRAME_DIR, output_filename)
                
                # 保存帧
                cv2.imwrite(output_path, frame)
                
                global_frame_count += 1
                extracted_this_video += 1

        # 释放视频捕获对象
        cap.release()
        print(f"  -> 处理完成。从此视频中提取了 {extracted_this_video} 帧。")
        print("-" * 40)

    print("所有视频处理完毕。")
    print(f"总共提取了 {global_frame_count - 1} 帧。")


# --- 4. 运行脚本 ---
if __name__ == '__main__':
    # 确保在运行前已安装 OpenCV: pip install opencv-python
    extract_frames_from_videos()