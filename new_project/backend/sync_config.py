"""
ITC同步配置文件 - 支持多版本库弹性配置

配置说明:
- version: 版本号，用于数据库中区分不同版本
- task_patterns: ITC任务名称模式列表，用于匹配任务
- recent_count: 同步最近N次任务（从ITC获取的任务数）
- keep_task_count: ITCTask表保留的记录数
- name: 版本库名称（可选，用于日志显示）
- url: SVN地址（可选，用于参考）
- team_level: 小组名称所在的目录层级（从SVN URL后开始计数，可选）
"""

# 同步配置列表
SYNC_CONFIGS = [
{
        'version': 'V9',
        'name': 'V9Simware',
        'url': 'http://10.153.3.214/comware-test-script/04.TestbladeV3.0/V9/08.simwarev9',
        'task_patterns': [
            'Comware_V9trunk_simware9_TB_',
            # 'Comware_CR_',
            # 'CR脚本_TB_'
        ],
        'recent_count': 20,
        'keep_task_count': 100,  # ITCTask表保留的记录数
        'team_level': 1  # 第1级目录是小组名
    },
    {
        'version': 'V9',
        'name': 'V9确定性',
        'url': 'http://10.153.3.214/comware-test-script/04.TestbladeV3.0/确定性设计/V9',
        'task_patterns': [
            # 'Comware_V9trunk_simware9_TB_',
            'Comware_V9trunk_simware9_确定性_',
        ],
        'recent_count': 20,
        'keep_task_count': 100,  # ITCTask表保留的记录数
        'team_level': 1  # 第1级目录是小组名（从URL后的相对路径开始）
    },
    {
        'version': 'CR脚本',
        'name': 'CR产品',
        'url': 'http://10.153.3.214/comware-test-script/50.多环境移植/多产品组网脚本/CR脚本_TB',
        'task_patterns': [
            'V9_混合组网_TB脚本_CR',  # CR产品的任务模式，根据实际情况调整
            'V9_混合组网_确定性脚本_CR',
            # 'Comware_CR_',
            # 'CR脚本_TB_'
        ],
        'recent_count': 20,
        'keep_task_count': 100,  # ITCTask表保留的记录数
        'team_level': 2  # 第1级目录是小组名
    },
    # {
    #     'version': 'VPP',
    #     'name': 'VPP',
    #     'url': 'http://10.153.3.214/comware-test-script/50.多环境移植/LAN script/VPP混合组网重点模块基本功能脚本——更新515',
    #     'task_patterns': [
    #         'V9_VPP混合组网重点模块基础功能验证脚本',  # CR产品的任务模式，根据实际情况调整
    #         # 'V9_混合组网_确定性脚本_CR',
    #         # 'Comware_CR_',
    #         # 'CR脚本_TB_'
    #     ],
    #     'recent_count': 20,
    #     'keep_task_count': 100,  # ITCTask表保留的记录数
    #     'team_level': 1  # 第1级目录是小组名
    # },
    {
        'version': 'VPP',
        'name': 'VPP',
        'url': 'http://10.153.3.214/comware-test-script/50.多环境移植/多产品组网脚本/SR66I_确定性',
        'task_patterns': [
            'V9_SR66_VPP_混合组网_确定性',  # CR产品的任务模式，根据实际情况调整
            # 'V9_混合组网_确定性脚本_CR',
            # 'Comware_CR_',
            # 'CR脚本_TB_'
        ],
        'recent_count': 20,
        'keep_task_count': 100,  # ITCTask表保留的记录数
        'team_level': 1  # 第1级目录是小组名
    },
    {
        'version': 'VPP',
        'name': 'VPP',
        'url': 'http://10.153.3.214/comware-test-script/50.多环境移植/多产品组网脚本/SR66I_simwarev9',
        'task_patterns': [
            'V9_SR66_VPP混合组网_TB',  # CR产品的任务模式，根据实际情况调整
            # 'V9_混合组网_确定性脚本_CR',
            # 'Comware_CR_',
            # 'CR脚本_TB_'
        ],
        'recent_count': 20,
        'keep_task_count': 100,  # ITCTask表保留的记录数
        'team_level': 1  # 第1级目录是小组名
    },

]

# 默认配置
DEFAULT_RECENT_COUNT = 10
DEFAULT_KEEP_TASK_COUNT = 100  # ITCTask表默认保留记录数

def get_all_configs():
    """获取所有同步配置"""
    return SYNC_CONFIGS

def get_config_by_version(version):
    """根据版本号获取配置"""
    for config in SYNC_CONFIGS:
        if config['version'] == version:
            return config
    return None

def add_config(version, name, url, task_patterns, recent_count=10, team_level=None):
    """
    添加新的同步配置
    
    Args:
        version: 版本号
        name: 版本库名称
        url: SVN地址
        task_patterns: 任务模式列表
        recent_count: 同步最近N次任务
        team_level: 小组名称所在的目录层级（可选）
    """
    config = {
        'version': version,
        'name': name,
        'url': url,
        'task_patterns': task_patterns,
        'recent_count': recent_count
    }
    if team_level is not None:
        config['team_level'] = team_level
    SYNC_CONFIGS.append(config)
    return config

def remove_config(version):
    """删除指定版本的配置"""
    global SYNC_CONFIGS
    SYNC_CONFIGS = [c for c in SYNC_CONFIGS if c['version'] != version]

def update_config(version, **kwargs):
    """
    更新指定版本的配置
    
    Args:
        version: 版本号
        **kwargs: 要更新的字段（name, url, task_patterns, recent_count）
    """
    for config in SYNC_CONFIGS:
        if config['version'] == version:
            config.update(kwargs)
            return config
    return None
