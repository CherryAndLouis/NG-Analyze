"""
AI_FingerPrint_UUID: 20260324-bD0yUZ9W
"""
import requests
import json
import os
def chat_fun(prompt):
    old_http_proxy = os.environ.get('HTTP_PROXY')
    old_https_proxy = os.environ.get('HTTPS_PROXY')
    proxy_vars = ["http_proxy", "https_proxy", "HTTP_PROXY", "HTTPS_PROXY"]

    # 遍历并删除每个环境变量（os.environ 是字典，pop 不存在的键不会报错）

    try:
        url = "http://10.144.41.149:4000/v1/messages"

        headers = {
            "Content-Type": "application/json"
        }

        data = {
            "model": "claude-sonnet-4-5-20250929",
            "max_tokens": 65535,
            "system": "You are a helpful assistant.",
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": prompt
                        }
                    ]
                }
            ]
        }

        try:
            response = requests.post(url, headers=headers, json=data)
            
            # 检查响应状态
            response.raise_for_status()
            
            # 解析响应
            result = response.json()
            fin = result["content"][0]["text"]
            # 🚫 注释掉调试输出，避免终端显示大量响应内容
            # print("响应成功:")
            # print(fin)
            #print(json.dumps(result, indent=2, ensure_ascii=False))
            return fin
        except requests.exceptions.RequestException as e:
            print(f"请求失败: {e}")
            if hasattr(e, 'response') and e.response is not None:
                print(f"状态码: {e.response.status_code}")
                print(f"响应内容: {e.response.text}")
                return ""
        except json.JSONDecodeError as e:
            print(f"JSON解析失败: {e}")
            print(f"原始响应: {response.text}")
            return ""
    finally:
        # 恢复原来的代理设置
        if old_http_proxy:
            os.environ['HTTP_PROXY'] = old_http_proxy
        else:
            os.environ.pop('HTTP_PROXY', None)
            
        if old_https_proxy:
            os.environ['HTTPS_PROXY'] = old_https_proxy
        else:
            os.environ.pop('HTTPS_PROXY', None)

if __name__ == "__main__":
    chat_fun("你好")

  