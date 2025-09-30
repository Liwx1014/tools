import os
import shutil
import random
import cv2
import numpy as np
from flask import Flask, render_template, Response, url_for, abort, jsonify
import argparse
import threading
import time
import xml.etree.ElementTree as ET # <--- 新增：导入XML解析库

# --- 配置区 ---
SOURCE_DIR = "/data1/datasets/SXDKY/check"
DEST_DIR = "/data1/home/lwx/work/DataSet/SX_check"
IMAGE_DIR_NAME = "images"
ANNOTATION_DIR_NAME = "annotations"

# --- 关键修改：定义标注文件扩展名 ---
ANNOTATION_EXTENSION = ".xml"

# 支持的图像格式列表
SUPPORTED_FORMATS = ('.png', '.jpg', '.jpeg', '.bmp', '.tif', '.tiff')

# --- CLASS_NAMES 字典不再是解析所必需的，因为类别名直接在XML中 ---
# 但可以保留它，以备将来用于颜色映射或其他逻辑
# CLASS_NAMES = { 'smoke': (0, 255, 0) } # 例如，可以用来定义不同类别的颜色

FONT = cv2.FONT_HERSHEY_SIMPLEX
FONT_SCALE = 0.8
BOX_COLOR = (0, 255, 0) # 默认为绿色
TEXT_COLOR = (255, 255, 255)
THICKNESS = 2
NO_ANNOTATION_TEXT = "No Annotations"
NO_ANNOTATION_COLOR = (0, 0, 255)

# --- 共享的全局状态 (无变化) ---
user_data = {}
lock = threading.Lock()

# --- 核心逻辑函数 (大部分无变化) ---

def prepare_directories():
    # ... (无变化) ...
    print("正在准备目录结构...")
    os.makedirs(os.path.join(DEST_DIR, "confirmed", IMAGE_DIR_NAME), exist_ok=True)
    os.makedirs(os.path.join(DEST_DIR, "confirmed", ANNOTATION_DIR_NAME), exist_ok=True)
    os.makedirs(os.path.join(DEST_DIR, "problem", IMAGE_DIR_NAME), exist_ok=True)
    os.makedirs(os.path.join(DEST_DIR, "problem", ANNOTATION_DIR_NAME), exist_ok=True)
    print("目录准备完毕。")


def split_data_for_users(num_users):
    # ... (无变化) ...
    source_image_path = os.path.join(SOURCE_DIR, IMAGE_DIR_NAME)
    if not os.path.exists(source_image_path):
        print(f"错误: 源图片目录 {source_image_path} 不存在!")
        return False
    print(f"正在为 {num_users} 个用户加载和拆分数据...")
    try:
        image_files = [f for f in os.listdir(source_image_path) if f.lower().endswith(SUPPORTED_FORMATS)]
    except FileNotFoundError:
        print(f"错误：找不到源目录 {source_image_path}")
        return False
    if not image_files:
        print("警告：源图片目录中没有找到任何图片。")
        return False
    random.shuffle(image_files)
    chunks = np.array_split(image_files, num_users)
    global user_data
    for i, chunk in enumerate(chunks):
        user_id = f"user{i+1}"
        user_data[user_id] = { "files_to_review": list(chunk), "confirmed_stack": [] }
        print(f"用户 {user_id} 分配到 {len(chunk)} 个文件。")
    return True


# --- 关键修改：重写 draw_annotations 函数以解析 XML ---
def draw_annotations(image_path, annotation_path):
    """在图片上绘制从 VOC XML 文件中读取的标注框"""
    try:
        image = cv2.imdecode(np.fromfile(image_path, dtype=np.uint8), cv2.IMREAD_COLOR)
    except Exception as e:
        print(f"!!! Error reading image file {image_path}: {e}")
        return None

    if image is None: 
        print(f"!!! Warning: cv2.imdecode returned None for path {image_path}.")
        return None
        
    has_annotations = False

    if os.path.exists(annotation_path):
        has_annotations = True
        try:
            tree = ET.parse(annotation_path)
            root = tree.getroot()

            for member in root.findall('object'):
                # 提取类别名称
                label = member.find('name').text
                
                # 提取边界框坐标 (已经是绝对像素值)
                bndbox = member.find('bndbox')
                # 使用 int(float(...)) 来安全地处理 '150.0' 这样的值
                x1 = int(float(bndbox.find('xmin').text))
                y1 = int(float(bndbox.find('ymin').text))
                x2 = int(float(bndbox.find('xmax').text))
                y2 = int(float(bndbox.find('ymax').text))

                # 绘制矩形框
                cv2.rectangle(image, (x1, y1), (x2, y2), BOX_COLOR, THICKNESS)
                
                # 绘制类别标签
                (lw, lh), base = cv2.getTextSize(label, FONT, FONT_SCALE, THICKNESS)
                cv2.rectangle(image, (x1, y1 - lh - base), (x1 + lw, y1), BOX_COLOR, -1)
                cv2.putText(image, label, (x1, y1 - base // 2), FONT, FONT_SCALE, TEXT_COLOR, 1)

        except ET.ParseError as e:
            print(f"!!! XML Parse Error in {annotation_path}: {e}")
            # XML文件损坏，可以考虑在图片上显示错误信息
            cv2.putText(image, "XML PARSE ERROR", (10, 60), FONT, FONT_SCALE, NO_ANNOTATION_COLOR, 2)
        except Exception as e:
            print(f"!!! Error processing XML {annotation_path}: {e}")
            has_annotations = False # 如果处理出错，当作没有标注处理

    if not has_annotations:
        (tw, th), _ = cv2.getTextSize(NO_ANNOTATION_TEXT, FONT, FONT_SCALE, 1)
        cv2.putText(image, NO_ANNOTATION_TEXT, (image.shape[1] - tw - 10, th + 10), FONT, FONT_SCALE, NO_ANNOTATION_COLOR, 2)

    _, buffer = cv2.imencode('.jpg', image)
    return buffer.tobytes()


# --- Flask App 工厂 ---
def create_app(user_id):
    app = Flask(__name__)

    @app.route('/')
    def index():
        # ... (无变化) ...
        state = user_data[user_id]
        return render_template('index.html', user_id=user_id, remaining=len(state["files_to_review"]))

    @app.route('/image')
    @app.route('/image/<path:filename>')
    def get_image(filename=None):
        state = user_data[user_id]
        with lock:
            if filename is None:
                if not state["files_to_review"]:
                    return "All done!", 200
                filename = state["files_to_review"][0]
        
        img_path = os.path.join(SOURCE_DIR, IMAGE_DIR_NAME, filename)
        
        # --- 关键修改：使用 ANNOTATION_EXTENSION 构建标注路径 ---
        base_name = os.path.splitext(filename)[0]
        ann_path = os.path.join(SOURCE_DIR, ANNOTATION_DIR_NAME, f"{base_name}{ANNOTATION_EXTENSION}")

        if not os.path.exists(img_path):
            return f"Image {filename} not found in source directory.", 404

        image_bytes = draw_annotations(img_path, ann_path)
        if image_bytes is None:
            return f"Could not process image {filename}", 500
            
        return Response(image_bytes, mimetype='image/jpeg')

    @app.route('/action/<action_type>', methods=['POST'])
    def handle_action(action_type):
        state = user_data[user_id]
        response_data = {'success': False, 'message': 'Invalid action'}

        with lock:
            if action_type == 'previous':
                if state["confirmed_stack"]:
                    filename = state["confirmed_stack"].pop()
                    state["files_to_review"].insert(0, filename)
                    
                    base_name = os.path.splitext(filename)[0]
                    # 移动图片
                    source_img_path = os.path.join(DEST_DIR, "confirmed", IMAGE_DIR_NAME, filename)
                    dest_img_path = os.path.join(SOURCE_DIR, IMAGE_DIR_NAME, filename)
                    if os.path.exists(source_img_path):
                        shutil.move(source_img_path, dest_img_path)
                    
                    # --- 关键修改：使用 ANNOTATION_EXTENSION 移动标注文件 ---
                    ann_filename = f"{base_name}{ANNOTATION_EXTENSION}"
                    source_ann_path = os.path.join(DEST_DIR, "confirmed", ANNOTATION_DIR_NAME, ann_filename)
                    dest_ann_path = os.path.join(SOURCE_DIR, ANNOTATION_DIR_NAME, ann_filename)
                    if os.path.exists(source_ann_path):
                        shutil.move(source_ann_path, dest_ann_path)
                    
                    response_data = {
                        'success': True,
                        'next_image_url': url_for('get_image', user_id=user_id, filename=filename),
                        'remaining': len(state["files_to_review"]),
                        'message': 'Moved back to review list.'
                    }
                else:
                    response_data['message'] = 'No history to go back to.'

            elif action_type in ['confirm', 'problem']:
                if not state["files_to_review"]:
                    response_data['message'] = 'No more images to review.'
                else:
                    filename = state["files_to_review"].pop(0)
                    base_name = os.path.splitext(filename)[0]
                    ann_filename = f"{base_name}{ANNOTATION_EXTENSION}" # <--

                    if action_type == 'confirm':
                        destination = "confirmed"
                        state["confirmed_stack"].append(filename)
                    else: # problem
                        destination = "problem"
                    
                    # 移动图片
                    source_img_path = os.path.join(SOURCE_DIR, IMAGE_DIR_NAME, filename)
                    dest_img_path = os.path.join(DEST_DIR, destination, IMAGE_DIR_NAME, filename)
                    if os.path.exists(source_img_path):
                        shutil.move(source_img_path, dest_img_path)
                        
                    # --- 关键修改：使用 ANNOTATION_EXTENSION 移动标注文件 ---
                    source_ann_path = os.path.join(SOURCE_DIR, ANNOTATION_DIR_NAME, ann_filename)
                    dest_ann_path = os.path.join(DEST_DIR, destination, ANNOTATION_DIR_NAME, ann_filename)
                    if os.path.exists(source_ann_path):
                        shutil.move(source_ann_path, dest_ann_path)
                    
                    next_image_url = None
                    if state["files_to_review"]:
                        next_filename = state["files_to_review"][0]
                        next_image_url = url_for('get_image', user_id=user_id, filename=next_filename)

                    response_data = {
                        'success': True,
                        'next_image_url': next_image_url,
                        'remaining': len(state["files_to_review"]),
                        'message': f'Image {action_type}ed.'
                    }
            
        return jsonify(response_data)

    # ... (路由添加部分无变化) ...
    app.add_url_rule(f'/{user_id}/', 'index', index)
    app.add_url_rule(f'/{user_id}/image', 'get_image', get_image)
    app.add_url_rule(f'/{user_id}/image/<path:filename>', 'get_image', get_image)
    app.add_url_rule(f'/{user_id}/action/<action_type>', 'handle_action', handle_action, methods=['POST'])
    
    return app

# --- 主执行程序 (无变化) ---
if __name__ == '__main__':
    # ... (无变化) ...
    parser = argparse.ArgumentParser(description="Flask Annotation Server - Multi-port runner")
    parser.add_argument('--ports', type=int, nargs='+', required=True, help='一个或多个端口号。例如: --ports 5001 5002')
    args = parser.parse_args()
    prepare_directories()
    if not split_data_for_users(num_users=len(args.ports)):
        exit(1)
    threads = []
    for i, port in enumerate(args.ports):
        user_id = f"user{i+1}"
        app_instance = create_app(user_id)
        thread_target = lambda p=port, app=app_instance: app.run(host='0.0.0.0', port=p, debug=False)
        thread = threading.Thread(target=thread_target)
        thread.daemon = True
        threads.append(thread)
    for thread in threads:
        thread.start()
    print("=" * 60)
    print("服务器已在以下地址启动:")
    for i, port in enumerate(args.ports):
        user_id = f"user{i+1}"
        print(f"  - 审核员 {user_id}: http://127.0.0.1:{port}/{user_id}/")
    print("=" * 60)
    print("按 Ctrl+C 停止所有服务。")
    try:
        while True: time.sleep(1)
    except KeyboardInterrupt:
        print("\n正在停止所有服务...")
        exit(0)