"""
企业微信机器人通知模块
"""
import requests
import json
import logging
import os
from datetime import datetime

logger = logging.getLogger(__name__)

# 企业微信机器人 Webhook 地址
# 优先从环境变量读取，否则使用默认值
WECHAT_WEBHOOK_URL = os.environ.get('WECHAT_WEBHOOK_URL', 'https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=YOUR_WEBHOOK_KEY')


def is_webhook_configured():
    """检查企业微信Webhook是否已配置"""
    return 'YOUR_WEBHOOK_KEY' not in WECHAT_WEBHOOK_URL and WECHAT_WEBHOOK_URL != ''


def send_text_message(content: str, mentioned_list: list = None, mentioned_mobile_list: list = None) -> bool:
    """
    发送文本消息到企业微信
    
    Args:
        content: 消息内容
        mentioned_list: @userid列表，如 ['userid1', 'userid2']
        mentioned_mobile_list: @手机号列表，如 ['13800138000']
    
    Returns:
        是否发送成功
    """
    try:
        data = {
            "msgtype": "text",
            "text": {
                "content": content,
                "mentioned_list": mentioned_list or [],
                "mentioned_mobile_list": mentioned_mobile_list or []
            }
        }
        
        response = requests.post(
            WECHAT_WEBHOOK_URL,
            json=data,
            headers={'Content-Type': 'application/json'},
            timeout=10
        )
        
        result = response.json()
        
        if result.get('errcode') == 0:
            logger.info(f"企业微信消息发送成功")
            return True
        else:
            logger.error(f"企业微信消息发送失败: {result}")
            return False
            
    except Exception as e:
        logger.error(f"发送企业微信消息异常: {e}")
        return False


def send_markdown_message(content: str) -> bool:
    """
    发送 Markdown 消息到企业微信
    
    Args:
        content: Markdown 格式的消息内容
    
    Returns:
        是否发送成功
    """
    try:
        data = {
            "msgtype": "markdown",
            "markdown": {
                "content": content
            }
        }
        
        response = requests.post(
            WECHAT_WEBHOOK_URL,
            json=data,
            headers={'Content-Type': 'application/json'},
            timeout=10
        )
        
        result = response.json()
        
        if result.get('errcode') == 0:
            logger.info(f"企业微信 Markdown 消息发送成功")
            return True
        else:
            logger.error(f"企业微信 Markdown 消息发送失败: {result}")
            return False
            
    except Exception as e:
        logger.error(f"发送企业微信 Markdown 消息异常: {e}")
        return False


def send_assignment_notification(assignee: str, script_name: str, problem_description: str, 
                                  priority: str, assigner: str, assignment_id: int = None) -> bool:
    """
    发送任务指派通知
    
    Args:
        assignee: 被指派人姓名
        script_name: 脚本名称
        problem_description: 问题描述
        priority: 优先级
        assigner: 指派人
        assignment_id: 任务ID
    
    Returns:
        是否发送成功
    """
    priority_map = {
        'high': '高',
        'medium': '中',
        'low': '低'
    }
    priority_text = priority_map.get(priority, priority)
    
    # 构建 Markdown 消息
    content = f"""## 🔔 测试脚本任务指派通知

**被指派人：** {assignee}
**脚本名称：** {script_name}
**优先级：** <font color={'red' if priority == 'high' else 'orange' if priority == 'medium' else 'green'}>{priority_text}</font>
**指派人：** {assigner}
**指派时间：** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

**问题描述：**
> {problem_description}

请及时处理该任务。
"""
    
    return send_markdown_message(content)


def send_ng_analysis_notification(assignee: str, script_name: str, category_name: str, 
                                   analysis_reason: str, analysis_id: int = None) -> bool:
    """
    发送NG分析通知
    
    Args:
        assignee: 修改人
        script_name: 脚本名称
        category_name: 分类名称
        analysis_reason: 分析原因
        analysis_id: 分析记录ID
    
    Returns:
        是否发送成功
    """
    if not is_webhook_configured():
        logger.warning('企业微信Webhook未配置，跳过发送通知')
        return False
    
    # 构建 Markdown 消息
    content = f"""## 🔍 NG分析通知

**修改人：** {assignee}
**脚本名称：** {script_name}
**分类：** {category_name or '未分类'}
**分析时间：** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

**分析原因：**
> {analysis_reason or '无'}

请及时处理该脚本问题。
"""
    
    return send_markdown_message(content)


def test_notification():
    """测试企业微信通知"""
    return send_text_message("这是一条测试消息，来自测试脚本管理系统。")


if __name__ == '__main__':
    # 测试发送
    test_notification()
