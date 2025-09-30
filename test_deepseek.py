
# test_deepseek.py
import os
from openai import OpenAI

# --- 使用和你服务器中完全一样的硬编码Key和URL ---
TEST_API_KEY = "sk-b7edb87e92cb40f695c354fe83547ade"
TEST_BASE_URL = "https://api.deepseek.com"

print("--- 正在尝试连接DeepSeek API... ---")
print(f"使用 Key: {TEST_API_KEY[:7]}...{TEST_API_KEY[-4:]}") # 打印部分Key以供确认

try:
    # 初始化客户端
    client = OpenAI(
        api_key=TEST_API_KEY,
        base_url=TEST_BASE_URL,
    )

    # 发起一个简单的、非流式的请求
    response = client.chat.completions.create(
        model="deepseek-chat",
        messages=[
            {"role": "user", "content": "Hello, this is a test."},
        ],
        stream=False, # 使用非流式进行测试，错误会更明确
    )

    # 如果成功，打印结果
    print("\n✅ 连接成功! DeepSeek返回了消息:")
    print(response.choices[0].message.content)

except Exception as e:
    # 如果失败，打印详细的错误信息
    print(f"\n❌ 连接失败! 发生了错误:")
    print(e)