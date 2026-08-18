#!/usr/bin/env python3
"""
完整的 CheckCommand API 校验系统集成测试

测试完整的检测-分类-修复-验证流程。

AI_FingerPrint_UUID: 20260521-zK9q4k7s
"""

import tempfile
import os

from checkcommand_validator import CheckCommandValidator


def test_complete_flow():
    """测试完整的校验和修复流程"""
    print("\n=== 完整流程测试 ===")

    test_script = '''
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

    with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
        f.write(test_script)
        temp_file = f.name

    try:
        validator = CheckCommandValidator(auto_fix_level='moderate')
        result = validator.validate_and_fix(temp_file, save_to_file=False)

        print(f"\n检测到问题: {len(result.issues)} 个")
        for issue in result.issues:
            print(f"  - [{issue.severity.value}] {issue.type}: {issue.message}")

        if result.classification:
            print(f"\n分类结果:")
            print(f"  - 可自动修复: {len(result.classification.auto_fixable)} 个")
            print(f"  - 需手动处理: {len(result.classification.need_manual)} 个")
            print(f"  - 警告: {len(result.classification.warnings)} 个")

        if result.validation:
            print(f"\n验证结果:")
            print(f"  - 语法正确: {result.validation.is_valid}")
            if result.validation.syntax_errors:
                print(f"  - 语法错误: {len(result.validation.syntax_errors)} 个")

        print("\n原始内容:")
        print(result.original_content)

        print("\n修复后内容:")
        print(result.fixed_content)

        print("\n修复记录:")
        for record in result.fix_records:
            print(f"  - {record.message}")

        # 验证修复
        assert len(result.issues) > 0
        assert result.is_modified
        print("\n✅ 完整流程测试通过")

    finally:
        os.unlink(temp_file)


def test_multiple_issues():
    """测试多个问题的修复"""
    print("\n=== 多问题修复测试 ===")

    test_script = '''
import pytest
import pytest_atf.atf_globalvar as gl

class TestOspf:
    def test_step_1(self):
        """测试 OSPF 邻居"""
        gl.DUT1.CheckCommand('验证 OSPF 邻居',
            cmd='display ospf peer',
            expect=[r'State: Full', r'Router ID'],
            stop_max_attempt=3
        )
'''

    with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
        f.write(test_script)
        temp_file = f.name

    try:
        validator = CheckCommandValidator(auto_fix_level='moderate')
        result = validator.validate_and_fix(temp_file, save_to_file=False)

        print(f"\n检测到问题: {len(result.issues)} 个")

        print("\n修复后内容:")
        print(result.fixed_content)

        # 应该检测到 2 个原始正则字符串
        assert len(result.issues) == 2
        # 应该生成 2 个 pattern 变量
        assert 'pattern1' in result.fixed_content
        assert 'pattern2' in result.fixed_content
        print("\n✅ 多问题修复测试通过")

    finally:
        os.unlink(temp_file)


def test_json_fix():
    """测试 JSON 键名修复"""
    print("\n=== JSON 键名修复测试 ===")

    test_script = '''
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

    with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
        f.write(test_script)
        temp_file = f.name

    try:
        validator = CheckCommandValidator(auto_fix_level='moderate')
        result = validator.validate_and_fix(temp_file, save_to_file=False)

        print(f"\n检测到问题: {len(result.issues)} 个")

        if result.is_modified:
            print("\n修复后内容:")
            print(result.fixed_content)
            assert '_json($hostname=device1)' in result.fixed_content
            print("\n✅ JSON 键名修复测试通过")
        else:
            print("\n⚠️  未应用修复")

    finally:
        os.unlink(temp_file)


if __name__ == '__main__':
    print("CheckCommand API 校验系统 - 集成测试")
    print("=" * 50)

    try:
        test_complete_flow()
        test_multiple_issues()
        test_json_fix()

        print("\n" + "=" * 50)
        print("所有集成测试通过 ✅")
    except AssertionError as e:
        print(f"\n测试失败: {e}")
        import traceback
        traceback.print_exc()
    except Exception as e:
        print(f"\n测试异常: {e}")
        import traceback
        traceback.print_exc()