"""
AI分析结果 - 基于日志内容的人工智能分析
此文件包含对240个未知问题的AI分析结果
"""

# 分析结果映射：脚本名称 -> (分类, 原因, 建议, 置信度)
AI_ANALYSIS_RESULTS = {
    # 1. test_BGP-SRv6_20_1_5_55_2_1_25_1_1_1.py
    "test_BGP-SRv6_20_1_5_55_2_1_25_1_1_1.py": {
        "category": "expect_string_design",
        "main_category": "script",
        "reason": "CheckCommand正则表达式检查失败，脚本期望SID字段匹配特定格式(1000:FFFF:FFFF:FFFF:3000::xxxx)，但设备返回SID: N/A，说明设备未正确配置SRv6或路由未携带SID信息",
        "suggestion": "检查设备SRv6配置是否正确，确认BGP路由是否正确携带SID属性，或调整脚本期望条件以适应实际设备行为",
        "confidence": 0.92
    },
    
    # 2. test_BGP_20_1_5_9_T166_P54334_1_1_1.py
    "test_BGP_20_1_5_9_T166_P54334_1_1_1.py": {
        "category": "connection_timeout",
        "main_category": "environment",
        "reason": "脚本执行超过ITC任务设置的超时时间30分钟，可能是脚本执行时间过长或设备响应慢",
        "suggestion": "检查脚本执行效率，增加ITC任务超时时间，或检查设备性能和网络状态",
        "confidence": 0.95
    },
    
    # 3. test_BGP_40_1_1_99_T85_P49193_1_0_1.py
    "test_BGP_40_1_1_99_T85_P49193_1_0_1.py": {
        "category": "expect_string_design",
        "main_category": "script",
        "reason": "CheckCommand的not_expect检查触发，脚本期望配置中不包含'undo peer 3.3.3.3'，但实际配置包含该命令。这是期望条件设计问题，实际配置符合预期但检查逻辑有误",
        "suggestion": "检查脚本的期望条件设计，确认not_expect的使用场景是否正确，调整检查逻辑",
        "confidence": 0.90
    },
    
    # 4. test_COMMIT_norelation_40_04_04_T85_P38099_2_1_1_3.py
    "test_COMMIT_norelation_40_04_04_T85_P38099_2_1_1_3.py": {
        "category": "software_bug",
        "main_category": "software",
        "reason": "延迟生效模式下，下发vlan 2 to 100配置命令commit提交后，buildrun未正确显示该配置，可能是设备延迟生效模式的软件问题",
        "suggestion": "检查设备延迟生效模式功能的正确性，确认配置是否正确写入，或联系设备开发确认此为已知问题",
        "confidence": 0.85
    },
    
    # 5. test_COMMIT_norelation_40_04_04_T85_P38100_2_1_1_3.py
    "test_COMMIT_norelation_40_04_04_T85_P38100_2_1_1_3.py": {
        "category": "software_bug",
        "main_category": "software",
        "reason": "延迟生效模式下，下发vlan-group配置后再删除，但display target和buildrun仍显示该配置，说明配置删除未正确生效",
        "suggestion": "检查设备延迟生效模式删除配置的功能实现，可能是设备软件问题",
        "confidence": 0.88
    },
    
    # 6. test_COMMIT_norelation_40_04_04_T85_P38119_2_1_1_3.py
    "test_COMMIT_norelation_40_04_04_T85_P38119_2_1_1_3.py": {
        "category": "software_bug",
        "main_category": "software",
        "reason": "延迟生效模式下，下发info-center loghost source命令后，目标配置显示正确但检查条件判断失败，可能是检查逻辑问题或设备行为不一致",
        "suggestion": "检查脚本的检查条件是否与实际设备行为一致，确认延迟生效模式的正确性",
        "confidence": 0.82
    },
    
    # 更多分析结果待补充...
}

# 分类描述映射
CATEGORY_DESCRIPTIONS = {
    "expect_string_design": "Expect字符串设计不合理",
    "checkcommand_failed": "CheckCommand检查失败",
    "connection_timeout": "连接超时",
    "wait_time_insufficient": "等待时间不足",
    "device_call_error": "设备调用错误",
    "strict_match_failure": "严格连续字符串匹配失败",
    "software_bug": "软件功能缺陷"
}

def get_ai_result(script_name: str) -> dict:
    """获取AI分析结果"""
    return AI_ANALYSIS_RESULTS.get(script_name)

def get_category_desc(category: str) -> str:
    """获取分类描述"""
    return CATEGORY_DESCRIPTIONS.get(category, category)