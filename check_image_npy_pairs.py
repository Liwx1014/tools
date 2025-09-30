
import os
import shutil

def check_image_npy_pairs():
    # 获取当前目录
    current_dir = "/mnt/18T/liwx/H800-Mount/DataSet/DataSet_Smoke_V2/smoke_0714/images/val/"
    
    # 创建存放不匹配文件的目录
    mismatch_dir = os.path.join(os.getcwd(), "mismatched_files")
    os.makedirs(mismatch_dir, exist_ok=True)
    
    # 收集所有图像文件和npy文件
    image_exts = ('.jpg', '.jpeg', '.png')
    images = [f for f in os.listdir(current_dir) 
             if f.lower().endswith(image_exts)]
    npy_files = [f for f in os.listdir(current_dir) 
                if f.endswith('.npy')]
    
    # 提取文件名(不带扩展名)
    image_names = {os.path.splitext(f)[0] for f in images}
    npy_names = {os.path.splitext(f)[0] for f in npy_files}
    
    # 找出不匹配的文件
    missing_npy = image_names - npy_names
    missing_images = npy_names - image_names
    
    # 移动不匹配的文件
    for name in missing_npy:
        for ext in image_exts:
            f = name + ext
            print(f"正在移动不匹配文件: {f}")
            if os.path.exists(f):
                shutil.move(f, os.path.join(mismatch_dir, f))
    
    for name in missing_images:
        f = name + '.npy'
        if os.path.exists(f):
            shutil.move(f, os.path.join(mismatch_dir, f))
    
    # 输出结果
    print(f"检查完成，共发现:")
    print(f"- {len(missing_npy)}个图像没有对应的.npy文件")
    print(f"- {len(missing_images)}个.npy文件没有对应的图像")
    print(f"不匹配的文件已移动到: {mismatch_dir}")

if __name__ == "__main__":
    check_image_npy_pairs()
