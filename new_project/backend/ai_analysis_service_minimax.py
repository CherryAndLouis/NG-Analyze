"""
AI分析服务 MiniMax版本 - 使用MiniMax API替代智谱API

基于 ai_analysis_service_v2.py 修改：
- API Endpoint: https://api.minimaxi.com/v1/chat/completions
- 模型: MiniMax-M2.7
"""

import os
import subprocess
import requests
import json
import logging
import re
from typing import Dict, List, Optional
from datetime import datetime, timedelta
from sqlalchemy import desc

logger = logging.getLogger(__name__)


class AIAnalysisServiceMiniMax:
    """AI分析服务 MiniMax版本"""
    
    def __init__(self, api_key: str = None, use_training: bool = True):
        """
        初始化MiniMax AI分析服务
        
        Args:
            api_key: MiniMax API密钥
            use_training: 是否使用训练数据
        """

        self.api_url = "https://api.minimaxi.com/v1/chat/completions"
        # MiniMax API Key
        self.api_key = api_key or "sk-cp-CB1tyEuvRjAn3eYeKqUQcqUGkG-fGdlfthzD68Jv7QfJmDdaKwILXa9pluWTNLf28uultujdP0y4ThuSAJyotLWxI5-QiQJ1IA61ifgWFrYhuRSJavEa32c"
        self.model = "MiniMax-M2.7"
        self.use_training = use_training
        self.all_skills = self._load_all_skills()
        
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
            'script_issue_strict_match': '脚本问题-严格连续字符串匹配',
            'script_issue_string_mismatch': '问题脚本-字符串不匹配',
            'checkcommand_failed': '命令检查失败',
            'unknown': '未知错误'
        }
    
    def _load_all_skills(self) -> str:
        """
        加载skills目录下所有skill文件内容
        
        Returns:
            str: 所有skill文件内容拼接
        """
        skills_dir = os.path.join(os.path.dirname(__file__), 'skills')
        
        if not os.path.exists(skills_dir):
            logger.warning(f"Skills目录不存在: {skills_dir}")
            return ""
        
        try:
            all_content = []
            skill_files = []
            
            # 获取所有.md文件
            for root, dirs, files in os.walk(skills_dir):
                for file in files:
                    if file.endswith('.md'):
                        file_path = os.path.join(root, file)
                        skill_files.append(file_path)
            
            # 按文件名排序，保证加载顺序一致
            skill_files.sort()
            
            for skill_path in skill_files:
                try:
                    with open(skill_path, 'r', encoding='utf-8') as f:
                        content = f.read()
                        skill_name = os.path.basename(skill_path)
                        all_content.append(f"=== Skill: {skill_name} ===\n{content}\n")
                        logger.info(f"加载Skill: {skill_name} ({len(content)} 字符)")
                except Exception as e:
                    logger.error(f"加载Skill文件失败: {skill_path}, 错误: {e}")
            
            result = "\n\n".join(all_content)
            logger.info(f"共加载 {len(skill_files)} 个Skill文件，总计 {len(result)} 字符")
            return result
            
        except Exception as e:
            logger.error(f"加载Skills目录失败: {e}")
            return ""
    
    def get_category_name(self, category: str) -> str:
        """获取分类的中文名称"""
        if not category:
            return '未知'
        return self.failure_categories.get(category, category)


    def _get_svn_command(self) -> str:
        """获取SVN命令路径"""
        import subprocess
        possible_paths = [
            r"C:\Program Files\TortoiseSVN\bin\svn.exe",
            r"C:\Program Files (x86)\TortoiseSVN\bin\svn.exe",
        ]
        for path in possible_paths:
            if os.path.exists(path):
                return path
        try:
            subprocess.run(['svn', '--version'], capture_output=True, timeout=5)
            return 'svn'
        except (FileNotFoundError, subprocess.TimeoutExpired):
            return 'svn'

    def read_script_content(self, script_path: str = None, script_name: str = None) -> str:
        """读取脚本内容"""
        if not script_path and not script_name:
            return ""
        if script_path:
            try:
                if script_path.startswith('http://') or script_path.startswith('https://'):
                    # 使用svn cat获取脚本内容
                    svn_cmd = self._get_svn_command()
                    try:
                        result = subprocess.run(
                            [svn_cmd, 'cat', script_path],
                            capture_output=True,
                            timeout=30
                        )
                        if result.returncode == 0:
                            try:
                                return result.stdout.decode('utf-8')
                            except UnicodeDecodeError:
                                try:
                                    return result.stdout.decode('gbk')
                                except UnicodeDecodeError:
                                    return result.stdout.decode('utf-8', errors='ignore')
                        else:
                            logger.warning("SVN读取失败: " + result.stderr.decode('utf-8', errors='ignore'))
                    except Exception as e:
                        logger.warning("SVN命令执行失败: " + str(e))
                else:
                    if os.path.exists(script_path):
                        with open(script_path, 'r', encoding='utf-8', errors='ignore') as f:
                            return f.read()
            except Exception as e:
                logger.warning(f"读取脚本内容失败: {script_path}, {e}")
            return ""
        return ""

    def analyze_failure(self, script_name: str, error_message: str = None, 
                       log_content: str = None, script_content: str = None) -> Dict:
        """
        分析脚本失败原因（MiniMax版本）
        
        Args:
            script_name: 脚本名称
            error_message: 错误信息（简要错误描述）
            log_content: 日志内容（完整执行日志）
            script_content: 脚本源代码内容
        
        Returns:
            Dict: 分析结果
        """

        try:
            script_name = str(script_name) if script_name else '未知脚本'
            error_message = str(error_message) if error_message and error_message != 'None' else None
            log_content = str(log_content) if log_content and log_content != 'None' else None
            script_content = str(script_content) if script_content and script_content != 'None' else None
            
            logger.info(f"开始MiniMax分析: {script_name}")
            if error_message:
                logger.info(f"  包含错误信息: {len(error_message)} 字符")
            if script_content:
                logger.info(f"  包含脚本内容: {len(script_content)} 字符")
            if log_content:
                logger.info(f"  包含日志内容: {len(log_content)} 字符")
            
            # 构建增强提示词
            prompt = self._build_enhanced_prompt(
                script_name, 
                error_message,
                log_content,
                [],  # similar_cases
                script_content
            )
            
            # 调用MiniMax API（带重试机制）
            max_retries = 3
            for attempt in range(max_retries):
                response = self._call_minimax_api(prompt)
                
                if response:
                    result = self._parse_ai_response(response)
                    
                    # 如果解析成功或不是思考过程导致的失败，直接返回
                    if result.get('success', False):
                        return result
                    
                    # 如果是思考过程导致的失败，重试一次
                    logger.warning(f"MiniMax解析失败，尝试重试 {attempt + 1}/{max_retries}: {script_name}")
                else:
                    logger.warning(f"MiniMax API返回空，尝试重试 {attempt + 1}/{max_retries}: {script_name}")
                
                # 休息一下再重试
                if attempt < max_retries - 1:
                    import time
                    time.sleep(1)
            
            return self._get_default_result()
                
        except Exception as e:
            logger.error(f"MiniMax分析失败: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return self._get_default_result()
    
    def _build_enhanced_prompt(self, script_name: str, error_message: str = None, 
                              log_content: str = None, similar_cases: List[Dict] = None,
                              script_content: str = None) -> str:
        """构建增强的提示词"""
        
        # 使用所有Skill文档作为基础提示词
        if self.all_skills:
            prompt = self.all_skills + "\n\n" + "=" * 80 + "\n\n"

        else:
            prompt = "你是一个测试脚本失败分析专家。\n\n"
        

        # 添加脚本名称
        prompt += f"脚本名称: {script_name}\n\n"


        # 如果有脚本源码（TCL脚本），先添加脚本内容
        if script_content and isinstance(script_content, str) and len(script_content.strip()) > 0:
            max_script_len = 50000  # 50K
            script_text = script_content
            if len(script_text) > max_script_len:
                script_text = script_text[:max_script_len] + "\n... (脚本内容过长，已截断)"
            prompt += f"""[SCRIPT_CODE_START]
{script_text}
[SCRIPT_CODE_END]

"""

        # 添加Script Execution Log（主要分析依据）
        if log_content and isinstance(log_content, str) and len(log_content.strip()) > 0:
            cleaned_log = self._decode_log_content(log_content)
            max_log_len = 80000
            if len(cleaned_log) > max_log_len:
                cleaned_log = cleaned_log[:max_log_len] + "\n... (日志过长，已截断)"
            prompt += f"""[SCRIPT_LOG_START]
{cleaned_log}
[SCRIPT_LOG_END]

"""
        else:
            prompt += """[SCRIPT_LOG_START]
无日志内容
[SCRIPT_LOG_END]

"""
        

        # 添加分析要求
        prompt += """请分析上述测试脚本执行失败的原因，并提供：
1. 失败分类（category）
2. 失败原因（reason）
3. 修复建议（suggestion）

重要要求（必须严格遵守）：
1. **禁止输出任何思考过程、推理步骤、解释说明**
2. **只输出纯JSON格式结果，不要任何额外文字**
3. **reason和suggestion字段必须使用<reason>和<suggestion>标签包裹**
4. **category只能是以下值之一：environment、framework、script、software**
5. **reason和suggestion内容要简洁明了，直接说明问题和修复方案**

请严格按照以下格式返回（只返回JSON，不要输出任何其他内容）：
{"category":"分类名称","reason":"<reason>失败原因描述</reason>","suggestion":"<suggestion>修复建议</suggestion>"}
"""
        
        return prompt
    
    def _decode_log_content(self, log_content: str) -> str:
        """解码日志内容（处理base64等编码）"""

        if not log_content:
            return ""
        
        # 如果包含base64标记，尝试解码
        if log_content.startswith('data:') or 'base64,' in log_content[:100]:
            try:
                import base64
                if 'base64,' in log_content:
                    encoded = log_content.split('base64,')[1].split(',')[0]
                    decoded = base64.b64decode(encoded).decode('utf-8', errors='ignore')
                    return decoded

            except:
                pass
        
        return log_content
    
    def _call_minimax_api(self, prompt: str) -> Optional[str]:
        """调用MiniMax AI API（带重试机制）"""

        headers = {

            'Content-Type': 'application/json',
            'Authorization': f'Bearer {self.api_key}'
        }
        

        payload = {
            'model': self.model,
            'messages': [{'role': 'user', 'content': prompt}],
            'temperature': 0.2
        }
        

        max_retries = 3
        for attempt in range(max_retries):
            try:
                logger.info(f"调用MiniMax API, Prompt长度: {len(prompt)}, 尝试: {attempt + 1}/{max_retries}")
                

                response = requests.post(
                    self.api_url,
                    headers=headers,
                    json=payload,
                    timeout=300  # 5分钟超时
                )
                

                if response.status_code == 200:
                    result = response.json()
                    if 'choices' in result and len(result['choices']) > 0:
                        content = result['choices'][0].get('message', {}).get('content', '')
                        return content

                elif response.status_code == 429:
                    wait_time = 5 * (attempt + 1)
                    logger.warning(f"API速率限制(429)，等待 {wait_time} 秒后重试...")
                    import time
                    time.sleep(wait_time)
                    continue

                elif response.status_code == 400:
                    logger.error(f"MiniMax API参数错误: {response.text}")
                    return None

                else:
                    logger.error(f"MiniMax API调用失败: {response.status_code} - {response.text}")
                    return None
                    
            except requests.exceptions.Timeout:
                logger.error(f"MiniMax API超时")
                if attempt < max_retries - 1:
                    import time
                    time.sleep(5)
                    continue
                return None

            except Exception as e:
                logger.error(f"MiniMax API调用异常: {e}")
                if attempt < max_retries - 1:
                    import time
                    time.sleep(5)
                    continue
                return None
        
        return None
    
    def _parse_ai_response(self, response: str) -> Dict:
        """解析AI响应"""

        try:
            # 清理响应中的非法控制字符
            cleaned_response = self._clean_invalid_chars(response)
            
            # 检查是否是think/思考过程（包含说明性文字）
            # 如果响应以"think"、"让我分析"、"首先"、"根据"等开头，说明是思考过程
            think_indicators = ['think', '让我分析', '首先', '根据错误信息', '根据日志', '分析如下', '以下是']
            response_stripped = cleaned_response.strip().lower()
            is_think_response = any(response_stripped.startswith(indicator) for indicator in think_indicators)
            
            # 如果是思考过程，尝试从内容中提取JSON部分
            if is_think_response:
                # 尝试查找JSON部分
                first_brace = cleaned_response.find('{')
                last_brace = cleaned_response.rfind('}')
                
                if first_brace != -1 and last_brace != -1 and last_brace > first_brace:
                    json_candidate = cleaned_response[first_brace:last_brace + 1]
                    try:
                        result = json.loads(json_candidate)
                        if isinstance(result, dict) and 'category' in result:
                            logger.info("从think内容中提取到有效JSON")
                            # 从标记中提取reason和suggestion
                            reason_raw = result.get('reason', '')
                            suggestion_raw = result.get('suggestion', '')
                            reason = re.search(r'<reason>(.*?)</reason>', str(reason_raw), re.DOTALL)
                            reason = reason.group(1).strip() if reason else str(reason_raw).strip()
                            suggestion = re.search(r'<suggestion>(.*?)</suggestion>', str(suggestion_raw), re.DOTALL)
                            suggestion = suggestion.group(1).strip() if suggestion else str(suggestion_raw).strip()
                            return {
                                'success': True,
                                'category': result.get('category', 'unknown'),
                                'reason': reason,
                                'suggestion': suggestion,
                                'confidence': 0.90,
                                'ai_response': cleaned_response
                            }
                    except json.JSONDecodeError:
                        pass
                
                # 如果找不到有效JSON，说明是纯思考过程，返回空结果让其重新分析
                logger.warning("AI返回了思考过程内容，未找到有效JSON")
                return self._get_default_result()
            
            # 正常流程：尝试提取JSON块
            first_brace = cleaned_response.find('{')
            last_brace = cleaned_response.rfind('}')

            if first_brace != -1 and last_brace != -1 and last_brace > first_brace:
                json_candidate = cleaned_response[first_brace:last_brace + 1]
                try:
                    result = json.loads(json_candidate)
                    if isinstance(result, dict) and 'category' in result:
                        # 从标记中提取reason和suggestion
                        reason_raw = result.get('reason', '')
                        suggestion_raw = result.get('suggestion', '')
                        reason = re.search(r'<reason>(.*?)</reason>', str(reason_raw), re.DOTALL)
                        reason = reason.group(1).strip() if reason else str(reason_raw).strip()
                        suggestion = re.search(r'<suggestion>(.*?)</suggestion>', str(suggestion_raw), re.DOTALL)
                        suggestion = suggestion.group(1).strip() if suggestion else str(suggestion_raw).strip()
                        return {
                            'success': True,
                            'category': result.get('category', 'unknown'),
                            'reason': reason,
                            'suggestion': suggestion,
                            'confidence': 0.90,
                            'ai_response': cleaned_response
                        }
                except json.JSONDecodeError:
                    pass

            # 如果都不是有效JSON，尝试关键词匹配
            response_lower = cleaned_response.lower()
            category = 'unknown'
            

            if any(k in response_lower for k in ['checkcommand', '命令检查', '检查失败']):
                category = 'checkcommand_failed'

            elif any(k in response_lower for k in ['assertion', '断言']):
                category = 'assertion_error'

            elif any(k in response_lower for k in ['timeout', '超时']):
                category = 'timeout'

            elif any(k in response_lower for k in ['connection', '连接']):
                category = 'connection_error'

            elif any(k in response_lower for k in ['environment', '环境']):
                category = 'environment_error'
            

            return {
                'success': True,
                'category': category,
                'reason': cleaned_response[:500],
                'suggestion': '请参考AI分析结果',
                'confidence': 0.90,
                'ai_response': cleaned_response
            }
            

        except Exception as e:
            logger.error(f"解析AI响应失败: {e}")
            return self._get_default_result()
    
    def _clean_invalid_chars(self, text: str) -> str:
        """清理JSON中的非法控制字符"""
        if not text:
            return text
        text = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]', '', text)
        # 清理AI思考标签（think tags）
        text = re.sub(r'</?think[^>]*>', '', text, flags=re.IGNORECASE)
        return text
    
    def _get_default_result(self) -> Dict:
        """返回默认结果"""

        return {
            'success': False,
            'category': 'unknown',
            'reason': 'AI分析失败',
            'suggestion': '请手动分析',
            'confidence': 0.0,
            'ai_response': ''
        }
