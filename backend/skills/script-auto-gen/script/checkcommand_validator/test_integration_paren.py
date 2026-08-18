"""
括号匹配集成测试

使用真实脚本测试修复后的 CheckCommand API 校验功能

AI_FingerPrint_UUID: 20260522-i87nDAF1
"""

import os
from checkcommand_validator import CheckCommandValidator


def test_real_world_ospfv3_case():
    """真实 OSPv3 测试用例"""
    # 这是引发误报的真实代码片段
    content = """
class TestOspfv3AsbrSummaryTag:
    def test_step_2_verify_lsdb_tag(self):
        atf_wait('等待OSPFv3路由收敛', 5)

        gl.DUT2.CheckCommand('验证DUT2的OSPFv3 LSDB中ASE(Type-5) LSA：Link state ID为FC00::/16且Tag值为200',
            cmd=f'display ospfv3 {self.ospfv3_process_id} lsdb external {self.summary_prefix} {self.summary_mask_len}',
            expect=['Link state ID: FC00::/16', 'Tag: 200'],
            is_strict=False,
            stop_max_attempt=3,
            wait_fixed=2)
    """

    validator = CheckCommandValidator(auto_fix_level='none')
    issues = validator.detector.detect(content)

    # 不应该检测到 missing_cmd_parameter 错误
    missing_cmd = [i for i in issues if i.type == 'missing_cmd_parameter']
    assert len(missing_cmd) == 0, f"不应该误报 missing_cmd_parameter，但检测到: {missing_cmd}"


def test_real_ospfv3_full_script():
    """完整的 OSPv3 测试脚本"""
    # 读取真实脚本文件（可配置）
    test_script_path = os.path.expanduser("~/project/jiaoben_0520_ospfv3_1/TC004/test_tc004.py")

    # 支持通过环境变量覆盖
    if "TEST_SCRIPT_PATH" in os.environ:
        test_script_path = os.environ["TEST_SCRIPT_PATH"]

    try:
        with open(test_script_path) as f:
            content = f.read()
    except FileNotFoundError:
        print(f"跳过测试：文件未找到: {test_script_path}")
        return

    validator = CheckCommandValidator(auto_fix_level='none')
    issues = validator.detector.detect(content)

    # 不应该检测到 missing_cmd_parameter 错误
    missing_cmd = [i for i in issues if i.type == 'missing_cmd_parameter']
    assert len(missing_cmd) == 0, f"不应该误报 missing_cmd_parameter，但检测到: {missing_cmd}"

    # 验证应该检测到的问题（如果有的话）
    print(f"检测到的问题数: {len(issues)}")
    if issues:
        for issue in issues:
            print(f"  - {issue.type} (Line {issue.line_number}): {issue.message}")