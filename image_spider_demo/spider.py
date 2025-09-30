# -*- coding: utf-8 -*-
import re
import requests
import os
from time import sleep
from io import BytesIO
from PIL import Image, UnidentifiedImageError

class BaiduImageScraper:
    """
    百度图片爬虫类。
    - 按关键词下载指定数量的图片。
    - 自动处理下载失败和图片损坏的情况。
    - 自动创建文件夹保存图片。
    """
    def __init__(self, headers):
        self.headers = headers

    def get_image_urls(self, keyword, page_num):
        """从百度图片搜索结果页获取图片URL列表"""
        # 百度图片搜索URL，pn是控制翻页的关键参数，代表显示图片的起始位置
        url = f"http://image.baidu.com/search/flip?tn=baiduimage&ie=utf-8&word={keyword}&pn={page_num}"
        try:
            response = requests.get(url, headers=self.headers, timeout=15)
            response.raise_for_status()  # 如果HTTP请求返回了不成功的状态码，将引发HTTPError异常
            html = response.text
            # 正则表达式匹配高清图片URL
            image_urls = re.findall('"objURL":"(.*?)",', html, re.S)
            return image_urls
        except requests.exceptions.RequestException as e:
            print(f"获取URL列表失败: {e}")
            return []

    def download_images(self, keyword, target_num):
        """
        下载指定关键词的图片，直到达到目标数量。

        :param keyword: 搜索关键词
        :param target_num: 需要下载的图片数量
        """
        # 1. 创建保存图片的文件夹
        save_dir = self._create_save_directory(keyword)
        if not save_dir:
            return

        print(f"\n开始下载关键词 '{keyword}' 的图片，目标数量: {target_num}")
        downloaded_count = 0
        page_num = 0

        # 2. 循环下载，直到满足数量或没有更多图片
        while downloaded_count < target_num:
            # 获取一页的图片URL
            image_urls = self.get_image_urls(keyword, page_num * 60) # 每页大约60张图
            
            # 如果找不到更多图片URL，则停止该关键词的下载
            if not image_urls:
                print(f"关键词 '{keyword}' 已找不到更多图片，下载结束。")
                break

            # 3. 遍历URL并尝试下载
            for i, img_url in enumerate(image_urls):
                if downloaded_count >= target_num:
                    break  # 已达到目标数量，跳出内层循环
                
                print(f"--> 正在尝试下载第 {downloaded_count + 1} 张图片，URL: {img_url}")
                try:
                    # 请求图片内容
                    img_response = requests.get(img_url, headers=self.headers, timeout=20)
                    img_response.raise_for_status()

                    # *** 核心改进：检查图片是否损坏 ***
                    # 使用BytesIO在内存中处理二进制数据，避免先写入磁盘再读取
                    img_content = BytesIO(img_response.content)
                    try:
                        # 尝试用Pillow打开图片，如果失败则说明图片损坏或格式无效
                        Image.open(img_content).verify()
                    except (IOError, UnidentifiedImageError):
                        print(f"    [跳过] 图片已损坏或非有效图片格式。")
                        continue # 跳过当前循环，尝试下一张图片

                    # 图片有效，准备保存
                    downloaded_count += 1
                    file_path = os.path.join(save_dir, f"{keyword}_{downloaded_count}.jpg")
                    
                    with open(file_path, 'wb') as f:
                        f.write(img_response.content)
                    print(f"    [成功] 已保存至 {file_path}")
                    # sleep(0.1) # 可选：轻微延时，防止请求过于频繁

                except requests.exceptions.RequestException as e:
                    print(f"    [跳过] 下载失败，网络错误: {e}")
                except Exception as e:
                    print(f"    [跳过] 发生未知错误: {e}")

            page_num += 1 # 翻到下一页

        print(f"\n关键词 '{keyword}' 下载完成，共成功下载 {downloaded_count} 张图片。")

    def _create_save_directory(self, keyword):
        """根据关键词创建独一无二的文件夹"""
        dir_name_base = f"{keyword}_images"
        dir_name = dir_name_base
        count = 1
        while os.path.exists(dir_name):
            print(f"文件夹 '{dir_name}' 已存在，尝试创建新文件夹...")
            dir_name = f"{dir_name_base}_{count}"
            count += 1
        
        try:
            os.mkdir(dir_name)
            print(f"已创建文件夹: '{dir_name}'")
            return dir_name
        except OSError as e:
            print(f"创建文件夹失败: {e}")
            return None


if __name__ == '__main__':
    # 设置请求头，模拟浏览器访问，提高成功率
    HEADERS = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }

    # 1. 获取用户输入
    try:
        num_per_keyword = int(input("请输入每个关键词要下载的图片数量："))
        if num_per_keyword <= 0:
            raise ValueError
    except ValueError:
        print("输入无效，请输入一个正整数。")
        exit()

    # 2. 读取关键词列表
    keywords_file_path = './keywords.txt'
    if not os.path.exists(keywords_file_path):
        print(f"错误：找不到关键词文件 '{keywords_file_path}'")
        # 如果文件不存在，创建一个示例文件
        with open(keywords_file_path, 'w', encoding='utf-8') as f:
            f.write("风景\n")
            f.write("城市夜景\n")
        print("已为您创建一个示例 'keywords.txt' 文件，请填入您需要的关键词。")
        exit()

    with open(keywords_file_path, 'r', encoding='utf-8') as f:
        keywords = [line.strip() for line in f if line.strip()]

    if not keywords:
        print("关键词文件为空，请在 'keywords.txt' 中添加关键词。")
        exit()

    # 3. 开始爬取
    scraper = BaiduImageScraper(headers=HEADERS)
    for kw in keywords:
        scraper.download_images(kw, num_per_keyword)
    
    print("\n所有指定图片的爬取任务已完成！")