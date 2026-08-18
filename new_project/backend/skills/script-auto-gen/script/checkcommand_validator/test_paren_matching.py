"""
括号匹配功能单元测试

测试 _find_checkcommand_calls 方法对各种括号嵌套场景的处理


AI_FingerPrint_UUID: 20260522-ny8oFVnu
"""

import pytest
from checkcommand_validator.rules.base import DetectionRule
from checkcommand_validator.models import Issue, IssueSeverity


class TestRule(DetectionRule):
    """测试用的具体规则类"""
    def get_rule_name(self) -> str:
        return "test_rule"

    def detect(self, script_content: str) -> list[Issue]:
        return []


class TestParenMatching:
    """括号匹配功能测试"""

    def test_no_paren_in_description(self):
        """描述中无括号"""
        content = "gl.DUT.CheckCommand('测试路由', cmd='display ospf')"
        rule = TestRule()
        calls = rule._find_checkcommand_calls(content)
        assert len(calls) == 1
        assert 'cmd=' in calls[0]['content']

    def test_single_level_paren(self):
        """单层括号"""
        content = "gl.DUT.CheckCommand('验证(Type-5)', cmd='display ospf')"
        rule = TestRule()
        calls = rule._find_checkcommand_calls(content)
        assert len(calls) == 1
        assert 'cmd=' in calls[0]['content']
        assert calls[0]['content'].endswith(')')

    def test_multiple_level_paren(self):
        """多层括号"""
        content = "gl.DUT.CheckCommand('测试((Type-5))', cmd='display ospf')"
        rule = TestRule()
        calls = rule._find_checkcommand_calls(content)
        assert len(calls) == 1
        assert 'cmd=' in calls[0]['content']

    def test_paren_in_string_list(self):
        """expect 列表中的括号"""
        content = """gl.DUT.CheckCommand('测试',
            cmd='display ospf',
            expect=['State: Full', 'Type: 5'])"""
        rule = TestRule()
        calls = rule._find_checkcommand_calls(content)
        assert len(calls) == 1
        assert 'cmd=' in calls[0]['content']
        assert 'expect=' in calls[0]['content']

    def test_multiline_formatting(self):
        """多行格式化"""
        content = """gl.DUT.CheckCommand(
            '验证OSPF邻居状态',
            cmd='display ospf peer',
            expect=['State: Full']
        )"""
        rule = TestRule()
        calls = rule._find_checkcommand_calls(content)
        assert len(calls) == 1
        assert 'cmd=' in calls[0]['content']

    def test_fstring_with_paren(self):
        """f-string 中的括号"""
        content = """gl.DUT.CheckCommand('测试',
            cmd=f'display ospf {ospf_id} peer',
            expect=[f'Router ID: {router_id}'])"""
        rule = TestRule()
        calls = rule._find_checkcommand_calls(content)
        assert len(calls) == 1
        assert 'cmd=' in calls[0]['content']

    def test_multiple_calls(self):
        """多个调用"""
        content = """
gl.DUT1.CheckCommand('测试1', cmd='cmd1')
gl.DUT2.CheckCommand('测试(Type-5)', cmd='cmd2')
gl.DUT3.CheckCommand('测试3', cmd='cmd3')
"""
        rule = TestRule()
        calls = rule._find_checkcommand_calls(content)
        assert len(calls) == 3
        for call in calls:
            assert 'cmd=' in call['content']

    def test_incomplete_call(self):
        """不完整的调用（缺少右括号）"""
        content = "gl.DUT.CheckCommand('测试', cmd='display ospf'"
        rule = TestRule()
        calls = rule._find_checkcommand_calls(content)
        assert len(calls) == 0

    def test_missing_cmd_parameter(self):
        """缺少 cmd 参数（应该被检测）"""
        content = "gl.DUT.CheckCommand('测试')"
        rule = TestRule()
        calls = rule._find_checkcommand_calls(content)
        assert len(calls) == 1
        assert 'cmd=' not in calls[0]['content']

    def test_paren_in_ipv6_address(self):
        """IPv6 地址中的括号"""
        content = "gl.DUT.CheckCommand('验证FC00::/16路由', cmd='display ipv6 routing-table')"
        rule = TestRule()
        calls = rule._find_checkcommand_calls(content)
        assert len(calls) == 1
        assert 'cmd=' in calls[0]['content']

    def test_real_ospfv3_case(self):
        """真实的 OSPv3 测试用例"""
        content = """gl.DUT2.CheckCommand('验证DUT2的OSPFv3 LSDB中ASE(Type-5) LSA：Link state ID为FC00::/16且Tag值为200',
    cmd=f'display ospfv3 {ospfv3_process_id} lsdb external {summary_prefix} {summary_mask_len}',
    expect=['Link state ID: FC00::/16', 'Tag: 200'],
    is_strict=False,
    stop_max_attempt=3,
    wait_fixed=2)"""
        rule = TestRule()
        calls = rule._find_checkcommand_calls(content)
        assert len(calls) == 1
        assert 'cmd=' in calls[0]['content']
        assert 'expect=' in calls[0]['content']
        # 验证完整匹配
        assert calls[0]['content'].startswith("gl.DUT2.CheckCommand")
        assert calls[0]['content'].endswith("wait_fixed=2)")