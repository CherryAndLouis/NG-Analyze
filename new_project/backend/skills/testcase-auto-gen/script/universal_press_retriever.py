#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
通用press资料检索器（适用于所有网络数通领域）

功能：
- 根据问题类型，按需检索press资料
- 只插入最相关的1-2条，每条200字符
- 通用检索策略（不限于特定协议）

AI_FingerPrint_UUID: 20260428-9nRZx8wK
"""

import sys
import os

# 导入press资料检索系统
skill_path = "/home/h16540/.claude/skills/test-script-generate/script"
if skill_path not in sys.path:
    sys.path.insert(0, skill_path)

try:
    from data_search_h3c_example import search_code
    PRESS_SEARCH_AVAILABLE = True
except ImportError as e:
    print(f"⚠️  press资料检索系统导入失败: {e}")
    PRESS_SEARCH_AVAILABLE = False


class UniversalPressRetriever:
    """
    通用press资料检索器（适用于所有网络数通领域）

    功能：
    1. 根据问题类型，检索相关press资料（通用策略）
    2. 只返回前1-2条，每条截取200字符
    3. 支持所有press资料索引（press_config_des, cmd_ke, v9_press_example等）
    """

    def __init__(self):
        """初始化检索器"""
        self.available = PRESS_SEARCH_AVAILABLE

    def retrieve_by_issue_type(self, issue_type: str, module_name: str) -> list:
        """
        根据问题类型，检索相关press资料（通用策略）

        参数:
            issue_type: 问题类型（自动识别）
            module_name: 模块名称

        返回:
            相关press资料片段（1-2条，每条200字符）
        """
        if not self.available:
            print(f"⚠️  press资料检索系统不可用")
            return []

        # 通用检索策略（不限于特定协议）

        # 策略1：根据问题类型，选择索引和关键词
        index, query = self._build_search_query(issue_type, module_name)

        # 检索
        try:
            results = search_code(index, query)

            # 只返回前1-2条，每条截取200字符
            if results:
                formatted_results = []
                for r in results[:2]:  # 只取前2条
                    formatted_results.append({
                        'content': r['content'][:200] if 'content' in r else str(r)[:200],
                        'title': r.get('title', '')[:100] if 'title' in r else ''
                    })
                return formatted_results
            else:
                return []

        except Exception as e:
            print(f"⚠️  press资料检索失败: {e}")
            return []

    def _build_search_query(self, issue_type: str, module_name: str) -> tuple:
        """
        构建检索查询

        参数:
            issue_type: 问题类型
            module_name: 模块名称

        返回:
            (index_name, query_string)
        """
        # 通用检索策略（根据问题类型选择索引和关键词）

        # 策略1：BFD相关
        if 'BFD' in issue_type or 'bfd' in issue_type.lower() or '检测时间' in issue_type:
            return 'press_config_des', 'BFD 检测时间 配置'

        # 策略2：LSA相关
        elif 'LSA' in issue_type or 'Link State ID' in issue_type:
            return 'press_config_des', 'OSPFv3 LSA 格式'

        # 策略3：AS-PATH相关
        elif 'AS-PATH' in issue_type:
            return 'press_config_des', 'BGP AS-PATH 属性'

        # 策略4：ACL相关
        elif 'ACL' in issue_type or '访问控制' in issue_type:
            return 'cmd_ke', 'ACL 规则 匹配'

        # 策略5：路由聚合相关
        elif '聚合' in issue_type or '汇总' in issue_type:
            return 'press_config_des', '路由聚合 配置'

        # 策略6：ECMP相关
        elif 'ECMP' in issue_type or '等价' in issue_type:
            return 'press_config_des', 'ECMP 负载均衡 配置'

        # 策略7：FRR相关
        elif 'FRR' in issue_type or '快速重路由' in issue_type:
            return 'press_config_des', 'FRR 配置'

        # 策略8：Cost相关
        elif 'Cost' in issue_type or 'cost' in issue_type.lower():
            return 'press_config_des', 'OSPFv3 Cost 计算'

        # 策略9：路由发布相关
        elif '路由发布' in issue_type or '路由引入' in issue_type:
            return 'press_config_des', '路由发布 配置'

        # 策略10：邻居相关
        elif '邻居' in issue_type or 'peer' in issue_type.lower() or 'neighbor' in issue_type.lower():
            return 'press_config_des', '协议邻居 配置'

        # 默认策略：根据模块名检索
        else:
            # 从模块名中提取关键词
            # 示例："配置OSPFv3与BFD联动" → "OSPFv3 BFD"
            keywords = module_name.replace('配置', '').replace('测试', '').split()
            query = ' '.join(keywords[:3])  # 只取前3个关键词
            return 'press_config_des', query

    def retrieve_from_json_file(self, json_file_path: str, keyword: str) -> list:
        """
        从指定的JSON文件中检索相关内容

        参数:
            json_file_path: JSON文件路径（用户入参）
            keyword: 检索关键词（如"ACL"、"destination"）

        返回:
            相关内容片段（1-2条，每条300字符）

        示例:
            retriever.retrieve_from_json_file(
                json_file_path="/home/h16540/project/h16540/test_json/OSPFv3配置.json",
                keyword="ACL destination filter-policy"
            )
        """
        import json

        try:
            # 读取JSON文件
            with open(json_file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)

            results = []

            # 遍历JSON中的所有条目
            for key, value in data.items():
                content = value.get('content', '')

                # 检索关键词匹配
                if any(kw.lower() in content.lower() for kw in keyword.split()):
                    # 提取相关段落
                    paragraphs = content.split('\n\n')

                    for para in paragraphs:
                        if any(kw.lower() in para.lower() for kw in keyword.split()):
                            # 截取相关片段（300字符）
                            snippet = para[:300]
                            results.append({
                                'content': snippet,
                                'title': value.get('title_2', key),
                                'fullpath': value.get('fullpath', ''),
                                'keyword': keyword
                            })
                            break  # 每个条目只取最相关的1段

                    if len(results) >= 2:  # 只返回前2条
                        break

            return results

        except FileNotFoundError:
            print(f"⚠️ JSON文件不存在: {json_file_path}")
            return []
        except Exception as e:
            print(f"⚠️ 从JSON文件检索失败: {e}")
            return []

    def retrieve_acl_config_example(self, json_file_path: str) -> str:
        """
        检索ACL配置示例（专门用于filter-policy场景）

        参数:
            json_file_path: OSPFv3配置.json文件路径

        返回:
            ACL配置指导字符串
        """
        # 检索ACL相关内容
        acl_results = self.retrieve_from_json_file(
            json_file_path=json_file_path,
            keyword="ACL filter-policy destination"
        )

        if not acl_results:
            # 如果没找到destination，尝试只搜索ACL
            acl_results = self.retrieve_from_json_file(
                json_file_path=json_file_path,
                keyword="ACL"
            )

        if acl_results:
            guidance = "\n**【ACL配置指导】**（来自Press文档）：\n"
            for item in acl_results:
                guidance += f"- {item['content']}\n"
                guidance += f"  来源：{item['title']}\n"

            # ⭐ 如果press资料中没有destination说明，自动补充
            has_destination = any('destination' in item['content'].lower()
                                for item in acl_results)

            if not has_destination:
                guidance += "\n⭐ **重要提示**：filter-policy过滤的是路由，因此ACL规则应匹配**路由的目的网络**（destination），而非流量的源地址（source）。\n"
                guidance += "正确示例：`rule 10 permit ipv6 destination 2001:db8:20::/35`\n"
                guidance += "错误示例：`rule 10 permit ipv6 source 2001:db8:20::/35`\n"

            return guidance

        return ""

    def extract_parameters_from_json(self, json_file_path: str, module_name: str) -> list:
        """
        从JSON文件中提取指定模块的参数列表

        参数:
            json_file_path: JSON文件路径（用户入参）
            module_name: 模块名称（如"配置OSPFv3与BFD联动"）

        返回:
            参数列表，每个参数包含name、description、example

        示例:
            retriever.extract_parameters_from_json(
                json_file_path="/home/h16540/project/h16540/test_json/OSPFv3配置.json",
                module_name="配置OSPFv3与BFD联动"
            )
        """
        import json
        import re

        try:
            # 读取JSON文件
            with open(json_file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)

            # 查找匹配的模块
            for key, value in data.items():
                if module_name in key or key in module_name:
                    content = value.get('content', '')

                    # 提取参数列表
                    parameters = []

                    # 模式1：提取命令中的参数（如 **cost-value**）
                    param_matches = re.findall(r'\*\*([a-zA-Z][-_a-zA-Z0-9]*)\*\*', content)

                    for param_name in param_matches:
                        # 提取参数描述
                        param_desc_pattern = rf'{re.escape(param_name)}.*?[:：]\s*([^\n]+?)(?=\n|\*|$)'
                        desc_match = re.search(param_desc_pattern, content)

                        parameters.append({
                            'name': param_name,
                            'description': desc_match.group(1).strip() if desc_match else '',
                            'source': value.get('title_2', key)
                        })

                    # 去重
                    seen = set()
                    unique_params = []
                    for param in parameters:
                        if param['name'] not in seen:
                            seen.add(param['name'])
                            unique_params.append(param)

                    return unique_params

            return []

        except FileNotFoundError:
            print(f"⚠️ JSON文件不存在: {json_file_path}")
            return []
        except Exception as e:
            print(f"⚠️ 从JSON文件提取参数失败: {e}")
            return []

    def retrieve_parameter_examples(self, json_file_path: str, parameter_name: str) -> list:
        """
        从JSON文件中检索指定参数的配置示例

        参数:
            json_file_path: JSON文件路径
            parameter_name: 参数名称（如"cost-value"、"inherit-cost"）

        返回:
            配置示例列表
        """
        import json

        try:
            with open(json_file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)

            examples = []

            for key, value in data.items():
                content = value.get('content', '')

                # 查找包含该参数的配置示例
                if parameter_name.lower() in content.lower():
                    # 提取包含该参数的配置步骤
                    lines = content.split('\n')

                    for i, line in enumerate(lines):
                        if parameter_name.lower() in line.lower() and '**' in line:
                            # 找到配置命令行，提取前后2行作为示例
                            start = max(0, i - 1)
                            end = min(len(lines), i + 2)
                            example = '\n'.join(lines[start:end])

                            examples.append({
                                'example': example.strip(),
                                'source': value.get('title_2', key)
                            })

                            if len(examples) >= 2:  # 只取前2个示例
                                break

                if len(examples) >= 2:
                    break

            return examples

        except Exception as e:
            print(f"⚠️ 检索参数示例失败: {e}")
            return []


# 测试代码
if __name__ == "__main__":
    # 示例测试
    retriever = UniversalPressRetriever()

    # 测试1：BFD检测时间
    print("测试1：BFD检测时间")
    results = retriever.retrieve_by_issue_type(
        issue_type="计算公式可能错误 - BFD检测时间",
        module_name="配置OSPFv3与BFD联动"
    )
    print(f"找到{len(results)}条结果")
    for r in results:
        print(f"标题: {r['title']}")
        print(f"内容: {r['content']}")
        print()

    # 测试2：路由聚合
    print("测试2：路由聚合")
    results = retriever.retrieve_by_issue_type(
        issue_type="拓扑假设不明确 - 路由聚合",
        module_name="OSPFv3 ABR路由聚合"
    )
    print(f"找到{len(results)}条结果")
    for r in results:
        print(f"标题: {r['title']}")
        print(f"内容: {r['content']}")
        print()
