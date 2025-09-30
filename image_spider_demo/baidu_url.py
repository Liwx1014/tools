import requests
import json
import os
import uuid
import time
import random
from fake_useragent import UserAgent

def save_image(img_content, save_dir):
    """保存图片到本地"""
    if not os.path.exists(save_dir):
        os.makedirs(save_dir)
    
    file_name = f"{uuid.uuid4().hex}.jpg"
    file_path = os.path.join(save_dir, file_name)
    
    with open(file_path, 'wb') as f:
        f.write(img_content)
    print(f"已保存: {file_path}")
    return file_path

def crawl_baidu_images(keyword, start_page=0, total_pages=5, save_dir='./baidu_images'):
    """爬取百度图片（修正版）"""
    # 创建会话保持连接
    session = requests.Session()
    
    # 基础URL
    base_url = "https://image.baidu.com/search/acjson"
    
    for page in range(start_page, start_page + total_pages):
        pn = page * 30  # 每页30张
        
        # 动态生成请求参数
        params = {
            "tn": "resultjson_com",
            "logid": f"{random.randint(10**18, 10**19-1)}",  # 19位随机logid
            "ipn": "rj",
            "fp": "result",
            "word": keyword,
            "queryWord": keyword,
            "ie": "utf-8",
            "oe": "utf-8",
            "pn": pn,
            "rn": "30",
            "gsm": f"{hex(pn)[2:]}",  # 十六进制偏移量
            "t": int(time.time() * 1000)  # 当前时间戳
        }
        
        try:
            # 随机延迟（1-3秒）
            delay = random.uniform(1, 3)
            print(f"第{page+1}页，等待{delay:.1f}秒...")
            time.sleep(delay)
            
            # 发送请求
            headers = {"User-Agent": UserAgent().random}
            response = session.get(
                url=base_url,
                params=params,
                headers=headers,
                timeout=15
            )
            
            # 检查响应状态
            if response.status_code != 200:
                print(f"请求失败，状态码：{response.status_code}")
                continue
                
            # 修复JSON解析：去除前缀字符
            json_str = response.text
            if json_str.startswith('?'):
                json_str = json_str[1:]
                
            # 解析JSON数据
            try:
                data = json.loads(json_str)
                img_list = data.get('data', [])[:-1]  # 排除最后空元素
            except Exception as e:
                print(f"JSON解析失败：{str(e)}")
                continue
                
            print(f"第{page+1}页：找到{len(img_list)}张图片，开始下载...")
            
            # 下载图片
            for idx, img_info in enumerate(img_list):
                if not img_info.get('thumbURL'):
                    continue
                    
                img_url = img_info['thumbURL']
                try:
                    # 图片下载请求
                    img_resp = session.get(
                        url=img_url,
                        headers=headers,
                        timeout=10,
                        stream=True
                    )
                    
                    if img_resp.status_code == 200:
                        save_image(img_resp.content, save_dir)
                    else:
                        print(f"图片下载失败：HTTP {img_resp.status_code}")
                        
                    # 图片间随机延迟
                    time.sleep(random.uniform(0.2, 0.5))
                    
                except Exception as e:
                    print(f"图片下载出错：{str(e)}")
                
        except Exception as e:
            print(f"页面请求出错：{str(e)}")
            continue
    
    print("\n所有页面爬取完成！")

if __name__ == "__main__":
    keyword = input("请输入搜索关键词：")
    start_page = int(input("请输入开始页码（从0开始）："))
    total_pages = int(input("请输入需要爬取的页数："))
    save_dir = input("请输入保存目录（默认./baidu_images）：") or "./baidu_images"
    
    print(f"开始爬取「{keyword}」的图片...")
    crawl_baidu_images(
        keyword=keyword,
        start_page=start_page,
        total_pages=total_pages,
        save_dir=save_dir
    )