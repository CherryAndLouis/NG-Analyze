import json
import re
import os

def read_testCase(file_path):
    """
    读取测试点文件，支持JSON和Markdown格式

    Args:
        file_path: 测试点文件路径（期望.json，但也可以是.md）

    Returns:
        list: 测试点列表
    
AI_FingerPrint_UUID: 20260306-gp7a5I3U
"""
    # 尝试读取JSON格式
    if os.path.exists(file_path):
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                data = json.load(file)
            return data["test_cases"]
        except Exception as e:
            print(f"JSON格式读取失败: {e}")

    # 尝试读取Markdown格式
    md_file_path = file_path.replace('.json', '.md')
    if os.path.exists(md_file_path):
        try:
            with open(md_file_path, 'r', encoding='utf-8') as file:
                content = file.read()
            return parse_testcase_from_md(content)
        except Exception as e:
            print(f"Markdown格式读取失败: {e}")

    print(f"错误: 找不到测试点文件 {file_path} 或 {md_file_path}")
    return None

def parse_testcase_from_md(content):
    """
    从Markdown内容中提取测试点，支持多种格式

    Args:
        content: Markdown文件内容

    Returns:
        list: 测试点列表

    支持的格式：
    1. ### TC-XX: 标题 (表格格式)
    2. ## 测试用例X：标题
    3. ### 测试用例X：标题
    4. 测试用例清单格式
    """
    test_cases = []

    # 方法1: 尝试提取 TC-XX 格式（表格格式）
    pattern_tc = r'### TC-(\d+)[：:]\s*(.+?)(?=### TC-|\Z)'
    matches_tc = re.findall(pattern_tc, content, re.DOTALL)

    if matches_tc:
        print(f"✓ 检测到 TC-XX 格式，找到 {len(matches_tc)} 个测试用例")
        for tc_num, match_content in matches_tc:
            # 提取标题
            title_match = re.search(r'### TC-' + tc_num + r'[：:]\s*(.+?)(?=\n|$)', match_content)
            title = title_match.group(1).strip() if title_match else f"TC-{tc_num}"

            # 提取测试目的
            purpose_match = re.search(r'\|\s*\*\*测试目的\*\*\s*\|\s*([^\||]+)', match_content)
            purpose = purpose_match.group(1).strip() if purpose_match else title

            # 提取预期结果
            expected_match = re.search(r'\|\s*\*\*预期结果\*\*\s*\|\s*([^\|]+)', match_content)
            expected = expected_match.group(1).strip() if expected_match else ""

            test_case = {
                "id": f"test_case_{int(tc_num)-1}",
                "title": title,
                "purpose": purpose,
                "test_file": f"test_case_{int(tc_num)-1}.py",
                "content": match_content.strip(),
                "expected": expected
            }
            test_cases.append(test_case)

        if test_cases:
            return test_cases

    # 方法2: 尝试提取 ### 测试用例X：标题 格式
    pattern_hash3 = r'### 测试用例(\d+)[：:]\s*(.+?)(?=\n###|\n##|\Z)'
    matches_hash3 = re.findall(pattern_hash3, content, re.DOTALL)

    if matches_hash3:
        print(f"✓ 检测到 ### 测试用例X 格式，找到 {len(matches_hash3)} 个测试用例")
        for test_num, match_content in matches_hash3:
            title = match_content.strip().split('\n')[0]

            test_case = {
                "id": f"test_case_{int(test_num)-1}",
                "title": title,
                "purpose": title,
                "test_file": f"test_case_{int(test_num)-1}.py",
                "content": match_content.strip()
            }
            test_cases.append(test_case)

        if test_cases:
            return test_cases

    # 方法3: 尝试提取 ## 测试用例X：标题 格式
    pattern_hash2 = r'## 测试用例(\d+)[：:]\s*(.+?)(?=\n##|\n#{1,3}|\Z)'
    matches_hash2 = re.findall(pattern_hash2, content, re.DOTALL)

    if matches_hash2:
        print(f"✓ 检测到 ## 测试用例X 格式，找到 {len(matches_hash2)} 个测试用例")
        for test_num, match_content in matches_hash2:
            title = match_content.strip().split('\n')[0]

            test_case = {
                "id": f"test_case_{int(test_num)-1}",
                "title": title,
                "purpose": title,
                "test_file": f"test_case_{int(test_num)-1}.py",
                "content": match_content.strip()
            }
            test_cases.append(test_case)

        if test_cases:
            return test_cases

    # 方法4: 尝试提取 "测试用例X:" 格式（不在标题中）
    pattern_inline = r'(?:^|\n)测试用例\s*(\d+)[:：]\s*(.+?)(?=\n测试用例\d+|\n#{1,3}|\Z)'
    matches_inline = re.findall(pattern_inline, content, re.DOTALL)

    if matches_inline:
        print(f"✓ 检测到内联测试用例格式，找到 {len(matches_inline)} 个测试用例")
        for test_num, match_content in matches_inline:
            lines = match_content.strip().split('\n')
            title = lines[0] if lines else f"测试用例{test_num}"

            test_case = {
                "id": f"test_case_{int(test_num)-1}",
                "title": title,
                "purpose": title,
                "test_file": f"test_case_{int(test_num)-1}.py",
                "content": match_content.strip()
            }
            test_cases.append(test_case)

        if test_cases:
            return test_cases

    # 如果所有方法都失败，尝试从"测试用例清单"中提取
    if "测试用例清单" in content:
        print("✓ 检测到测试用例清单格式")
        # 提取清单中的所有测试用例
        all_sections = re.split(r'###\s+', content)
        test_cases_from_list = []
        for section in all_sections:
            if '测试用例' in section or 'TC-' in section:
                # 提取标题行
                first_line = section.strip().split('\n')[0]
                if first_line:
                    test_cases_from_list.append({
                        "id": f"test_case_{len(test_cases_from_list)}",
                        "title": first_line,
                        "purpose": first_line,
                        "test_file": f"test_case_{len(test_cases_from_list)}.py",
                        "content": section.strip()
                    })
        if test_cases_from_list:
            print(f"✓ 从清单中提取到 {len(test_cases_from_list)} 个测试用例")
            return test_cases_from_list

    # 如果所有格式都不匹配
    if not test_cases:
        print("⚠ 警告: 未能从Markdown中提取到测试点")
        print("尝试的分段格式：")
        print("  1. ### TC-XX: 标题")
        print("  2. ### 测试用例X：标题")
        print("  3. ## 测试用例X：标题")
        print("  4. 内联测试用例X: 标题")
        print(f"内容长度: {len(content)} 字符")
        # 打印前200个字符用于调试
        print(f"内容预览: {content[:200]}")
        # 返回一个默认的测试点
        test_cases.append({
            "id": "test_case_0",
            "title": "默认测试用例",
            "purpose": "从markdown内容生成",
            "test_file": "test_case_0.py",
            "content": content[:1000]
        })

    return test_cases
