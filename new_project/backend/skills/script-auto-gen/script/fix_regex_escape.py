#!/usr/bin/env python3
r"""
修复脚本：修正生成的测试脚本中的正则表达式转义问题

问题：
  expect=['State\\s*:\\s*Up']  # 错误：字面量字符串
  expect=[r'State\s*:\s*Up']   # 正确：正则表达式

修复策略：
1. 查找所有 test_*.py 文件
2. 检测 expect 参数中的双反斜杠
3. 替换为原始字符串（r'...'）
4. 备份原文件

作者：Claude
日期：2026-03-20

AI_FingerPrint_UUID: 20260320-2a6cxRr3
"""

import os
import re
import glob
import shutil
from pathlib import Path


def fix_regex_in_file(file_path: str) -> bool:
    """修复单个文件中的正则表达式转义问题"""

    # 读取文件
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
    except Exception as e:
        print(f"  ❌ 读取文件失败: {e}")
        return False

    # 检测是否需要修复
    if "expect=[r'" in content or 'expect=[r"' in content:
        # 已经使用了原始字符串，跳过
        return False

    # 备份文件
    backup_path = file_path + '.backup_before_regex_fix'
    try:
        shutil.copy2(file_path, backup_path)
    except Exception as e:
        print(f"  ⚠️  备份失败: {e}")

    # 修复策略1: expect=['xxx\\s*xxx'] → expect=[r'xxx\s*xxx']
    # 匹配 expect 参数中的列表
    pattern1 = r"expect=\[(\[?['\"])([^'\"]*?\\\\[sSdDwWbB][^'\"]*?)(['\"]\]?)"

    def replace_with_raw_string(match):
        quote_start = match.group(1)  # [' 或 ["
        content = match.group(2)      # 中间的内容（包含双反斜杠）
        quote_end = match.group(3)    # '] 或 "]

        # 将双反斜杠替换为单反斜杠
        content_fixed = content.replace('\\\\', '\\')

        # 使用原始字符串
        if quote_start.startswith("["):
            # 列表形式：expect=['...']
            return f"expect=[r'{content_fixed}']"
        else:
            # 其他形式
            return f"expect=[r'{content_fixed}']"

    content_fixed = re.sub(pattern1, replace_with_raw_string, content)

    # 修复策略2: 处理更复杂的情况，expect=[f'...'] 中的双反斜杠
    # 但不修复 f-string 中的转义，因为那可能是故意的

    # 检查是否有变化
    if content == content_fixed:
        return False

    # 写入文件
    try:
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content_fixed)
        print(f"  ✅ 已修复: {file_path}")
        return True
    except Exception as e:
        print(f"  ❌ 写入文件失败: {e}")
        return False


def scan_and_fix(root_dir: str):
    """扫描并修复所有测试脚本"""

    print(f"\n{'='*80}")
    print(f"🔧 修复正则表达式转义问题")
    print(f"{'='*80}\n")

    print(f"📂 扫描目录: {root_dir}\n")

    # 查找所有 test_*.py 文件
    pattern = os.path.join(root_dir, "**", "test_*.py")
    test_files = glob.glob(pattern, recursive=True)

    if not test_files:
        print(f"  ⚠️  未找到任何 test_*.py 文件")
        return

    print(f"  📋 找到 {len(test_files)} 个测试脚本\n")

    fixed_count = 0
    skipped_count = 0

    for file_path in test_files:
        print(f"  处理: {os.path.relpath(file_path, root_dir)}")

        if fix_regex_in_file(file_path):
            fixed_count += 1
        else:
            skipped_count += 1

    print(f"\n{'='*80}")
    print(f"📊 修复总结")
    print(f"{'='*80}")
    print(f"总文件数: {len(test_files)}")
    print(f"已修复: {fixed_count}")
    print(f"已跳过: {skipped_count}")
    print(f"{'='*80}\n")


def main():
    """主函数"""

    import argparse

    parser = argparse.ArgumentParser(
        description="修复测试脚本中的正则表达式转义问题"
    )
    parser.add_argument(
        "--root-dir",
        required=True,
        help="测试脚本根目录"
    )

    args = parser.parse_args()

    # 扫描并修复
    scan_and_fix(args.root_dir)


if __name__ == "__main__":
    main()
