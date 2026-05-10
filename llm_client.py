import os
import json
import requests
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

class LLMClient:
    def __init__(self, api_key: str = None, base_url: str = None, model: str = None):
        env_key = os.getenv("DEEPSEEK_API_KEY", "")
        self.api_key = (api_key or env_key).strip()
        env_base = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
        self.base_url = (base_url or env_base).strip().rstrip("/")
        env_model = os.getenv("DEEPSEEK_MODEL", "deepseek-reasoner")
        self.model = (model or env_model).strip()

    def analyze_feedback_stream(self, prompt: str, on_thinking=None, on_thinking_end=None):
        if not self.api_key or self.api_key == "your_deepseek_api_key_here":
            yield "错误：未配置有效的 API Key。请在 .env 文件中进行配置。"
            return

        url = f"{self.base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": "你是一名资深产品经理和用户研究专家，擅长从用户反馈中提炼产品洞察。"
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "temperature": 0.3,
            "max_tokens": 4000,
            "stream": True
        }

        import time
        max_retries = 2
        for attempt in range(max_retries + 1):
            is_thinking = False
            has_started_final = False
            
            try:
                response = requests.post(url, headers=headers, json=payload, stream=True, timeout=60)
                
                # 检查 HTTP 状态码
                if response.status_code != 200:
                    error_msg = response.text
                    if response.status_code in [503, 502, 429] and attempt < max_retries:
                        yield f"⚠️ API 服务当前繁忙 (HTTP {response.status_code})，正在进行第 {attempt + 1} 次重试...\n\n"
                        time.sleep(3)
                        continue
                    else:
                        if "service_unavailable_error" in error_msg or response.status_code == 503:
                            yield "\n❌ **生成失败：DeepSeek 官方服务器当前处于过载状态 (HTTP 503 Service is too busy)。**\n\n这通常是因为：\n1. DeepSeek 官方流量过大，限制了访问。\n2. 您抓取的文本数据过长（比如同时抓取了 Reddit、App Store 和 Google Play），导致模型负载过高。\n\n**建议解决方案**：\n- 稍等一两分钟后再次点击生成。\n- 尝试清空一两个渠道的数据，只保留一个渠道（例如只测试 Google Play），以减少单次分析的文本量。\n- 如果您有备用的兼容 OpenAI 格式的 API (如硅基流动、阿里云等)，可在左侧栏切换 API Base URL。"
                        else:
                            yield f"API 请求失败 (HTTP {response.status_code}): {error_msg}"
                        return
                    
                for line in response.iter_lines():
                    if line:
                        line_str = line.decode('utf-8')
                        if line_str.startswith("data: "):
                            data_str = line_str[6:]
                            if data_str == "[DONE]":
                                break
                            try:
                                data_json = json.loads(data_str)
                                delta = data_json["choices"][0].get("delta", {})
                                
                                # 我们依然获取 reasoning，但不再将其 yield 出去
                                # 仅仅是为了消耗掉它，避免报错
                                reasoning = delta.get("reasoning_content")
                                content = delta.get("content")
                                
                                if reasoning and on_thinking:
                                    if not is_thinking:
                                        on_thinking()
                                        is_thinking = True
                                        
                                if content:
                                    if is_thinking and on_thinking_end and not has_started_final:
                                        on_thinking_end()
                                        has_started_final = True
                                    yield content
                                    
                            except json.JSONDecodeError:
                                continue
                break # 成功则跳出重试循环

            except requests.exceptions.RequestException as e:
                if attempt < max_retries:
                    yield f"⚠️ 网络请求异常，正在进行第 {attempt + 1} 次重试...\n\n"
                    time.sleep(3)
                    continue
                yield f"网络请求异常：{str(e)}"
                break
            except Exception as e:
                yield f"发生未知错误：{str(e)}"
                break
