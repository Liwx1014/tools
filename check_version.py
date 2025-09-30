import torch
import tensorrt as trt
import os

# 查看PyTorch版本和CUDA支持
print("PyTorch 版本:", torch.__version__)
print("CUDA 版本:", torch.version.cuda)
print("CUDA 是否可用:", torch.cuda.is_available())
print("Torch版本:",torch.__version__)
print("TensorRT版本:",trt.__version__)
if torch.cuda.is_available():
    print("CUDA 设备数量:", torch.cuda.device_count())
    print("当前 CUDA 设备:", torch.cuda.get_device_name(0))

# 查看TensorRT版本
print("TensorRT 版本:", trt.__version__)

# 查看系统中实际安装的CUDA工具包版本
if os.path.exists("/usr/local/cuda/version.txt"):
    with open("/usr/local/cuda/version.txt", "r") as f:
        print("系统 CUDA 工具包版本:", f.read().strip())