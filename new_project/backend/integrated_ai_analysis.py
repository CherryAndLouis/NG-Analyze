"""
集成AI分析模块

功能：
1. 整合规则分析和AI分析
2. 提供统一的失败原因分析接口
3. 保存分析结果到数据库
"""

import logging
from datetime import datetime
from typing import Dict, Optional

from models import db, AIAnalysisResult
from ai_analysis_service_minimax import AIAnalysisServiceMiniMax

logger = logging.getLogger(__name__)


class IntegratedAnalysis:
    """集成分析类 - 整合规则分析和AI分析"""
    
    def __init__(self):
        """初始化集成分析器"""
        self.ai_service = AIAnalysisServiceMiniMax()
        
        # 规则分类映射
        self.rule_categories = {
            'checkcommand_failed': '命令检查失败',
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
    
    def analyze_failure(self, script_name: str, error_message: str = None,
                       log_content: str = None, script_content: str = None,
                       script_id: int = None, execution_id: int = None) -> Dict:
        """
        分析脚本失败原因
        
        Args:
            script_name: 脚本名称
            error_message: 错误信息
            log_content: 日志内容
            script_content: 脚本源代码
            script_id: 脚本ID（用于保存结果）
            execution_id: 执行记录ID
        
        Returns:
            Dict: 分析结果
        """
        try:
            # 确保参数有效
            script_name = str(script_name) if script_name else '未知脚本'
            error_message = str(error_message) if error_message and error_message != 'None' else None
            log_content = str(log_content) if log_content and log_content != 'None' else None
            script_content = str(script_content) if script_content and script_content != 'None' else None
            
            logger.info(f"开始集成分析: {script_name}")
            
            # 1. 先尝试规则匹配
            rule_result = self._rule_based_analysis(error_message, log_content)
            
            # 2. 调用AI分析
            ai_result = self.ai_service.analyze_failure(
                script_name=script_name,
                error_message=error_message,
                log_content=log_content,
                script_content=script_content
            )
            
            # 3. 合并结果（AI结果优先）
            result = {
                'category': ai_result.get('category') or rule_result.get('category', 'unknown'),
                'category_name': ai_result.get('category_name') or self.ai_service.get_category_name(ai_result.get('category', 'unknown')),
                'reason': ai_result.get('reason') or rule_result.get('reason', '分析失败'),
                'suggestion': ai_result.get('suggestion') or rule_result.get('suggestion', ''),
                'confidence': ai_result.get('confidence', 0.5),
                'rule_category': rule_result.get('category'),
                'ai_category': ai_result.get('category')
            }
            
            # 4. 保存结果到数据库
            if script_id:
                self._save_analysis_result(
                    script_id=script_id,
                    execution_id=execution_id,
                    result=result,
                    script_name=script_name
                )
            
            logger.info(f"集成分析完成: {script_name} -> {result.get('category')}")
            return result
            
        except Exception as e:
            logger.error(f"集成分析失败: {script_name}, 错误: {e}")
            return {
                'category': 'unknown',
                'category_name': '未知错误',
                'reason': f'分析失败: {str(e)}',
                'suggestion': '',
                'confidence': 0
            }
    
    def _rule_based_analysis(self, error_message: str = None, log_content: str = None) -> Dict:
        """
        基于规则的简单分析
        
        Args:
            error_message: 错误信息
            log_content: 日志内容
        
        Returns:
            Dict: 分析结果
        """
        result = {
            'category': 'unknown',
            'reason': '',
            'suggestion': ''
        }
        
        # 合并检查内容
        check_content = ''
        if error_message:
            check_content += error_message.lower()
        if log_content:
            check_content += '\n' + log_content.lower()
        
        if not check_content:
            return result
        
        # 规则匹配
        if 'checkcommand' in check_content or 'check_command' in check_content:
            result['category'] = 'checkcommand_failed'
            result['reason'] = '命令检查失败'
            result['suggestion'] = '检查命令输出是否符合预期'
        elif 'assertion' in check_content or 'assert' in check_content:
            result['category'] = 'assertion_error'
            result['reason'] = '断言失败'
            result['suggestion'] = '检查断言条件是否正确'
        elif 'timeout' in check_content or 'timed out' in check_content:
            result['category'] = 'timeout'
            result['reason'] = '执行超时'
            result['suggestion'] = '检查脚本是否有死循环或增加超时时间'
        elif 'connection' in check_content or 'connect' in check_content:
            result['category'] = 'connection_error'
            result['reason'] = '连接错误'
            result['suggestion'] = '检查网络连接和设备状态'
        elif 'environment' in check_content or 'env' in check_content:
            result['category'] = 'environment_error'
            result['reason'] = '环境问题'
            result['suggestion'] = '检查测试环境配置'
        
        return result
    
    def _save_analysis_result(self, script_id: int, execution_id: int, 
                              result: Dict, script_name: str = None):
        """
        保存分析结果到数据库
        
        Args:
            script_id: 脚本ID
            execution_id: 执行记录ID
            result: 分析结果
            script_name: 脚本名称（用于日志）
        """
        try:
            # 检查是否已存在结果
            existing = AIAnalysisResult.query.filter_by(script_id=script_id).first()
            
            if existing:
                # 更新现有记录
                existing.category = result.get('category')
                existing.category_name = result.get('category_name')
                existing.reason = result.get('reason')
                existing.suggestion = result.get('suggestion')
                existing.confidence = result.get('confidence', 0.5)
                existing.updated_at = datetime.now()
            else:
                # 创建新记录
                new_result = AIAnalysisResult(
                    script_id=script_id,
                    execution_id=execution_id,
                    category=result.get('category'),
                    category_name=result.get('category_name'),
                    reason=result.get('reason'),
                    suggestion=result.get('suggestion'),
                    confidence=result.get('confidence', 0.5),
                    analyzed_at=datetime.now()
                )
                db.session.add(new_result)
            
            db.session.commit()
            logger.info(f"保存分析结果: script_id={script_id}, category={result.get('category')}")
            
        except Exception as e:
            db.session.rollback()
            logger.error(f"保存分析结果失败: script_id={script_id}, 错误: {e}")


# 创建全局实例
integrated_analysis = IntegratedAnalysis()