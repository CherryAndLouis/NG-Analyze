#!/usr/bin/env python3
"""
CheckCommand API 校验系统 - 测试脚本

测试基本的检测和修复功能。

AI_FingerPrint_UUID: 20260521-SYoJ2Xq0
"""

import tempfile
import os

# 测试脚本 1: 原始正则字符串
test_script_1 = '''
import pytest
import pytest_atf.atf_globalvar as gl

class TestOspf:
    def test_step_1(self):
        """测试 OSPF 邻居"""
        gl.DUT1.CheckCommand('验证 OSPF 邻居',
            cmd='display ospf peer',
            expect=[r'State: Full'],
            stop_max_attempt=3,
            wait_fixed=2
        )
'''

# 测试脚本 2: _json 键名格式错误
test_script_2 = '''
import pytest
import pytest_atf.atf_globalvar as gl

class TestJson:
    def test_step_1(self):
        """测试 JSON 验证"""
        gl.DUT1.CheckCommand('验证主机名',
            cmd='show running-config',
            expect=['_json(hostname=device1)'],
            stop_max_attempt=3
        )
'''

# 测试脚本 3: _range 包含小数
test_script_3 = '''
import pytest
import pytest_atf.atf_globalvar as gl

class TestRange:
    def test_step_1(self):
        """测试范围验证"""
        gl.DUT1.CheckCommand('验证统计信息',
            cmd='display interface',
            expect=['_group(Input:, sum _range(270.5, 280.5), flag=indent)'],
            stop_max_attempt=3
        )
'''


def test_raw_regex_detection():
    """测试原始正则字符串检测"""
    print("\n=== 测试 1: 原始正则字符串检测 ===")

    from checkcommand_validator import CheckCommandValidator

    # 创建临时文件
    with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
        f.write(test_script_1)
        temp_file = f.name

    try:
        validator = CheckCommandValidator(auto_fix_level='moderate')
        result = validator.validate_and_fix(temp_file, save_to_file=False)

        print(f"检测到问题: {len(result.issues)} 个")
        for issue in result.issues:
            print(f"  - {issue.type}: {issue.message}")

        # 验证检测到原始正则字符串问题
        assert len(result.issues) > 0
        assert any(i.type == 'raw_regex_string' for i in result.issues)
        print("✅ 原始正则字符串检测通过")

    finally:
        os.unlink(temp_file)


def test_json_key_format_detection():
    """测试 JSON 键名格式检测"""
    print("\n=== 测试 2: JSON 键名格式检测 ===")

    from checkcommand_validator import CheckCommandValidator

    with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
        f.write(test_script_2)
        temp_file = f.name

    try:
        validator = CheckCommandValidator(auto_fix_level='moderate')
        result = validator.validate_and_fix(temp_file, save_to_file=False)

        print(f"检测到问题: {len(result.issues)} 个")
        for issue in result.issues:
            print(f"  - {issue.type}: {issue.message}")

        # 验证检测到 JSON 键名格式错误
        assert len(result.issues) > 0
        assert any(i.type == 'json_key_format' for i in result.issues)
        print("✅ JSON 键名格式检测通过")

    finally:
        os.unlink(temp_file)


def test_range_decimal_detection():
    """测试 Range 小数检测"""
    print("\n=== 测试 3: Range 小数检测 ===")

    from checkcommand_validator import CheckCommandValidator

    with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
        f.write(test_script_3)
        temp_file = f.name

    try:
        validator = CheckCommandValidator(auto_fix_level='moderate')
        result = validator.validate_and_fix(temp_file, save_to_file=False)

        print(f"检测到问题: {len(result.issues)} 个")
        for issue in result.issues:
            print(f"  - {issue.type}: {issue.message}")

        # 验证检测到 Range 小数错误
        assert len(result.issues) > 0
        assert any(i.type == 'range_decimal' for i in result.issues)
        print("✅ Range 小数检测通过")

    finally:
        os.unlink(temp_file)


def test_no_issues():
    """测试无问题的情况"""
    print("\n=== 测试 4: 无问题的情况 ===")

    from checkcommand_validator import CheckCommandValidator

    clean_script = '''
import pytest
import pytest_atf.atf_globalvar as gl

class TestClean:
    def test_step_1(self):
        """测试验证"""
        gl.DUT1.CheckCommand('验证配置',
            cmd='display interface',
            expect=['Interface', 'State'],
            stop_max_attempt=3
        )
'''

    with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
        f.write(clean_script)
        temp_file = f.name

    try:
        validator = CheckCommandValidator(auto_fix_level='moderate')
        result = validator.validate_and_fix(temp_file, save_to_file=False)

        print(f"检测到问题: {len(result.issues)} 个")

        # 验证没有问题
        assert len(result.issues) == 0
        assert result.success
        print("✅ 无问题检测通过")

    finally:
        os.unlink(temp_file)


if __name__ == '__main__':
    print("CheckCommand API 校验系统 - 功能测试")
    print("=" * 50)

    try:
        test_raw_regex_detection()
        test_json_key_format_detection()
        test_range_decimal_detection()
        test_no_issues()

        print("\n" + "=" * 50)
        print("所有测试通过 ✅")
    except AssertionError as e:
        print(f"\n测试失败: {e}")
        import traceback
        traceback.print_exc()
    except Exception as e:
        print(f"\n测试异常: {e}")
        import traceback
        traceback.print_exc()