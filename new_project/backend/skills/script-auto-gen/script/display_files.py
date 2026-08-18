import os
import json

def display_testcase_files(workspace, show_content_preview=True):
    """
    展示测试点生成完成后的文件列表和摘要

    Args:
        workspace: 工作区路径
        show_content_preview: 是否显示内容预览
    

AI_FingerPrint_UUID: 20260525-jU3raiFC
"""
    print("\n" + "="*70)
    print(f"📁 测试点生成完成 - 工作区: {workspace}")
    print("="*70)

    if not os.path.exists(workspace):
        print(f"❌ 工作区不存在: {workspace}")
        return

    # 列出所有文件
    files = sorted(os.listdir(workspace))
    file_infos = []

    for f in files:
        file_path = os.path.join(workspace, f)
        if os.path.isfile(file_path):
            size = os.path.getsize(file_path)
            file_infos.append((f, size))

    # 显示文件列表
    print("\n📋 生成的文件列表:")
    if file_infos:
        for filename, size in file_infos:
            # 根据文件大小显示不同单位
            if size < 1024:
                size_str = f"{size} bytes"
            elif size < 1024 * 1024:
                size_str = f"{size/1024:.1f} KB"
            else:
                size_str = f"{size/(1024*1024):.1f} MB"

            print(f"  📄 {filename:<50} {size_str:>10}")
    else:
        print("  (无文件)")

    # 显示测试点文件摘要
    if show_content_preview:
        print("\n📝 测试点文件摘要:")

        # 检查testCase.md
        md_file = os.path.join(workspace, "testCase.md")
        if os.path.exists(md_file):
            try:
                with open(md_file, 'r', encoding='utf-8') as f:
                    lines = f.readlines()
                print(f"\n  ✓ testCase.md ({len(lines)} 行):")

                # 显示测试用例列表
                test_cases = []
                for line in lines:
                    if line.startswith('## 测试用例'):
                        # 提取用例标题
                        title = line.replace('## 测试用例', '').replace('## 测试用例：', '').strip()
                        test_cases.append(title)

                if test_cases:
                    for i, case in enumerate(test_cases[:8], 1):  # 显示前8个
                        print(f"    {i}. {case}")
                    if len(test_cases) > 8:
                        print(f"    ... (还有 {len(test_cases) - 8} 个测试用例)")
                else:
                    print("    (未找到测试用例)")
            except Exception as e:
                print(f"    ⚠️  读取失败: {e}")

        # 检查testCase.json
        json_file = os.path.join(workspace, "testCase.json")
        if os.path.exists(json_file):
            try:
                with open(json_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                test_cases = data.get("test_cases", [])
                print(f"\n  ✓ testCase.json: {len(test_cases)} 个测试点")
            except Exception as e:
                print(f"\n  ⚠️  testCase.json 读取失败: {e}")

        # 检查Agent日志
        log_file = os.path.join(workspace, "stream_generate_testcase_response_log.json")
        if os.path.exists(log_file):
            log_size = os.path.getsize(log_file)
            print(f"\n  ✓ Agent日志文件: {log_size/1024:.1f} KB")

        # 检查README
        readme_file = os.path.join(workspace, "README.md")
        if os.path.exists(readme_file):
            with open(readme_file, 'r', encoding='utf-8') as f:
                readme_lines = len(f.readlines())
            print(f"\n  ✓ README.md: {readme_lines} 行")

    print("\n" + "="*70 + "\n")

def get_file_tree(workspace, max_depth=3):
    """
    生成工作区的文件树结构

    Args:
        workspace: 工作区路径
        max_depth: 最大显示深度

    Returns:
        str: 文件树字符串
    """
    lines = []
    lines.append(f"📂 {workspace}")

    def _build_tree(path, prefix="", depth=0):
        if depth > max_depth:
            return

        try:
            items = sorted(os.listdir(path))
        except:
            return

        for i, item in enumerate(items):
            item_path = os.path.join(path, item)
            is_last = (i == len(items) - 1)

            if os.path.isdir(item_path):
                connector = "└── " if is_last else "├── "
                lines.append(f"{prefix}{connector}📁 {item}/")
                new_prefix = prefix + ("    " if is_last else "│   ")
                _build_tree(item_path, new_prefix, depth + 1)
            elif os.path.isfile(item_path):
                connector = "└── " if is_last else "├── "
                lines.append(f"{prefix}{connector}📄 {item}")

    _build_tree(workspace)
    return "\n".join(lines)


if __name__ == "__main__":
    # 测试
    import sys
    if len(sys.argv) > 1:
        workspace = sys.argv[1]
    else:
        workspace = "/home/h16540/project/h16540/project/h1654001/BGP Add-Path配置"

    display_testcase_files(workspace)

    # 显示文件树
    print("\n🌳 文件树结构:")
    print("-" * 70)
    print(get_file_tree(workspace))
    print("-" * 70)
