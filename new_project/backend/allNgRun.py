"""
All NG Run - ITC任务提交和执行模块

功能：
1. 获取脚本任务ID
2. 提交脚本到ITC执行
3. 动态Rack配置支持
"""

import requests
import logging
from typing import List, Dict, Optional
import json

logger = logging.getLogger(__name__)

# ITC API配置
ITC_BASE_URL = "http://rdtest.h3c.com/kong/RdTestiTCExecutorService"


def getScriptTaskId(script_paths: List[str], version: str = 'V9', 
                    task_name: str = None) -> Optional[List[str]]:
    """
    获取脚本任务ID
    
    Args:
        script_paths: 脚本路径列表
        version: 版本号
        task_name: 任务名称
    
    Returns:
        任务ID列表，失败返回None
    """
    try:
        url = f"{ITC_BASE_URL}/task/submit"
        
        payload = {
            "scriptPaths": script_paths,
            "taskType": version,
            "priority": 1,
            "taskName": task_name or f"Auto_Run_{version}"
        }
        
        headers = {
            "Content-Type": "application/json"
        }
        
        response = requests.post(url, json=payload, headers=headers, timeout=30)
        
        if response.status_code == 200:
            result = response.json()
            task_ids = result.get('taskIds', [])
            logger.info(f"成功提交任务，获得 {len(task_ids)} 个任务ID")
            return task_ids
        else:
            logger.error(f"提交任务失败: {response.status_code} - {response.text}")
            return None
            
    except Exception as e:
        logger.error(f"获取脚本任务ID失败: {e}")
        return None


def getScriptTaskIdWithDynamicRack(script_paths: List[str], version: str = 'V9',
                                   task_name: str = None, 
                                   rack_list: List[Dict] = None) -> Optional[List[str]]:
    """
    获取脚本任务ID（支持动态Rack配置）
    
    Args:
        script_paths: 脚本路径列表
        version: 版本号
        task_name: 任务名称
        rack_list: Rack配置列表，格式: [{'lab': 'lab_name', 'rack': ['rack1', 'rack2']}, ...]
    
    Returns:
        任务ID列表，失败返回None
    """
    try:
        url = f"{ITC_BASE_URL}/task/submit"
        
        payload = {
            "scriptPaths": script_paths,
            "taskType": version,
            "priority": 1,
            "taskName": task_name or f"Auto_Run_{version}",
            "dynamicRack": rack_list or []
        }
        
        headers = {
            "Content-Type": "application/json"
        }
        
        response = requests.post(url, json=payload, headers=headers, timeout=60)
        
        if response.status_code == 200:
            result = response.json()
            task_ids = result.get('taskIds', [])
            logger.info(f"成功提交任务（动态Rack），获得 {len(task_ids)} 个任务ID")
            return task_ids
        else:
            logger.error(f"提交任务失败: {response.status_code} - {response.text}")
            return None
            
    except Exception as e:
        logger.error(f"获取脚本任务ID失败（动态Rack）: {e}")
        return None


def checkTaskStatus(task_ids: List[str]) -> Dict:
    """
    检查任务状态
    
    Args:
        task_ids: 任务ID列表
    
    Returns:
        状态字典
    """
    try:
        url = f"{ITC_BASE_URL}/task/status"
        
        payload = {
            "taskIds": task_ids
        }
        
        headers = {
            "Content-Type": "application/json"
        }
        
        response = requests.post(url, json=payload, headers=headers, timeout=30)
        
        if response.status_code == 200:
            return response.json()
        else:
            logger.error(f"检查任务状态失败: {response.status_code}")
            return {}
            
    except Exception as e:
        logger.error(f"检查任务状态失败: {e}")
        return {}