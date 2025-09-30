import os
import subprocess
from PIL import Image
from tqdm import tqdm

def convert_mislabeled_images(image_dir):
    """
    查找并转换扩展名与实际格式不符的图像文件。
    特别是将伪装成 JPG/PNG 的 GIF 文件转换为真正的 PNG。
    """
    print(f"开始扫描目录: {image_dir}")
    files_to_check = [f for f in os.listdir(image_dir) if f.lower().endswith(('.jpg', '.jpeg', '.png'))]
    
    converted_count = 0
    
    for filename in tqdm(files_to_check, desc="Checking images"):
        filepath = os.path.join(image_dir, filename)
        
        try:
            # 使用 'file' 命令来识别文件类型，更可靠
            result = subprocess.run(['file', filepath], capture_output=True, text=True, check=True)
            file_type = result.stdout.lower()

            # 如果文件类型包含 "gif"
            if 'gif image data' in file_type:
                print(f"\n发现伪装文件: {filename} (实际为 GIF)")
                
                # 构建新的文件名（我们将把它保存为 .png）
                base_name, _ = os.path.splitext(filename)
                new_filename = f"{base_name}.png"
                new_filepath = os.path.join(image_dir, new_filename)

                # 使用Pillow库打开并转换
                with Image.open(filepath) as img:
                    # GIF可能有多帧，我们只取第一帧
                    img.seek(0)
                    # 转换为RGB以确保兼容性
                    rgb_img = img.convert('RGB')
                    rgb_img.save(new_filepath, 'PNG')
                
                print(f"  -> 已转换为: {new_filename}")
                
                # 删除旧的伪装文件
                os.remove(filepath)
                print(f"  -> 已删除旧文件: {filename}")
                
                converted_count += 1

        except (subprocess.CalledProcessError, FileNotFoundError):
            print(f"警告: 无法使用 'file' 命令检查 {filename}，已跳过。")
        except Exception as e:
            print(f"处理文件 {filename} 时发生错误: {e}")

    print(f"\n转换完成！总共转换了 {converted_count} 个文件。")

if __name__ == '__main__':
    # --- 你需要修改这里的路径 ---
    target_image_directory = '/mnt/18T/liwx/H800-Mount/DataSet/DataSet_Smoke_V2/smoke_all/images/val'
    convert_mislabeled_images(target_image_directory)
    # 如果验证集也有问题，再跑一遍
    # target_image_directory_val = '/path/to/your/val/images'
    # convert_mislabeled_images(target_image_directory_val)