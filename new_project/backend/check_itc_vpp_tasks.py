# -*- coding: utf-8 -*-
"""检查ITC中VPP相关的任务"""
from app import app
from itcApi import itcTaskOperation

with app.app_context():
    itc_api = itcTaskOperation()
    
    # 尝试不同的任务模式查询
    patterns_to_test = [
        'V9_VPP混合组网重点模块基础功能验证脚本',  # 当前配置
        'V9_SR66_VPP_混合组网_确定性',  # 当前配置
        'V9_SR66_VPP混合组网_TB',  # 当前配置
        'VPP',  # 简单关键词
        'SR66',  # 相关关键词
        '混合组网',  # 相关关键词
        '确定性',  # 相关关键词
    ]
    
    print('测试ITC任务模式匹配:')
    print('='*60)
    
    for pattern in patterns_to_test:
        try:
            tasks = itc_api.get_custom_task(pattern, pageSize=5)
            print(f'\n模式: "{pattern}"')
            if tasks:
                print(f'  匹配到 {len(tasks)} 个任务')
                for t in tasks[:3]:
                    print(f'    - task_id={t["id"]}, name={t["taskName"]}, status={t["status"]}')
            else:
                print(f'  未匹配到任何任务')
        except Exception as e:
            print(f'\n模式: "{pattern}"')
            print(f'  查询失败: {e}')