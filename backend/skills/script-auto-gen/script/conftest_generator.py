"""
Conftest Generator for pytest test configurations

生成符合 H3C pytest_atf 框架的 conftest.py 文件



AI_FingerPrint_UUID: 20260507-SQ1fbJ0L
"""

import os
from typing import Dict, Any, Optional
from utils.command_converter import CommandConverter
from utils.protocol_adapter import get_protocol_adapter


class ConftestGenerator:
    """Generates conftest.py files for pytest test suites"""

    def __init__(self, command_converter: Optional[CommandConverter] = None):
        self.command_converter = command_converter or CommandConverter()

    def generate(self, example: Dict, topology: Dict, work_dir: str) -> str:
        """生成conftest.py文件 - 统一接口方法

        Args:
            example: 配置举例字典，包含title, content, commands等信息
            topology: 拓扑信息字典，包含devices, connections, protocol_type等
            work_dir: 工作目录路径

        Returns:
            生成的conftest.py文件路径
        """
        # 1. 获取协议适配器（传递example标题用于推断协议类型）
        protocol_type = topology.get('protocol_type', 'unknown')
        example_title = example.get('title', '')
        adapter = get_protocol_adapter(protocol_type, self.command_converter, example_title)

        # 2. 生成setup和teardown代码
        setup_code = adapter.generate_setup(example, topology)
        teardown_code = adapter.generate_teardown(example, topology)

        # 3. 组装完整的conftest.py内容
        conftest_content = self._assemble_conftest(
            example, topology, setup_code, teardown_code
        )

        # 4. 写入文件
        os.makedirs(work_dir, exist_ok=True)
        output_path = os.path.join(work_dir, "conftest.py")
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(conftest_content)

        return output_path

    def _assemble_conftest(self, example: Dict, topology: Dict,
                          setup_code: str, teardown_code: str) -> str:
        """组装完整的conftest.py内容"""
        title = example.get('title', 'Unknown Test')
        protocol_type = topology.get('protocol_type', 'unknown')
        topology_desc = self._generate_topology_description(topology)
        device_count = len(topology.get('devices', []))

        # 构建docstring
        docstring_lines = [
            f"    组网描述: {topology_desc}",
            f"    设备数量: {device_count}台",
            f"    协议类型: {protocol_type}",
            f"    用途: 验证{title}的正确性",
            "",
            "        ]
        docstring = "测试背景搭建\n" + "\n".join(docstring_lines)

        # 构建模板
        lines = [
            "from pytest import fixture",
            "from pytest_atf import *",
            "from pytest_atf.atf_globalvar import globalVar as gl",
            "from atf_log.logger import decorator_for_user_log",
            "",
            "# --------用户修改区 -------------------",
            "",
            "# 执行层及使用拓扑文件名称",
            "level = 3",
            "topo = r'default.topox'",
            "",
            "# 用于声明脚本共用的变量或方法，不能修改类名。",
            "# 变量或方法都要定义为类属性，不要定义为实例属性。",
            "class CVarsAndFuncs:",
            "    pass",
            "",
            "@fixture(scope='module', autouse=True)",
            "def setup():",
            f'    """{docstring}"""',
            "    logger.info(\"开始搭建测试背景\")",
            "",
            "    atf_topo_map(topo, level)",
        ]

        # 添加setup代码
        if setup_code:
            lines.append(setup_code)

        lines.extend([
            f"    atf_logs('{title}测试背景搭建完成', 'info')",
            "",
            "    yield  # ⭐ 分隔setup和teardown",
            "",
            "    # -------- 测试背景清理 ----------",
            "    logger.info(\"开始清理测试背景\")",
        ])

        # 添加teardown代码
        if teardown_code:
            lines.append(teardown_code)

        lines.extend([
            f"    atf_logs('{title}测试背景清理完成', 'info')",
            "",
            "# Test configuration",
            "def pytest_configure(config):",
            "    \"\"\"Configure pytest with custom settings\"\"\"",
            "    config.addinivalue_line(",
            "        \"markers\", \"slow: marks tests as slow (deselect with '-m \\\"not slow\\\"')\"",
            "    )",
            "    config.addinivalue_line(",
            "        \"markers\", \"integration: marks tests as integration tests\"",
            "    )",
            "",
            "def pytest_html_report_title(report):",
            f"    return \"Test Report - {title}\""
        ])

        return "\n".join(lines)

    def _generate_topology_description(self, topology: Dict) -> str:
        """生成组网描述字符串

        Args:
            topology: 拓扑信息

        Returns:
            组网描述字符串
        """
        devices = topology.get('devices', [])
        connections = topology.get('connections', [])

        # 提取设备名称
        device_names = []
        for device in devices:
            mapped_name = device.get('mapped', device.get('name', 'Unknown'))
            device_names.append(mapped_name)

        if not device_names:
            return "未定义组网"

        # 生成描述
        if len(device_names) == 2:
            return f"{device_names[0]}与{device_names[1]}通过{topology.get('protocol_type', '路由协议')}建立连接"
        else:
            return f"{', '.join(device_names[:3])}等{len(device_names)}台设备组成{topology.get('protocol_type', '网络')}"

    def generate_conftest(self, test_scenario: str, network_topology: str,
                         device_info: str, tester_info: str,
                         test_commands: Dict[str, Any],
                         output_dir: str = ".") -> str:
        """生成conftest.py文件 - 保留兼容性接口

        Deprecated: 请使用 generate() 方法
        """
        # 构造example和topology
        example = {
            'title': test_scenario,
            'commands': test_commands.get('setup', [])
        }

        topology = {
            'protocol_type': 'unknown',
            'devices': [],
            'connections': []
        }

        return self.generate(example, topology, output_dir)

    def get_conftest_content(self, test_scenario: str, network_topology: str,
                            device_info: str, tester_info: str,
                            test_commands: Dict[str, Any]) -> str:
        """获取conftest内容 - 保留兼容性接口

        Deprecated: 请使用 generate() 方法
        """
        # 构造example和topology
        example = {
            'title': test_scenario,
            'commands': test_commands.get('setup', [])
        }

        topology = {
            'protocol_type': 'unknown',
            'devices': [],
            'connections': []
        }

        setup_code = self._generate_basic_setup()
        teardown_code = self._generate_basic_teardown()

        return self._assemble_conftest(example, topology, setup_code, teardown_code)

    def _generate_basic_setup(self) -> str:
        """生成基础setup代码"""
        return """
    # TODO: 添加测试背景搭建代码
    pass
"""

    def _generate_basic_teardown(self) -> str:
        """生成基础teardown代码"""
        return """
    # TODO: 添加测试背景清理代码
    pass
"""
