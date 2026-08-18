"""
AI分析服务 V2 - 支持训练和持续学习

新功能：
1. Few-shot学习：使用历史案例改进分析
2. 知识库匹配：优先使用已知模式
3. 反馈机制：学习用户纠正
4. 持续优化：定期更新提示词
"""
import os

import requests
import json
import logging
import re
import base64
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
from sqlalchemy import desc

logger = logging.getLogger(__name__)

class AIAnalysisServiceV2:
    """AI分析服务 V2 - 支持训练"""
    
    def __init__(self, api_key: str = None, use_training: bool = True):
        """
        初始化AI分析服务
        
        Args:
            api_key: 智谱AI API密钥
            use_training: 是否使用训练数据
        """
        self.api_url = "https://open.bigmodel.cn/api/paas/v4/chat/completions"
        self.api_key = api_key or "f42a1a11b3bf40ee8524e74f7128c531.RosQvkwflutOSk4z"
        self.model = "glm-5"
        self.use_training = use_training
        self.skill_content = self._load_skill_from_md()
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
        
    def _load_skill_from_md(self) -> str:
        """从MD文件加载Skill内容"""
        try:
            skill_path = os.path.join(os.path.dirname(__file__), 'skills', 'script_failure_analysis.md')
            if os.path.exists(skill_path):
                with open(skill_path, 'r', encoding='utf-8') as f:
                    return f.read()
            else:
                logger.warning(f"Skill文件不存在: {skill_path}")
                return None
        except Exception as e:
            logger.error(f"加载Skill文件失败: {e}")
            return None
    
    def analyze_failure(self, script_name: str, error_message: str = None, log_content: str = None, script_content: str = None) -> Dict:
        """
        分析脚本失败原因（增强版）
        
        流程：
        1. 尝试知识库匹配
        2. 获取相似案例（Few-shot）
        3. 调用AI分析
        4. 返回结果
        
        Args:
            script_name: 脚本名称
            error_message: 错误信息（简要错误描述）
            log_content: 日志内容（完整执行日志）
            script_content: 脚本源代码内容
        """
        try:
            script_name = str(script_name) if script_name else '未知脚本'
            # 同时使用error_message和log_content
            error_message = str(error_message) if error_message and error_message != 'None' else None
            log_content = str(log_content) if log_content and log_content != 'None' else None
            script_content = str(script_content) if script_content and script_content != 'None' else None
            
            logger.info(f"开始增强分析: {script_name}")
            if error_message:
                logger.info(f"  包含错误信息: {len(error_message)} 字符")
            if script_content:
                logger.info(f"  包含脚本内容: {len(script_content)} 字符")
            if log_content:
                logger.info(f"  包含日志内容: {len(log_content)} 字符")
            
            # 步骤1: 尝试知识库匹配（使用error_message和log_content）
            combined_text = f"{error_message or ''}\n{log_content or ''}"
            if self.use_training and combined_text.strip():
                try:
                    kb_result = self._match_knowledge_base(combined_text, log_content)
                    if kb_result and kb_result.get('confidence', 0) > 0.9:
                        logger.info(f"知识库匹配成功: {kb_result['category']}")
                        return kb_result
                except Exception as e:
                    logger.warning(f"知识库匹配跳过: {e}")
            
            # 步骤2: 获取相似案例（使用脚本名称）
            similar_cases = []
            if self.use_training:
                try:
                    similar_cases = self._get_similar_cases(script_name, combined_text, limit=3)
                    logger.info(f"找到 {len(similar_cases)} 个相似案例")
                except Exception as e:
                    logger.warning(f"相似案例获取跳过: {e}")
            
            # 步骤3: 构建增强提示词（使用error_message和log_content）
            prompt = self._build_enhanced_prompt(
                script_name, 
                error_message,  # 传递error_message
                log_content,
                similar_cases,
                script_content
            )
            
            # 步骤4: 调用AI API
            response = self._call_ai_api(prompt)
            
            if response:
                result = self._parse_ai_response(response)
                return result
            else:
                return self._get_default_result()
                
        except Exception as e:
            logger.error(f"AI分析失败: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return self._get_default_result()
    
    def _match_knowledge_base(self, error_message: str, log_content: str = None) -> Optional[Dict]:
        """匹配知识库规则（支持语义匹配）"""
        try:
            from models import AIKnowledgeBase, db
            
            # 查询活跃的知识库规则，按优先级排序
            rules = AIKnowledgeBase.query.filter_by(
                is_active=True
            ).order_by(desc(AIKnowledgeBase.priority)).all()
            
            if not rules:
                return None
            
            combined_text = f"{error_message}\n{log_content if log_content else ''}"
            
            # 分离语义规则和传统规则
            semantic_rules = [r for r in rules if r.rule_type == 'semantic']
            traditional_rules = [r for r in rules if r.rule_type in ['keyword', 'pattern']]
            
            # 优先尝试传统规则（快速匹配）
            for rule in traditional_rules:
                if rule.rule_type == 'keyword':
                    # 关键词匹配
                    keywords = rule.pattern.split(',') if rule.pattern else []
                    if any(kw.strip() in combined_text for kw in keywords):
                        # 更新统计
                        rule.match_count += 1
                        rule.last_used = datetime.now()
                        db.session.commit()
                        
                        return {
                            'category': rule.category,
                            'reason': rule.description or '匹配知识库规则',
                            'suggestion': rule.example_output or '请参考历史案例',
                            'confidence': rule.confidence,
                            'source': 'knowledge_base'
                        }
                
                elif rule.rule_type == 'pattern':
                    # 正则匹配
                    try:
                        if rule.pattern and re.search(rule.pattern, combined_text, re.IGNORECASE):
                            rule.match_count += 1
                            rule.last_used = datetime.now()
                            db.session.commit()
                            
                            return {
                                'category': rule.category,
                                'reason': rule.description or '匹配知识库规则',
                                'suggestion': rule.example_output or '请参考历史案例',
                                'confidence': rule.confidence,
                                'source': 'knowledge_base'
                            }
                    except re.error:
                        logger.warning(f"无效的正则表达式: {rule.pattern}")
                        continue
            
            # 如果传统规则没有匹配，尝试语义匹配
            if semantic_rules:
                semantic_result = self._semantic_match(combined_text, semantic_rules)
                if semantic_result:
                    return semantic_result
            
            return None
            
        except Exception as e:
            logger.error(f"知识库匹配失败: {e}")
            return None
    
    def _semantic_match(self, error_text: str, semantic_rules: List) -> Optional[Dict]:
        """使用AI进行语义匹配"""
        try:
            from models import db
            
            # 构建语义匹配提示词
            prompt = f"""你是一个测试失败分析专家。请判断以下错误信息是否匹配任何一条知识库规则。

错误信息:
{error_text[:2000]}

知识库规则:
"""
            
            for i, rule in enumerate(semantic_rules, 1):
                prompt += f"\n规则{i}:\n"
                prompt += f"  规则名称: {rule.rule_name}\n"
                prompt += f"  失败类别: {rule.category}\n"
                prompt += f"  规则描述: {rule.description}\n"
                if rule.example_input:
                    prompt += f"  示例输入: {rule.example_input[:200]}\n"
                prompt += "-" * 60 + "\n"
            
            prompt += """
请判断错误信息是否匹配任何一条规则。如果匹配，返回JSON格式：
{
    "matched": true,
    "rule_index": 匹配的规则编号（1开始）,
    "confidence": 匹配置信度（0.0-1.0）,
    "reason": "匹配原因说明"
}

如果不匹配任何规则，返回：
{
    "matched": false
}

注意：只有当错误信息的语义与规则描述高度相关时才判定为匹配。
"""
            
            # 调用AI API
            response = self._call_ai_api(prompt)
            
            if response:
                # 解析响应
                try:
                    start_idx = response.find('{')
                    end_idx = response.rfind('}') + 1
                    
                    if start_idx >= 0 and end_idx > start_idx:
                        json_str = response[start_idx:end_idx]
                        result = json.loads(json_str)
                        
                        if result.get('matched') and result.get('rule_index'):
                            rule_idx = int(result['rule_index']) - 1
                            if 0 <= rule_idx < len(semantic_rules):
                                matched_rule = semantic_rules[rule_idx]
                                
                                # 更新统计
                                matched_rule.match_count += 1
                                matched_rule.last_used = datetime.now()
                                db.session.commit()
                                
                                # 使用AI判断的置信度和规则置信度的较小值
                                final_confidence = min(
                                    result.get('confidence', 0.8),
                                    matched_rule.confidence
                                )
                                
                                return {
                                    'category': matched_rule.category,
                                    'reason': matched_rule.description or result.get('reason', '匹配知识库规则'),
                                    'suggestion': matched_rule.example_output or '请参考历史案例',
                                    'confidence': final_confidence,
                                    'source': 'semantic_knowledge_base'
                                }
                except Exception as e:
                    logger.error(f"解析语义匹配结果失败: {e}")
            
            return None
            
        except Exception as e:
            logger.error(f"语义匹配失败: {e}")
            return None
    
    def _get_similar_cases(self, script_name: str, error_message: str, limit: int = 3) -> List[Dict]:
        """获取相似的训练案例"""
        try:
            from models import AITrainingCase, db
            
            # 策略1: 查找相同脚本名称的案例
            same_script_cases = AITrainingCase.query.filter(
                AITrainingCase.script_name.like(f"%{script_name}%")
            ).order_by(desc(AITrainingCase.confidence)).limit(limit).all()
            
            if same_script_cases:
                return [self._case_to_dict(case) for case in same_script_cases]
            
            # 策略2: 查找相似错误信息的案例（简单关键词匹配）
            # 提取错误信息中的关键词
            keywords = self._extract_keywords(error_message)
            
            if keywords:
                # 查找包含相同关键词的案例
                similar_cases = []
                all_cases = AITrainingCase.query.order_by(
                    desc(AITrainingCase.confidence)
                ).limit(100).all()  # 限制搜索范围
                
                for case in all_cases:
                    if case.error_message:
                        case_keywords = self._extract_keywords(case.error_message)
                        # 计算关键词重叠度
                        overlap = len(set(keywords) & set(case_keywords))
                        if overlap > 0:
                            case_dict = self._case_to_dict(case)
                            case_dict['similarity'] = overlap
                            similar_cases.append(case_dict)
                
                # 按相似度排序
                similar_cases.sort(key=lambda x: x.get('similarity', 0), reverse=True)
                return similar_cases[:limit]
            
            # 策略3: 返回最近的高质量案例
            recent_cases = AITrainingCase.query.filter(
                AITrainingCase.confidence >= 0.8
            ).order_by(desc(AITrainingCase.created_at)).limit(limit).all()
            
            return [self._case_to_dict(case) for case in recent_cases]
            
        except Exception as e:
            logger.error(f"获取相似案例失败: {e}")
            return []
    
    def _extract_keywords(self, text: str, min_length: int = 3) -> List[str]:
        """提取文本中的关键词"""
        if not text:
            return []
        
        # 简单的关键词提取：分词并过滤
        # 移除特殊字符，保留中英文和数字
        cleaned = re.sub(r'[^\w\s]', ' ', text)
        words = cleaned.split()
        
        # 过滤短词和常见词
        stop_words = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 
                      'of', 'with', 'by', 'from', 'is', 'was', 'are', 'were', 'be', 'been'}
        
        keywords = [w.lower() for w in words 
                   if len(w) >= min_length and w.lower() not in stop_words]
        
        return list(set(keywords))[:10]  # 返回最多10个关键词
    
    def _case_to_dict(self, case) -> Dict:
        """将训练案例转换为字典"""
        return {
            'script_name': case.script_name,
            'error_message': case.error_message[:200] if case.error_message else '',  # 截断
            'category': case.correct_category,
            'reason': case.correct_reason,
            'suggestion': case.correct_suggestion,
            'confidence': case.confidence
        }
    
    def _build_enhanced_prompt(self, script_name: str, error_message: str = None, 
                              log_content: str = None, similar_cases: List[Dict] = None,
                              script_content: str = None) -> str:
        """构建增强的提示词（使用Skill文档，同时包含error_message和log_content）"""
        
        # 使用Skill文档作为基础提示词
        if self.skill_content:
            prompt = self.skill_content + "\n\n" + "=" * 80 + "\n\n"
        else:
            prompt = "你是一个测试脚本失败分析专家。\n\n"
        
        # 添加脚本名称
        prompt += f"脚本名称: {script_name}\n\n"
        
        # 添加脚本内容（用新标记包裹）
        if script_content and isinstance(script_content, str) and len(script_content.strip()) > 0:
            # 限制脚本内容长度，避免token过多
            max_script_len = 8000
            if len(script_content) > max_script_len:
                script_content = script_content[:max_script_len] + "\n... (脚本内容过长，已截断)"
            
            prompt += f"""[SCRIPT_CODE_START]
{script_content}
[SCRIPT_CODE_END]

"""
        
        # 添加Error Message（明确标记）
        if error_message and isinstance(error_message, str) and len(error_message.strip()) > 0:
            prompt += f"""[ERROR_MESSAGE_START]
{error_message[:2000]}
[ERROR_MESSAGE_END]

"""
        else:
            prompt += """[ERROR_MESSAGE_START]
无错误信息
[ERROR_MESSAGE_END]

"""
        
        # 添加Script Execution Log（明确标记）
        if log_content and isinstance(log_content, str) and len(log_content.strip()) > 0:
            # 解码base64内容
            cleaned_log = self._decode_log_content(log_content)
            prompt += f"""[SCRIPT_LOG_START]
{cleaned_log[:8000]}
[SCRIPT_LOG_END]

"""
        else:
            prompt += """[SCRIPT_LOG_START]
无执行日志
[SCRIPT_LOG_END]

"""
        
        # 添加Few-shot案例
        if similar_cases and len(similar_cases) > 0:
            prompt += "参考以下相似案例进行分析:\n"
            prompt += "=" * 60 + "\n"
            
            for i, case in enumerate(similar_cases, 1):
                prompt += f"\n案例 {i}:\n"
                prompt += f"脚本: {case['script_name']}\n"
                prompt += f"错误: {case['error_message']}\n"
                prompt += f"分类: {case['category']}\n"
                prompt += f"原因: {case['reason']}\n"
                if case.get('suggestion'):
                    prompt += f"建议: {case['suggestion']}\n"
                prompt += "-" * 60 + "\n"
            
            prompt += "\n请参考以上案例，分析当前脚本的失败原因。\n\n"
        
        # 添加最终提醒
        prompt += """请根据上述输入数据，按照Skill文档中的要求，给出JSON格式的分析结果。

重要提醒：
1. Error Message 是简要的错误描述，Script Log 是完整的执行日志
2. 优先根据 Error Message 判断错误类型，再结合 Script Log 分析细节
3. 必须严格按照JSON格式返回，不要添加任何额外说明文字"""
        return prompt
    
    def _decode_log_content(self, log_content: str) -> str:
        """解码日志中的base64内容"""
        def decode_base64_content(match):
            field_type = match.group(1)
            encoded_str = match.group(2)
            try:
                decoded = base64.b64decode(encoded_str).decode('utf-8', errors='ignore')
                return f"[{field_type}: {decoded}]"
            except:
                return f"[{field_type}解码失败]"
        
        cleaned = re.sub(r'_LINK:\[([^\]]+)\]', r'[LINK: \1]', log_content)
        cleaned = re.sub(
            r'_(HTML|CMD|JSON):b?[\'"]([^\'"]+)[\'"]',
            decode_base64_content,
            cleaned
        )
        return cleaned
    
    def _call_ai_api(self, prompt: str) -> Optional[str]:
        """调用智谱AI API（带429重试机制）"""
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
                logger.info(f"调用AI API, Prompt长度: {len(prompt)}, 尝试: {attempt + 1}/{max_retries}")
                
                response = requests.post(
                    self.api_url,
                    headers=headers,
                    json=payload
                )
                
                if response.status_code == 200:
                    result = response.json()
                    if 'choices' in result and len(result['choices']) > 0:
                        content = result['choices'][0].get('message', {}).get('content', '')
                        return content
                elif response.status_code == 429:
                    # 速率限制，等待后重试
                    wait_time = 5 * (attempt + 1)  # 递增等待时间
                    logger.warning(f"API速率限制(429)，等待 {wait_time} 秒后重试...")
                    import time
                    time.sleep(wait_time)
                    continue
                else:
                    logger.error(f"AI API调用失败: {response.status_code}")
                    return None
                    
            except Exception as e:
                logger.error(f"调用AI API异常: {e}")
                if attempt < max_retries - 1:
                    import time
                    time.sleep(3)
                    continue
                return None
        
        return None
    
    def _parse_ai_response(self, response: str) -> Dict:
        """解析AI返回的结果"""
        try:
            start_idx = response.find('{')
            end_idx = response.rfind('}') + 1
            
            if start_idx >= 0 and end_idx > start_idx:
                json_str = response[start_idx:end_idx]
                result = json.loads(json_str)
                
                if 'category' in result and 'reason' in result:
                    if result['category'] not in self.failure_categories:
                        result['category'] = 'unknown'
                    
                    result.setdefault('suggestion', '请检查日志详情')
                    result.setdefault('confidence', 0.7)
                    result.setdefault('is_script_related', True)
                    
                    # 处理error_code_location
                    error_location = result.get('error_code_location')
                    if not error_location or error_location == 'null' or error_location.strip() == '':
                        result['error_code_location'] = None
                    else:
                        result['error_code_location'] = error_location
                    
                    # 处理error_code_snippet（新增字段）
                    error_snippet = result.get('error_code_snippet')
                    if not error_snippet or error_snippet == 'null' or error_snippet.strip() in ('', '无法提取代码片段'):
                        result['error_code_snippet'] = None
                    else:
                        result['error_code_snippet'] = error_snippet
                    
                    return result
            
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
            'confidence': 0.0,
            'is_script_related': True,
            'error_code_location': None,
            'error_code_snippet': None
        }
    
    def get_category_name(self, category: str) -> str:
        """获取类别的中文名称"""
        return self.failure_categories.get(category, '未知')
    
    def _get_svn_command(self):
        """
        获取SVN命令路径
        
        优先使用系统PATH中的svn，如果找不到则使用SlikSvn的完整路径
        
        Returns:
            SVN命令路径
        """
        import subprocess
        import os
        
        SVN_COMMAND = 'svn'
        SLIKSVN_PATH = r'C:\Program Files\SlikSvn\bin\svn.exe'
        
        # 检查svn命令是否可用
        try:
            subprocess.run([SVN_COMMAND, '--version'], capture_output=True, timeout=5)
            return SVN_COMMAND
        except (FileNotFoundError, subprocess.TimeoutExpired):
            # 如果系统PATH中没有svn，尝试使用SlikSvn
            if os.path.exists(SLIKSVN_PATH):
                logger.info(f"使用SlikSvn: {SLIKSVN_PATH}")
                return SLIKSVN_PATH
            else:
                logger.warning("找不到SVN命令行工具")
                return SVN_COMMAND  # 返回默认值，让后续调用失败并记录错误
    
    def read_script_content(self, script_path: str) -> Optional[str]:
        """
        读取脚本内容
        
        Args:
            script_path: 脚本路径（SVN路径或本地路径）
            
        Returns:
            脚本内容，如果读取失败返回None
        """
        try:
            if not script_path:
                return None
            
            # 如果是SVN路径，需要从SVN读取
            if script_path.startswith('http://') or script_path.startswith('https://'):
                logger.info(f"从SVN读取脚本: {script_path}")
                import subprocess
                
                # 获取SVN命令路径
                svn_cmd = self._get_svn_command()
                
                # 使用svn cat命令读取文件内容
                # 注意：不使用text=True，而是手动解码为UTF-8
                result = subprocess.run(
                    [svn_cmd, 'cat', script_path],
                    capture_output=True,
                    timeout=30
                )
                
                if result.returncode == 0:
                    # 手动解码为UTF-8
                    try:
                        content = result.stdout.decode('utf-8')
                        logger.info(f"SVN读取成功，内容长度: {len(content)}")
                        return content
                    except UnicodeDecodeError:
                        # 如果UTF-8解码失败，尝试GBK
                        try:
                            content = result.stdout.decode('gbk')
                            logger.info(f"SVN读取成功（GBK编码），内容长度: {len(content)}")
                            return content
                        except UnicodeDecodeError:
                            # 最后尝试忽略错误
                            content = result.stdout.decode('utf-8', errors='ignore')
                            logger.warning(f"SVN读取成功（忽略解码错误），内容长度: {len(content)}")
                            return content
                else:
                    # 解码错误信息
                    try:
                        error_msg = result.stderr.decode('utf-8', errors='ignore')
                    except:
                        error_msg = str(result.stderr)
                    logger.warning(f"SVN读取失败: {error_msg}")
                    return None
            
            # 如果是本地路径
            else:
                logger.info(f"从本地读取脚本: {script_path}")
                with open(script_path, 'r', encoding='utf-8', errors='ignore') as f:
                    return f.read()
                    
        except Exception as e:
            logger.error(f"读取脚本内容失败: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return None


# 创建全局实例
ai_service_v2 = AIAnalysisServiceV2(use_training=True)
