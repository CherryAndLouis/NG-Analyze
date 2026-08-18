"""
AI分析服务 - 使用智谱AI分析失败脚本

功能：
1. 调用智谱AI API分析脚本失败原因
2. 自动打标签分类
3. 存储分析结果
"""
import requests
import json
import logging
from typing import Dict, List, Optional
from datetime import datetime

logger = logging.getLogger(__name__)

class AIAnalysisService:
    """AI分析服务"""
    
    def __init__(self, api_key: str = None):
        """
        初始化AI分析服务
        
        Args:
            api_key: 智谱AI API密钥
        """
        # 使用智谱AI的标准endpoint
        self.api_url = "https://open.bigmodel.cn/api/paas/v4/chat/completions"
        self.api_key = api_key or "30dfc7b294494bc28b4297bc12f2e6f1.CFPhWWAII6qV9XEY"
        self.model = "glm-5"  # 使用glm-4模型
        
        # 失败原因标签映射
        self.failure_categories = {
            'assertion_error': '断言失败',
            'timeout': '超时',
            'connection_error': '连接错误',
            'environment_error': '环境问题',
            'data_error': '数据问题',
            'script_error': '脚本错误',
            'configuration_error': '配置错误',
            'resource_error': '资源不足',
            'unknown': '未知错误'
        }
    
    def analyze_failure(self, script_name: str, error_message: str, log_content: str = None) -> Dict:
        """
        分析脚本失败原因
        
        Args:
            script_name: 脚本名称
            error_message: 错误信息
            log_content: 日志内容（可选）
        
        Returns:
            分析结果字典，包含：
            - category: 失败类别
            - reason: 失败原因描述
            - suggestion: 修复建议
            - confidence: 置信度（0-1）
        """
        try:
            # 确保所有参数都是字符串
            script_name = str(script_name) if script_name else '未知脚本'
            error_message = str(error_message) if error_message else '无错误信息'
            log_content = str(log_content) if log_content and log_content != 'None' else None
            
            print(f"\n{'='*80}")
            print(f"开始AI分析")
            print(f"脚本名称: {script_name}")
            print(f"错误信息长度: {len(error_message)}")
            print(f"日志内容长度: {len(log_content) if log_content else 0}")
            print(f"{'='*80}\n")
            
            logger.info(f"开始分析脚本: {script_name}")
            logger.info(f"错误信息长度: {len(error_message)}")
            logger.info(f"日志内容长度: {len(log_content) if log_content else 0}")
            
            # 构建提示词
            prompt = self._build_prompt(script_name, error_message, log_content)
            
            logger.info(f"提示词长度: {len(prompt)}")
            
            # 调用AI API
            response = self._call_ai_api(prompt)
            
            if response:
                # 解析AI返回结果
                result = self._parse_ai_response(response)
                return result
            else:
                return self._get_default_result()
                
        except Exception as e:
            logger.error(f"AI分析失败: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return self._get_default_result()
    
    def _build_prompt(self, script_name: str, error_message: str, log_content: str = None) -> str:
        """构建AI分析提示词"""
        import re
        import base64
        
        # 确保所有字符串都是有效的
        script_name = str(script_name) if script_name else '未知脚本'
        error_message = str(error_message) if error_message else '无错误信息'
        
        prompt = f"""你是一个测试脚本失败分析专家。请分析以下测试脚本的失败原因，并给出分类和建议。

脚本名称: {script_name}

错误信息:
{error_message}
"""
        
        # 检查日志内容是否有效
        use_log = True  # 启用日志
        
        if use_log and log_content and isinstance(log_content, str) and len(log_content.strip()) > 0:
            # 解码日志中的base64编码内容
            def decode_base64_content(match):
                """解码base64编码的内容"""
                field_type = match.group(1)  # HTML, CMD, JSON, LINK
                encoded_str = match.group(2)  # base64编码的字符串
                try:
                    # 解码base64
                    decoded = base64.b64decode(encoded_str).decode('utf-8', errors='ignore')
                    return f"[{field_type}: {decoded}]"
                except Exception as e:
                    return f"[{field_type}解码失败]"
            
            # 匹配并解码 _HTML:b'...', _CMD:b'...', _JSON:b'...', _LINK:[...] 格式
            # 先处理 _LINK:[...] 格式（不是base64）
            cleaned_log = re.sub(r'_LINK:\[([^\]]+)\]', r'[LINK: \1]', log_content)
            # 再处理 _HTML:b'...', _CMD:b'...', _JSON:b'...' 格式（base64编码）
            cleaned_log = re.sub(
                r'_(HTML|CMD|JSON):b?[\'"]([^\'"]+)[\'"]',
                decode_base64_content,
                cleaned_log
            )
            
            # 使用完整日志，不限制长度
            prompt += f"""
日志内容（已解码base64）:
{cleaned_log}
"""
        else:
            prompt += """
日志内容: 无可用日志
"""
        
        prompt += """
请按照以下格式返回JSON结果：
{
    "category": "失败类别（从以下选择一个）: assertion_error, timeout, connection_error, environment_error, data_error, script_error, configuration_error, resource_error, unknown",
    "reason": "失败原因的详细描述（50字以内）",
    "suggestion": "修复建议（100字以内）",
    "confidence": "置信度（0.0-1.0之间的数字）"
}

注意：
1. category必须从给定的类别中选择
2. reason要简洁明了，直接指出问题
3. suggestion要具体可操作
4. confidence表示分析的可信度
"""
        return prompt
    
    def _call_ai_api(self, prompt: str) -> Optional[str]:
        """调用智谱AI API"""
        headers = {
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {self.api_key}'
        }
        
        payload = {
            'model': self.model,
            'messages': [
                {
                    'role': 'user',
                    'content': prompt
                }
            ],
            'temperature': 0.2
        }
        
        try:
            print("=" * 80)
            print("调用智谱AI API")
            print(f"API URL: {self.api_url}")
            print(f"Model: {self.model}")
            print(f"Prompt长度: {len(prompt)} 字符")
            print("-" * 80)
            print("完整Payload:")
            print(json.dumps(payload, ensure_ascii=False, indent=2))
            print("=" * 80)
            
            logger.info(f"调用智谱AI API, Prompt长度: {len(prompt)}")
            
            response = requests.post(
                self.api_url,
                headers=headers,
                json=payload
            )
            
            print(f"AI API响应状态码: {response.status_code}")
            logger.info(f"AI API响应状态码: {response.status_code}")
            
            if response.status_code == 200:
                result = response.json()
                print("AI API调用成功")
                logger.info(f"AI API调用成功")
                logger.debug(f"响应内容: {json.dumps(result, ensure_ascii=False)[:500]}...")
                
                # 智谱AI标准格式: {"choices": [{"message": {"content": "..."}}]}
                if 'choices' in result and len(result['choices']) > 0:
                    content = result['choices'][0].get('message', {}).get('content', '')
                    logger.info(f"提取到AI响应内容，长度: {len(content)}")
                    return content
                else:
                    logger.error(f"AI返回格式异常: {result}")
                    return None
            else:
                logger.error(f"AI API调用失败: {response.status_code}")
                logger.error(f"响应内容: {response.text}")
                return None
                
        except requests.exceptions.Timeout:
            logger.error(f"调用AI API超时")
            return None
        except requests.exceptions.RequestException as e:
            logger.error(f"调用AI API网络异常: {e}")
            return None
        except Exception as e:
            logger.error(f"调用AI API异常: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return None
    
    def _parse_ai_response(self, response: str) -> Dict:
        """解析AI返回的结果"""
        try:
            # 尝试提取JSON部分
            # AI可能返回带有解释的文本，需要提取JSON部分
            start_idx = response.find('{')
            end_idx = response.rfind('}') + 1
            
            if start_idx >= 0 and end_idx > start_idx:
                json_str = response[start_idx:end_idx]
                result = json.loads(json_str)
                
                # 验证必需字段
                if 'category' in result and 'reason' in result:
                    # 确保category是有效的
                    if result['category'] not in self.failure_categories:
                        result['category'] = 'unknown'
                    
                    # 设置默认值
                    result.setdefault('suggestion', '请检查日志详情')
                    result.setdefault('confidence', 0.7)
                    
                    return result
            
            # 如果解析失败，返回默认结果
            logger.warning(f"无法解析AI响应: {response}")
            return self._get_default_result()
            
        except Exception as e:
            logger.error(f"解析AI响应失败: {e}")
            return self._get_default_result()
    
    def _get_default_result(self) -> Dict:
        """获取默认分析结果"""
        return {
            'category': 'unknown',
            'reason': 'AI分析失败，请手动查看日志',
            'suggestion': '请检查错误信息和日志详情',
            'confidence': 0.0
        }
    
    def batch_analyze(self, scripts: List[Dict]) -> List[Dict]:
        """
        批量分析脚本
        
        Args:
            scripts: 脚本列表，每个包含 script_name, error_message, log_content
        
        Returns:
            分析结果列表
        """
        results = []
        
        for i, script in enumerate(scripts):
            logger.info(f"分析脚本 {i+1}/{len(scripts)}: {script.get('script_name')}")
            
            result = self.analyze_failure(
                script.get('script_name', ''),
                script.get('error_message', ''),
                script.get('log_content')
            )
            
            result['script_id'] = script.get('script_id')
            result['script_name'] = script.get('script_name')
            results.append(result)
        
        return results
    
    def get_category_name(self, category: str) -> str:
        """获取类别的中文名称"""
        return self.failure_categories.get(category, '未知')


# 创建全局实例
ai_service = AIAnalysisService()


# ==================== 启用训练Skill系统 ====================
# 导入V2版本（支持知识库匹配和Few-shot学习）
try:
    from ai_analysis_service_v2 import AIAnalysisServiceV2
    # 使用V2版本替换默认实例
    ai_service = AIAnalysisServiceV2(use_training=True)
    print("[OK] AI训练Skill系统已启用（V2版本）")
    print("  - 知识库匹配：启用")
    print("  - Few-shot学习：启用")
    print("  - 用户反馈：启用")
except ImportError as e:
    print(f"[WARNING] 无法加载AI训练Skill系统，使用基础版本: {e}")
    # 保持使用V1版本
    pass
