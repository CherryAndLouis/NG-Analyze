# -*- coding: utf-8 -*-
# ++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++
# Copyright (c) 2025 - 2025 keymou, Inc. All Rights Reserved
#
# @File         : command_parse.py
# @Description  : 原始命令行解析器：将 cmdtree 中原始命令行遵循命令行约束估算子命令组合个数、拆分输出为多个子命令行组合；
#                 命令行参数解析器：解析命令行参数占位符并支持实例化（支持参数组）
# @Author       : keymou
# @Time         : 2025/4/28 15:53
# @IDE          : PyCharm
# ++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++

import math
import ipaddress
import itertools
import re
import shlex
from collections import OrderedDict
from dataclasses import dataclass, asdict
from datetime import date, datetime
from typing import Any, List, Dict, Optional, Tuple, Union



@dataclass
class CommandNode:
    """
    节点数据结构，描述解析后的括号内内容
    

    AI_FingerPrint_UUID: 20260421-pZ9cct8h
    """

    node_type: str  # "mandatory" 或 "optional"
    options: List[Any]  # 每个选项为解析后的 parts 列表
    modifier: Optional[Union[str, Tuple[str, int, int], Tuple[int, int]]] = (
        None  # 修饰符
    )


class CommandParse:
    """
    命令行解析增强：
    将 cmdtree 中原始命令行遵循命令行约束估算子命令组合个数、拆分输出为多个子命令行组合
    """

    _BUILTIN_PLACEHOLDERS = (
        "DATE",
        "ENSTRING",
        "HEX",
        "H-H-H",
        "INTEGER",
        "ISTRING",
        "STRING",
        "TIME",
        "TEXT",
        "X.X.X.X",
        "X:X::X:X",
    )
    # 解析缓存：键为命令字符串，值为解析后的 parts 和 keywords，使用 OrderedDict 实现LRU
    _parse_cache = OrderedDict()  # 缓存parts
    _keyword_cache = OrderedDict()  # 缓存keywords
    _MAX_CACHE_SIZE = 100  # 最大缓存条目数

    def __init__(self, raw_command: str, threshold: int = 100, auto_flag: bool = True):
        """
        初始化
        :param raw_command: 原始命令行， 如"session log enable { ipv4 | ipv6 } [ acl INTEGER<2000-3999> ] { inbound | outbound }"
        :param threshold: 允许的最大组合数
        :param auto_flag: 初始化时自动将原始命令行解析为结构化列表，若设置为FALSE，则后续需要手动调用 parse_command 方法
        """
        self._allow_max_length = 1000
        self.raw_command = raw_command
        self._threshold = threshold
        self._auto_flag = auto_flag
        self._parts = []
        if auto_flag:
            self._parts = self.parse_command()

    @property
    def parts(self):
        return self._parts

    @property
    def max_length(self):
        return self._allow_max_length

    @max_length.setter
    def max_length(self, allow_max_length: int):
        self._allow_max_length = allow_max_length

    @property
    def threshold(self):
        return self._threshold

    @threshold.setter
    def threshold(self, threshold: int):
        self._threshold = threshold

    @classmethod
    def set_cache_size(cls, size: int):
        """
        设置最大缓存条目数
        :param size:
        :return:
        """
        cls._MAX_CACHE_SIZE = size

    def _update_cache(self, cache: OrderedDict, key: str, value: Any):
        """
        更新缓存，维护LRU策略
        :param cache:
        :param key:
        :param value:
        :return:
        """
        if key in cache:
            # 移动现有键到末尾表示最近使用
            cache.move_to_end(key)
        else:
            # 插入新键并检查大小
            cache[key] = value
            if len(cache) > self._MAX_CACHE_SIZE:
                cache.popitem(last=False)

    @classmethod
    def set_parameter_placeholders(cls, placeholders: Tuple[str, ...]):
        """
        设置参数占位符列表
        :param placeholders: 包含参数占位符前缀的元组
        """
        cls._BUILTIN_PLACEHOLDERS = placeholders

    def update_command(self, new_command: str, auto_flag: bool = True):
        """
        更新单例实例中的原始命令，并根据新的 raw_command 更新内部结构数组
        :param new_command: 新的命令行字符串
        :param auto_flag: 是否在更新命令时自动解析
        """
        self.raw_command = new_command
        self._auto_flag = auto_flag
        if auto_flag:
            self._parts = self.parse_command()
        else:
            self._parts = []

    def parse_command(self) -> List[Any]:
        """
        将原始命令字符串解析为结构化对象列表
        :return: 解析后的结构化列表，包含字符串和 CommandNode 对象
        """
        # 检查缓存
        if self.raw_command in CommandParse._parse_cache:
            value = CommandParse._parse_cache[self.raw_command]
            # 更新缓存顺序
            self._update_cache(CommandParse._parse_cache, self.raw_command, value)
            return value

        raw_text = self.raw_command.strip()
        parts, _ = self._parse_parts(raw_text, 0)
        # 缓存结果
        self._update_cache(CommandParse._parse_cache, self.raw_command, parts)
        return parts

    def _parse_parts(self, raw_text: str, i: int) -> (List[Any], int):
        """
        解析 raw_text，从索引 i 开始，返回解析结果及结束位置
        """
        parts = []
        while i < len(raw_text):
            while i < len(raw_text) and raw_text[i].isspace():
                i += 1
            if i >= len(raw_text):
                break
            if raw_text[i] in "{[":
                # 解析括号内结构
                node, i = self._parse_node(raw_text, i)
                parts.append(node)
            else:
                # 解析普通 token
                token, i = self._parse_token(raw_text, i)
                if token:
                    # 检查 token 后是否紧跟 &<m-n> 修饰符
                    # 跳过空格
                    temp_i = i
                    while temp_i < len(raw_text) and raw_text[temp_i].isspace():
                        temp_i += 1

                    # 检查是否是 &<m-n> 修饰符
                    if (temp_i < len(raw_text) and
                        raw_text[temp_i] == '&' and
                        temp_i + 1 < len(raw_text) and
                        raw_text[temp_i + 1] == '<'):
                        # 解析修饰符
                        modifier, new_i = self._parse_modifier(raw_text, temp_i)
                        # 将 token 包装为 CommandNode 并应用修饰符
                        node = CommandNode(
                            node_type="mandatory",  # 使用 mandatory，必须至少选1个
                            options=[[token]],        # token 作为唯一选项
                            modifier=modifier
                        )
                        parts.append(node)
                        i = new_i  # 更新索引
                    else:
                        # 没有 &<m-n> 修饰符，直接添加 token
                        parts.append(token)
        return parts, i

    def _parse_node(self, raw_text: str, i: int) -> (CommandNode, int):
        """
        解析以 { 或 [ 开头的结构，返回CommandNode及新索引位置
        """
        start_char = raw_text[i]
        node_type = "mandatory" if start_char == "{" else "optional"
        end_char = "}" if start_char == "{" else "]"
        i += 1  # 跳过起始标记
        start_index = i
        level = 1
        while i < len(raw_text) and level > 0:
            if raw_text[i] == start_char:
                level += 1
            elif raw_text[i] == end_char:
                level -= 1
            i += 1
        if level > 0:
            raise ValueError(f"Unclosed bracket starting at index {start_index - 1}")
        content = raw_text[start_index : i - 1].strip()
        # 按 '|' 拆分多个选项，确保嵌套括号处理正确
        option_strings = self._split_options(content)
        options = []
        for opt in option_strings:
            parsed_opt, _ = self._parse_parts(opt, 0)
            options.append(parsed_opt)

        # 检查是否存在修饰符
        modifier, i = self._parse_modifier(raw_text, i)
        node = CommandNode(node_type=node_type, options=options, modifier=modifier)
        return node, i

    @staticmethod
    def _parse_modifier(
        raw_text: str,
        i: int,
    ) -> (Optional[Union[str, Tuple[str, int, int], Tuple[int, int]]], int):
        """
        解析修饰符：支持 "*"、"*<m-n>" 或 "&<m-n>" 的格式
        :param raw_text: 原始文本
        :param i: 当前解析位置
        :return: (modifier, 新索引)
        """
        while i < len(raw_text) and raw_text[i].isspace():
            i += 1

        if i < len(raw_text):
            if raw_text[i] == "*":
                # fix: 增加对命令行约束 `{ x  | y  | ... } *<m-n>` 的解析拆分
                # 检查是否为新的 *<m-n> 格式
                if i + 1 < len(raw_text) and raw_text[i + 1] == "<":
                    # 解析 *<m-n>
                    amp_part = ["*"]  # 包含 * 符号
                    i += 1  # 跳过 *
                    while i < len(raw_text) and not raw_text[i].isspace():
                        amp_part.append(raw_text[i])
                        i += 1
                    amp_str = "".join(amp_part)
                    m = re.match(r"\*<(\d+)-(\d+)>", amp_str)
                    if not m:
                        raise ValueError(f"Invalid * modifier: {amp_str}")
                    m_val, n_val = int(m.group(1)), int(m.group(2))
                    return ("star_range", m_val, n_val), i
                else:
                    # 单独 * 修饰符
                    i += 1
                    return "*", i
            elif raw_text[i] == "&":
                amp_part = []
                while i < len(raw_text) and not raw_text[i].isspace():
                    amp_part.append(raw_text[i])
                    i += 1
                amp_str = "".join(amp_part)
                m = re.match(r"&<(\d+)-(\d+)>", amp_str)
                if not m:
                    raise ValueError(f"Invalid & modifier: {amp_str}")
                m_val, n_val = int(m.group(1)), int(m.group(2))
                return (m_val, n_val), i
        return None, i

    @staticmethod
    def _parse_token(raw_text: str, i: int) -> (str, int):
        """
        解析普通 token（不含括号结构），遇空格或括号则终止
        注意：&<m-n> 修饰符由 _parse_parts() 单独处理，不计入 token
        :return: (token, 新索引)
        """
        start = i
        while i < len(raw_text):
            if raw_text[i].isspace() or raw_text[i] in "{[":
                break
            # 如果碰到"&"后紧跟"<"则停止，由 _parse_parts() 单独处理修饰符
            if raw_text[i] == "&" and i + 1 < len(raw_text) and raw_text[i + 1] == "<":
                break
            i += 1
        token = raw_text[start:i]
        return token, i

    @staticmethod
    def _split_options(raw_text: str) -> List[str]:
        """
        对括号内的内容按 '|' 分割为多个选项，确保正确处理嵌套括号
        """
        options = []
        current = []
        i = 0
        level = 0
        while i < len(raw_text):
            char = raw_text[i]
            if char in "{[":
                level += 1
                current.append(char)
            elif char in "}]":
                level -= 1
                current.append(char)
            elif char == "|" and level == 0:
                opt = "".join(current).strip()
                if opt:
                    options.append(opt)
                current = []
                i += 1
                while i < len(raw_text) and raw_text[i].isspace():
                    i += 1
                continue
            else:
                current.append(char)
            i += 1
        if current:
            options.append("".join(current).strip())
        return options

    def _expand_parts(self, parts: List[Any]) -> List[str]:
        """
        展开解析后的结构为所有可能的字符串组合
        """
        expanded = []
        for part in parts:
            if isinstance(part, str):
                expanded.append([part])
            else:
                expanded.append(self._expand_node(part))
        if not expanded:
            return [""]
        # 笛卡尔积计算各部分的组合
        combined = list(itertools.product(*expanded))
        result = []
        for prod in combined:
            items = []
            for item in prod:
                if item:
                    # 如果 item 内部已含空格则以其切分后统一组合
                    items.extend(item.split())
            result.append(" ".join(items).strip())
        return result

    def _expand_node(self, node: CommandNode) -> List[str]:
        """
        处理单个结构节点，生成所有可能的参数组合，fix: 增加对 *<m-n>的约束
        :param node: CommandNode 结构节点
        :return:
        """
        options = node.options
        struct_type = node.node_type
        modifier = node.modifier

        branch_expansions = []
        for branch in options:
            ex = self._expand_parts(branch)
            non_empty = [x for x in ex if x.strip() != ""]
            branch_expansions.append(non_empty)
        # fix: 增加对命令行约束 `{ x  | y  | ... } *<m-n>` 的解析拆分，处理新的 *<m-n> 修饰符
        if (
            isinstance(modifier, tuple)
            and len(modifier) == 3
            and modifier[0] == "star_range"
        ):
            m_val, n_val = modifier[1], modifier[2]
            # 收集所有分支的非空选项
            all_options = []
            for branch in branch_expansions:
                all_options.extend(branch)

            # 去重并确保选项唯一
            unique_options = []
            for opt in all_options:
                if opt not in unique_options:
                    unique_options.append(opt)

            # 生成从 m 到 n 个选项的组合
            combinations = []
            for r in range(m_val, n_val + 1):
                for combo in itertools.combinations(unique_options, r):
                    combinations.append(" ".join(combo))

            if struct_type == "optional":
                combinations.append("")
            return combinations

        if modifier == "*":
            # 重复修饰符 "*"：对每个分支按是否选择取值做组合
            all_combinations = []
            n = len(branch_expansions)
            min_count = 0 if struct_type == "optional" else 1
            choices = []
            for branch in branch_expansions:
                # 每个分支可选择 None（不选）或选一个非空值
                choices.append([None] + branch)
            for prod in itertools.product(*choices):
                selected = [item for item in prod if item is not None]
                if len(selected) < min_count:
                    continue
                combo = " ".join(selected).strip()
                all_combinations.append(combo)
            return list(dict.fromkeys(all_combinations))
        elif isinstance(modifier, tuple):
            # "&<m-n>" 修饰符：生成 m 次与 n 次的重复形式
            m, n = modifier
            flat_choices = []
            for branch in branch_expansions:
                flat_choices.extend(branch)
            seen = []
            for choice in flat_choices:
                if choice not in seen:
                    seen.append(choice)
            possible = []
            for elem in seen:
                if m >= 1:
                    possible.append(" ".join([elem] * m))
                if n != m and n >= m:
                    # 当前设置允许单个参数最多重复32次
                    possible.append(" ".join([elem] * min(n, 32)))
            if struct_type == "optional":
                possible.append("")
            return list(set(possible))
        else:
            # 没有修饰符：对于 mandatory 直接返回所有分支组合，对于 optional 增加空串
            combined_choices = []
            for branch in branch_expansions:
                combined_choices.extend(branch)
            if struct_type == "optional":
                if "" not in combined_choices:
                    return [""] + combined_choices
                else:
                    return combined_choices
            return combined_choices

    @classmethod
    def is_param_placeholder(cls, parsed_str: str) -> bool:
        """
        判断字符串是否为参数占位符
        :param parsed_str:
        :return:
        """
        return bool(parsed_str) and any(
            parsed_str.startswith(prefix) for prefix in cls._BUILTIN_PLACEHOLDERS
        )

    def _process_commands(self, commands: List[Any], is_root: bool = True) -> List[str]:
        """
        递归处理解析后的 tokens，生成关键字列表
        :param commands: 解析后的 tokens 列表
        :param is_root: 是否为顶层节点
        :return: 关键字字符串列表
        """
        if not commands:
            return []
        first = commands[0]
        rest = commands[1:]
        first_keywords = []
        if is_root and isinstance(first, CommandNode):
            if first.node_type == "mandatory" and first.modifier is None:
                for option in first.options:
                    sub_keywords = self._process_commands(option, is_root=False)
                    first_keywords.extend(sub_keywords)
        elif isinstance(first, str):
            stripped = first.strip()
            if not self.is_param_placeholder(stripped):
                first_keywords = [stripped]
        rest_keywords = self._process_commands(rest, is_root=False)
        combined = []
        if not first_keywords and not rest_keywords:
            combined = []
        elif not first_keywords:
            combined = rest_keywords
        elif not rest_keywords:
            combined = first_keywords
        else:
            for fk in first_keywords:
                for rk in rest_keywords:
                    combined.append(f"{fk} {rk}".strip())
        seen = set()
        unique = []
        for s in combined:
            if s not in seen:
                seen.add(s)
                unique.append(s)
        return unique

    def extract_command_keywords(self) -> List[str]:
        """
        提取原始命令中的精简关键字列表。
        若 self._parts 为空，则抛出异常。
        """
        if not self._parts:
            raise ValueError(
                "未解析任何命令，请检查 raw_command 或确保先调用 parse_command()"
            )
        # 检查缓存
        if self.raw_command in CommandParse._keyword_cache:
            value = CommandParse._keyword_cache[self.raw_command]
            self._update_cache(CommandParse._keyword_cache, self.raw_command, value)
            return value
        # 计算并缓存
        keywords = self._process_commands(self._parts)
        # 缓存解析结果
        self._update_cache(CommandParse._keyword_cache, self.raw_command, keywords)
        return keywords

    def count_combinations(self, structured: List[Any], strict: bool = True) -> int:
        """
        初步估算结构化列表的组合数
        :param structured: 解析后的结构化列表
        :param strict: 严格模式标志，默认组合数的计算不会在达到阈值时提前终止。
            当设置为FALSE时，组合数的计算会在达到阈值时提前终止，从而避免长时间运行而无法得到结果的问题，但估算的组合数与实际可拆分组合数可能存在较大偏差。
        :return: 组合数
        """
        # fixed： display access-user all-slot * 计算拆分组合数长时间无响应无返回值，添加 strict 参数
        total_count, _ = self._count_parts(structured, strict)
        return total_count

    def _count_parts(self, parts: List[Any], strict: bool = True) -> (int, bool):
        """
        计算 parts 的组合总数，同时返回该序列是否可能为空串
        :param parts:
        :param strict: 严格模式标志，默认组合数的计算不会在达到阈值时提前终止。
            当设置为FALSE时，组合数的计算会在达到阈值时提前终止，从而避免长时间运行而无法得到结果的问题，但估算的组合个数与实际可拆分组合数可能存在较大偏差。
        :return: (组合数, 是否可能为空)
        """
        total = 1
        flag_all = True
        for part in parts:
            # 提前终止检查，新增
            if not strict and total > self.threshold:
                return total, False
            if isinstance(part, str):
                total *= 1
                flag_all = False
            elif isinstance(part, CommandNode):
                cnt, flag = self._count_node(part, strict)
                total *= cnt
                # 提前终止检查，新增
                if not strict and total > self.threshold:
                    return total, False
                flag_all = flag_all and flag
        return total, flag_all

    def _count_node(self, node: CommandNode, strict: bool = True) -> (int, bool):
        """
        递归计算单个 CommandNode 组合数量
        :param node:
        :param strict: 严格模式标志
        :return: (组合数, 是否可能为空)
        """
        node_type = node.node_type
        modifier = node.modifier
        branch_data = []
        for branch in node.options:
            cnt, flag = self._count_parts(branch, strict)
            # 分支组合数超过阈值时直接返回
            if not strict and cnt > self.threshold:
                return cnt, flag
            branch_data.append((cnt, flag))

        def effective(cd):
            c, flag = cd
            return c - 1 if flag else c

        # fix: 增加对命令行约束 `{ x  | y  | ... } *<m-n>` 的拆分估算，处理新的 *<m-n> 修饰符
        if (
            isinstance(modifier, tuple)
            and len(modifier) == 3
            and modifier[0] == "star_range"
        ):
            m_val, n_val = modifier[1], modifier[2]
            # 计算有效选项数（保守估计）
            total_branches = sum(cnt for cnt, _ in branch_data)
            # 动态提前终止条件 - 基于阈值计算
            # 1.若单个选项数就超过阈值，提前终止计算
            if total_branches > self.threshold:
                return self.threshold + 1, node_type == "optional"

            # 2.估算最小组合数 (选择 m_val 个选项)
            if math.comb(total_branches, m_val) > self.threshold:
                return self.threshold + 1, node_type == "optional"

            # 3. 动态计算安全上限 (基于阈值)，当选项数超过阈值开方时，且 n_val≥2 时提前终止
            safe_limit = max(10, int(math.sqrt(self.threshold)))
            if total_branches > safe_limit and n_val >= 2:
                return self.threshold + 1, node_type == "optional"
            # 计算组合数
            total = 0
            n_val = min(n_val, total_branches)  # 不能超过总选项数
            for r in range(m_val, n_val + 1):
                total += math.comb(total_branches, r)
                # 实时检查是否超过阈值
                if not strict and total > self.threshold:
                    return self.threshold + 1, node_type == "optional"

            if node_type == "optional":
                total += 1
            return total, node_type == "optional"

        if modifier is None:
            if node_type == "mandatory":
                total = sum(cd[0] for cd in branch_data)
                return total, False
            elif node_type == "optional":
                total = 1 + sum(effective(cd) for cd in branch_data)
                return total, True
        elif modifier == "*":
            effective_list = [effective(cd) for cd in branch_data]
            if node_type == "mandatory":
                # 优化：用乘积公式替代组合遍历
                total = 1
                for val in effective_list:
                    total *= 1 + val
                    # 实时检查阈值
                    if not strict and total > self.threshold:
                        return self.threshold + 1, False
                total -= 1  # 减去全不选的情况
                return total, False
            elif node_type == "optional":
                total = 1
                for val in effective_list:
                    total *= 1 + val
                    # 实时检查阈值
                    if not strict and total > self.threshold:
                        return self.threshold + 1, True
                return total, True
        elif isinstance(modifier, tuple):
            m, n = modifier
            if node_type == "mandatory":
                total = len(branch_data) * 2
                return total, False
            elif node_type == "optional":
                total = 1 + len(branch_data) * 2
                return total, True
        return 1, False

    def generate_combinations(self, strict: Optional[bool] = None):
        """
        根据原始命令生成所有可能的组合
        :param strict: 严格模式标记，默认组合数的计算不会在达到阈值时提前终止。
            当设置为FALSE时，组合数的计算会在达到阈值时提前终止，从而避免长时间运行而无法得到结果的问题，但估算的组合数与实际可拆分组合数可能存在较大偏差。
        :return: (组合总数, 排序后的组合列表)
        """
        # 未指定时，则初略地通过命令行长度是否超过允许的最长命令行，若超过则采用非严格模式，避免长时间计算而无法及时返回拆分个数
        if not strict:
            strict = len(self.raw_command) <= self.max_length
        total_combinations = self.count_combinations(self._parts, strict)
        if total_combinations > self.threshold:
            return total_combinations, []
        expanded = self._expand_parts(self._parts)
        unique_expanded = list(set(expanded))
        return total_combinations, sorted(unique_expanded)


@dataclass
class PlaceholderSpec:
    """
    单个占位符的类型和范围
    """

    type: str
    token_index: int  # 占位符在命令中的位置索引
    min_val: Optional[str] = None
    max_val: Optional[str] = None

    def to_dict(self) -> Dict:
        return asdict(self)


@dataclass
class ParameterGroup:
    """参数组：参数名与对应的多个占位符"""

    name: str
    placeholders: List[PlaceholderSpec]

    def to_dict(self) -> Dict:
        return {
            "name": self.name,
            "placeholders": [ph.to_dict() for ph in self.placeholders],
        }


class ParametersParse:
    """命令行参数解析器：解析命令行参数占位符并支持实例化（支持参数组）"""

    # 预编译正则表达式，增加“X:X::X:X/M”对应的 IPv6_With_Mask 占位符
    _PATTERNS = {
        "STRING": re.compile(r"STRING<(\d+)-(\d+)>"),
        "ENSTRING": re.compile(r"ENSTRING<(\d+)-(\d+)>"),
        "ISTRING": re.compile(r"ISTRING<(\d+)-(\d+)>"),
        "INTEGER": re.compile(r"INTEGER<(\d+)-(\d+)>"),
        "IPv4": re.compile(r"X\.X\.X\.X"),
        "IPv6": re.compile(r"X:X::X:X"),
        # 新增占位符：IPv6_With_Mask，对应参数名为 ipv6_with_mask，传值为两个key：ipv6_address 和 mask
        "IPv6_With_Mask": re.compile(r"X:X::X:X/M"),
        "MAC": re.compile(r"H-H-H"),
        "TEXT": re.compile(r"TEXT"),
        "DATE": re.compile(r"DATE"),
        "TIME": re.compile(r"TIME"),
        "LIPNODE": re.compile(r"LIPNODE"),
    }

    def __init__(self, command: str, auto: bool = True):
        """
        初始化
        :param command: 原始命令行
        """
        self.original_command = command
        self.tokens: List[Union[str, Dict]] = []
        self.parameters: List[Dict] = []
        if auto:
            self._parse_command()

    def _parse_command(self):
        """
        解析命令行，将参数占位符及字面量分解成 token，同时区分参数命名
        :return:
        """
        tokens = shlex.split(self.original_command, posix=True)
        i = 0
        while i < len(tokens):
            token = tokens[i]
            token_info = self._parse_param_token(token)
            # 针对独立的 LIPNODE 情况（例如 undo arp log number LIPNODE）
            if token_info and token_info.get("type") == "LIPNODE":
                self._append_param("chassis_slot", token_info)
                self.tokens.append({"type": "param", "name": "chassis_slot"})
                i += 1
                continue

            # 非参数 token，作为基名处理
            if not token_info:
                current_base = self._to_snake_case(token)
                self.tokens.append(token)
                i += 1
                # 收集当前基名后连续的 token（参数占位符或字面 "to"）
                block = []
                while i < len(tokens) and (
                    tokens[i] == "to" or self._is_param_token(tokens[i])
                ):
                    block.append(tokens[i])
                    i += 1
                if block:
                    self._process_param_block(current_base, block)
            else:
                # token 本身为参数（但非独立 LIPNODE），直接跳过或扩展其他处理
                i += 1

    def _process_param_block(self, base: str, block: List[str]):
        """
        处理参数块（紧跟在某个关键字后的占位符块），针对含有 "to" 的情况进行分组。
        说明：
          1. 如果 block 第一个 token 为 "to"，则说明当前基名后直接跟了字面 "to"，此时参数的命名不应带有 "to"；
          2. 如果 "to" 两侧都有占位符，则先判断是否成对——若左右长度相等且占位符文本完全一致，
             则使用成对命名（{base}_start, {base}_end 或带编号形式）；否则采用“不成对”处理，
             例如单个占位符用 base（或 base_1）命名，多个情况按照规则命名。
        :param base:
        :param block:
        :return:
        """

        def process_nonpaired(nonpaired_base: str, left: List[str], right: List[str]):
            """
            处理左侧和右侧不成对的情况，返回各自生成的 token 列表
            """
            left_tokens = []
            right_tokens = []
            if len(left) == 1:
                # 左侧只有1个：使用该单个参数与右侧第一个配对
                left_param = self._parse_param_token(left[0])
                left_name = (
                    "chassis_slot"
                    if left_param.get("type") == "LIPNODE"
                    else (
                        "ipv6_with_mask"
                        if left_param.get("type") == "IPv6_With_Mask"
                        else f"{nonpaired_base}_1_start"
                    )
                )
                self._append_param(left_name, left_param)
                left_tokens.append({"type": "param", "name": left_name})

                right_param = self._parse_param_token(right[0])
                right_name = (
                    "chassis_slot"
                    if right_param.get("type") == "LIPNODE"
                    else (
                        "ipv6_with_mask"
                        if right_param.get("type") == "IPv6_With_Mask"
                        else f"{nonpaired_base}_1_end"
                    )
                )
                self._append_param(right_name, right_param)
                right_tokens.append({"type": "param", "name": right_name})
                # 右侧剩余依次为 solo，从序号 2 开始
                for j, token in enumerate(right[1:], start=2):
                    parsed = self._parse_param_token(token)
                    name = (
                        "chassis_slot"
                        if parsed.get("type") == "LIPNODE"
                        else (
                            "ipv6_with_mask"
                            if parsed.get("type") == "IPv6_With_Mask"
                            else f"{nonpaired_base}_{j}"
                        )
                    )
                    self._append_param(name, parsed)
                    right_tokens.append({"type": "param", "name": name})
            else:
                # 左侧有多个：将左侧第一个单独作为 solo 参数
                parsed = self._parse_param_token(left[0])
                name = (
                    "chassis_slot"
                    if parsed.get("type") == "LIPNODE"
                    else (
                        "ipv6_with_mask"
                        if parsed.get("type") == "IPv6_With_Mask"
                        else f"{nonpaired_base}_1"
                    )
                )
                self._append_param(name, parsed)
                left_tokens.append({"type": "param", "name": name})
                if right:
                    # 左侧第二个与右侧第一个配对
                    parsed = self._parse_param_token(left[1])
                    left_name = (
                        "chassis_slot"
                        if parsed.get("type") == "LIPNODE"
                        else (
                            "ipv6_with_mask"
                            if parsed.get("type") == "IPv6_With_Mask"
                            else f"{nonpaired_base}_2_start"
                        )
                    )
                    self._append_param(left_name, parsed)
                    left_tokens.append({"type": "param", "name": left_name})

                    parsed = self._parse_param_token(right[0])
                    right_name = (
                        "chassis_slot"
                        if parsed.get("type") == "LIPNODE"
                        else (
                            "ipv6_with_mask"
                            if parsed.get("type") == "IPv6_With_Mask"
                            else f"{nonpaired_base}_2_end"
                        )
                    )
                    self._append_param(right_name, parsed)
                    right_tokens.append({"type": "param", "name": right_name})
                # 剩余左侧（从第三个开始）依次命名 solo
                left_counter = 3
                for token in left[2:]:
                    parsed = self._parse_param_token(token)
                    name = (
                        "chassis_slot"
                        if parsed.get("type") == "LIPNODE"
                        else (
                            "ipv6_with_mask"
                            if parsed.get("type") == "IPv6_With_Mask"
                            else f"{nonpaired_base}_{left_counter}"
                        )
                    )
                    self._append_param(name, parsed)
                    left_tokens.append({"type": "param", "name": name})
                    left_counter += 1
                # 右侧剩余（从第二个开始）依次命名 solo
                right_counter = left_counter
                for token in right[1:]:
                    parsed = self._parse_param_token(token)
                    name = (
                        "chassis_slot"
                        if parsed.get("type") == "LIPNODE"
                        else (
                            "ipv6_with_mask"
                            if parsed.get("type") == "IPv6_With_Mask"
                            else f"{nonpaired_base}_{right_counter}"
                        )
                    )
                    self._append_param(name, parsed)
                    right_tokens.append({"type": "param", "name": name})
                    right_counter += 1
            return left_tokens, right_tokens

        # 按 "to" 分割 block 成 segments，例如： [group0, "to", group1, "to", group2, ...]
        segments = []
        current_group = []
        for token in block:
            if token == "to":
                segments.append(current_group)
                segments.append("to")
                current_group = []
            else:
                current_group.append(token)
        segments.append(current_group)

        # 仅有一个 "to" 分隔的情况
        if segments.count("to") == 1 and len(segments) == 3:
            left = segments[0]
            right = segments[2]
            # 情况1：左侧为空，直接输出字面 "to"，右侧参数依次命名
            if not left and right:
                self.tokens.append("to")
                if len(right) == 1:
                    parsed = self._parse_param_token(right[0])
                    # 检查是否为特殊占位符
                    if parsed.get("type") == "LIPNODE":
                        name = "chassis_slot"
                    elif parsed.get("type") == "IPv6_With_Mask":
                        name = "ipv6_with_mask"
                    else:
                        name = base
                    self._append_param(name, parsed)
                    self.tokens.append({"type": "param", "name": name})
                else:
                    for idx, token in enumerate(right, start=1):
                        parsed = self._parse_param_token(token)
                        if parsed.get("type") == "LIPNODE":
                            name = "chassis_slot"
                        elif parsed.get("type") == "IPv6_With_Mask":
                            name = "ipv6_with_mask"
                        else:
                            name = f"{base}_{idx}"
                        self._append_param(name, parsed)
                        self.tokens.append({"type": "param", "name": name})
                return
            # 情况2：左侧非空，右侧为空（如 "time-range STRING<1-32> STRING<3-5> to"）
            elif left and not right:
                if len(left) == 1:
                    parsed = self._parse_param_token(left[0])
                    if parsed.get("type") == "LIPNODE":
                        name = "chassis_slot"
                    elif parsed.get("type") == "IPv6_With_Mask":
                        name = "ipv6_with_mask"
                    else:
                        name = base
                    self._append_param(name, parsed)
                    self.tokens.append({"type": "param", "name": name})
                else:
                    for idx, token in enumerate(left, start=1):
                        parsed = self._parse_param_token(token)
                        if parsed.get("type") == "LIPNODE":
                            name = "chassis_slot"
                        elif parsed.get("type") == "IPv6_With_Mask":
                            name = "ipv6_with_mask"
                        else:
                            name = f"{base}_{idx}"
                        self._append_param(name, parsed)
                        self.tokens.append({"type": "param", "name": name})
                self.tokens.append("to")
                return
            # 情况3：左右均非空，判断是否成对（左右数量相等且文本完全匹配）
            if len(left) == len(right) and all(l == r for l, r in zip(left, right)):
                pair_count = len(left)
                left_tokens = []
                right_tokens = []
                for i in range(pair_count):
                    parsed_left = self._parse_param_token(left[i])
                    parsed_right = self._parse_param_token(right[i])
                    if pair_count == 1:
                        left_name = f"{base}_start"
                        right_name = f"{base}_end"
                    else:
                        left_name = f"{base}_start_{i + 1}"
                        right_name = f"{base}_end_{i + 1}"
                    # 特殊占位符覆盖
                    if parsed_left.get("type") == "LIPNODE":
                        left_name = "chassis_slot"
                    elif parsed_left.get("type") == "IPv6_With_Mask":
                        left_name = "ipv6_with_mask"
                    if parsed_right.get("type") == "LIPNODE":
                        right_name = "chassis_slot"
                    elif parsed_right.get("type") == "IPv6_With_Mask":
                        right_name = "ipv6_with_mask"
                    self._append_param(left_name, parsed_left)
                    self._append_param(right_name, parsed_right)
                    left_tokens.append({"type": "param", "name": left_name})
                    right_tokens.append({"type": "param", "name": right_name})
                self.tokens.extend(left_tokens)
                self.tokens.append("to")
                self.tokens.extend(right_tokens)
            else:
                # 不成对情况
                left_tokens, right_tokens = process_nonpaired(base, left, right)
                self.tokens.extend(left_tokens)
                self.tokens.append("to")
                self.tokens.extend(right_tokens)
            return

        # 存在多个 "to" 或 segments 长度大于 3的情况，按分组处理
        tokens_out = []
        i = 0
        pair_index = 1  # 用于区分不同的 to 分组
        while i < len(segments):
            if segments[i] == "to":
                tokens_out.append("to")
                i += 1
            else:
                group = segments[i]
                # 如果下一项为 "to" 且后面还有组，则尝试成对
                if i + 2 < len(segments) and segments[i + 1] == "to":
                    left_group = segments[i]
                    right_group = segments[i + 2]
                    if len(left_group) == len(right_group) and all(
                        l == r for l, r in zip(left_group, right_group)
                    ):
                        pair_count = len(left_group)
                        left_tokens = []
                        right_tokens = []
                        for j in range(pair_count):
                            parsed_left = self._parse_param_token(left_group[j])
                            parsed_right = self._parse_param_token(right_group[j])
                            if pair_count == 1:
                                left_name = f"{base}_start"
                                right_name = f"{base}_end"
                            else:
                                left_name = f"{base}_start_{pair_index}_{j + 1}"
                                right_name = f"{base}_end_{pair_index}_{j + 1}"
                            if parsed_left.get("type") == "LIPNODE":
                                left_name = "chassis_slot"
                            elif parsed_left.get("type") == "IPv6_With_Mask":
                                left_name = "ipv6_with_mask"
                            if parsed_right.get("type") == "LIPNODE":
                                right_name = "chassis_slot"
                            elif parsed_right.get("type") == "IPv6_With_Mask":
                                right_name = "ipv6_with_mask"
                            self._append_param(left_name, parsed_left)
                            self._append_param(right_name, parsed_right)
                            left_tokens.append({"type": "param", "name": left_name})
                            right_tokens.append({"type": "param", "name": right_name})
                        # 若左右组中存在额外的占位符，则依次命名
                        if len(left_group) > pair_count:
                            for j in range(pair_count, len(left_group)):
                                parsed = self._parse_param_token(left_group[j])
                                name = (
                                    f"{base}_{pair_index}_{j + 1}"
                                    if pair_index > 1
                                    else f"{base}_{j + 1}"
                                )
                                if parsed.get("type") == "LIPNODE":
                                    name = "chassis_slot"
                                elif parsed.get("type") == "IPv6_With_Mask":
                                    name = "ipv6_with_mask"
                                self._append_param(name, parsed)
                                left_tokens.append({"type": "param", "name": name})
                        if len(right_group) > pair_count:
                            for j in range(pair_count, len(right_group)):
                                parsed = self._parse_param_token(right_group[j])
                                name = (
                                    f"{base}_{pair_index}_{j + 1}"
                                    if pair_index > 1
                                    else f"{base}_{j + 1}"
                                )
                                if parsed.get("type") == "LIPNODE":
                                    name = "chassis_slot"
                                elif parsed.get("type") == "IPv6_With_Mask":
                                    name = "ipv6_with_mask"
                                self._append_param(name, parsed)
                                right_tokens.append({"type": "param", "name": name})
                        tokens_out.extend(left_tokens)
                        tokens_out.append("to")
                        tokens_out.extend(right_tokens)
                        pair_index += 1
                        i += 3  # 跳过 left_group, "to", right_group
                    else:
                        # 不成对情况
                        left_tokens, right_tokens = process_nonpaired(
                            base, left_group, right_group
                        )
                        tokens_out.extend(left_tokens)
                        tokens_out.append("to")
                        tokens_out.extend(right_tokens)
                        pair_index += 1
                        i += 3
                else:
                    # 当前 group 不成对，逐个处理
                    if len(group) == 1:
                        parsed = self._parse_param_token(group[0])
                        if parsed.get("type") == "LIPNODE":
                            name = "chassis_slot"
                        elif parsed.get("type") == "IPv6_With_Mask":
                            name = "ipv6_with_mask"
                        else:
                            name = base
                        self._append_param(name, parsed)
                        tokens_out.append({"type": "param", "name": name})
                    else:
                        for idx, token in enumerate(group, start=1):
                            parsed = self._parse_param_token(token)
                            # 若是唯一分组则不带额外分组编号
                            if pair_index == 1:
                                name = f"{base}_{idx}"
                            else:
                                name = f"{base}_{pair_index}_{idx}"
                            if parsed.get("type") == "LIPNODE":
                                name = "chassis_slot"
                            elif parsed.get("type") == "IPv6_With_Mask":
                                name = "ipv6_with_mask"
                            self._append_param(name, parsed)
                            tokens_out.append({"type": "param", "name": name})
                        pair_index += 1
                    i += 1
        self.tokens.extend(tokens_out)

    def _get_param_name(self, base: str, parsed: dict, suffix: str) -> str:
        """
        根据解析结果生成参数名称：
          - 如果参数类型为 LIPNODE，则返回固定名称 "chassis_slot"
          - 否则返回 base + '_' + suffix
        """
        if parsed.get("type") == "LIPNODE":
            return "chassis_slot"
        return f"{base}_{suffix}"

    def _append_param(self, name: str, parsed: dict):
        """
        辅助方法：记录参数信息到 self.parameters
        :param name:
        :param parsed:
        :return:
        """
        self.parameters.append({"name": name, **parsed})

    def _is_param_token(self, token: str) -> bool:
        """

        :param token:
        :return:
        """
        return self._parse_param_token(token) is not None

    def _parse_param_token(self, token: str) -> Optional[dict]:
        """
        根据预定义的模式解析 token，返回包含 type、min、max 的字典；
        :param token:
        :return: 包含 type、min、max 的字典
        如果 token 为 "X:X::X:X/M" 且匹配 IPv6_With_Mask，则返回 { "type": "IPv6_With_Mask", "min": None, "max": None }
        """
        for param_type, pattern in self._PATTERNS.items():
            if result := pattern.fullmatch(token):
                # 特殊处理 IPv6_With_Mask 占位符
                if param_type == "IPv6_With_Mask":
                    return {"type": "IPv6_With_Mask", "min": None, "max": None}
                # TEXT 固定长度 1 ～ 127 字符
                min_val, max_val = None, None
                if param_type == "TEXT":
                    min_val, max_val = 1, 127
                elif groups := result.groups():
                    min_val, max_val = int(groups[0]), int(groups[1])
                return {"type": param_type, "min": min_val, "max": max_val}
        return None

    @staticmethod
    def _to_snake_case(s: str) -> str:
        return s.replace("-", "_").lower()

    def get_template(self) -> str:
        """
        根据 tokens 构造模板字符串，其中参数占位符以 {参数名} 表示。
        :return:
        """
        return " ".join(
            f"{{{token['name']}}}" if isinstance(token, dict) else token
            for token in self.tokens
        )

    def format(self, **kwargs) -> str:
        """
        根据传入实际参数生成格式化字符串：
          - 针对特殊占位符 chassis_slot 按规定生成；
          - 针对 IPv6_With_Mask 占位符，从 kwargs 中取出 ipv6_address 和 mask，并自动组合成 "ipv6_address/mask"；
          - 其他占位符直接替换，缺失时抛出 KeyError 异常。
        :param kwargs:
        :return:
        """
        parts = []
        for token in self.tokens:
            if isinstance(token, dict):
                if token.get("name") == "chassis_slot":
                    slot_val = kwargs.get("slot")
                    if slot_val is None:
                        raise KeyError("缺少必要参数: slot")
                    temp = [f"slot {slot_val}"]
                    if (chassis_val := kwargs.get("chassis")) is not None:
                        temp.insert(0, f"chassis {chassis_val}")
                    if (cpu_val := kwargs.get("cpu")) is not None:
                        temp.append(f"cpu {cpu_val}")
                    parts.append(" ".join(temp))
                elif token.get("type") == "IPv6_With_Mask":
                    try:
                        ipv6_addr = kwargs["ipv6_address"]
                        mask = kwargs["mask"]
                    except KeyError as e:
                        raise KeyError("缺少必要参数: ipv6_address 或 mask") from e
                    parts.append(f"{ipv6_addr}/{mask}")
                else:
                    try:
                        parts.append(str(kwargs[token["name"]]))
                    except KeyError as e:
                        raise KeyError(f"缺少必要参数: {token['name']}") from e
            else:
                parts.append(token)
        return " ".join(parts)

    def to_dict(self) -> dict:
        """
        返回模板结构化数据，便于导出或存储。
        :return:
        """
        return {
            "original_command": self.original_command,
            "template": self.get_template(),
            "tokens": self.tokens,
            "parameters": self.parameters,
        }

    def _validate_value(self, ph_spec: PlaceholderSpec, value: Any) -> None:
        """
        校验单个参数值是否符合占位符规范
        :param ph_spec:
        :param value:
        :return:
        """
        value_str = str(value)
        error_prefix = f"参数'{ph_spec.type}'（位置 {ph_spec.token_index}）"

        # 根据类型进行校验
        if ph_spec.type == "INTEGER":
            try:
                num = int(value)
            except ValueError:
                raise ValueError(f"{error_prefix} 值 '{value_str}' 不是有效整数")
            self._check_min_max(num, ph_spec, error_prefix)

        elif ph_spec.type == "DATE":
            if not re.match(r"^\d{4}-\d{2}-\d{2}$", value_str):
                raise ValueError(f"{error_prefix} 日期格式错误，应为 YYYY-MM-DD")
            self._check_date_range(value_str, ph_spec, error_prefix)

        elif ph_spec.type == "TIME":
            if not re.match(r"^\d{2}:\d{2}(:\d{2})?$", value_str):
                raise ValueError(f"{error_prefix} 时间格式错误，应为 HH:MM[:SS]")
            # self._check_time_range(value_str, ph_spec, error_prefix)

        elif ph_spec.type == "IPv4":
            if not self._is_valid_ipv4(value_str):
                raise ValueError(f"{error_prefix} 值 '{value_str}' 不是有效IPv4地址")

        elif ph_spec.type == "IPv6":
            if not self._is_valid_ipv6(value_str):
                raise ValueError(f"{error_prefix} 值 '{value_str}' 不是有效IPv6地址")

        elif ph_spec.type == "MAC":
            if not re.match(r"^([0-9A-Fa-f]{2}[:-]){5}([0-9A-Fa-f]{2})$", value_str):
                raise ValueError(f"{error_prefix} 值 '{value_str}' 不是有效MAC地址")

        elif ph_spec.type == "TEXT":
            self._check_text_length(value_str, ph_spec, error_prefix)

    @staticmethod
    def _check_min_max(num: int, ph_spec: PlaceholderSpec, prefix: str) -> None:
        """
        校验数值范围
        :param num:
        :param ph_spec:
        :param prefix:
        :return:
        """
        if ph_spec.min_val is not None:
            try:
                min_num = int(ph_spec.min_val)
                if num < min_num:
                    raise ValueError(f"{prefix} 值 {num} 小于最小值 {min_num}")
            except ValueError:
                pass  # 忽略无效的min_val格式
        if ph_spec.max_val is not None:
            try:
                max_num = int(ph_spec.max_val)
                if num > max_num:
                    raise ValueError(f"{prefix} 值 {num} 大于最大值 {max_num}")
            except ValueError:
                pass

    def _check_date_range(
        self,
        date_str: str,
        ph_spec: PlaceholderSpec,
        prefix: str,
    ) -> None:
        """
        校验日期范围
        :param date_str: 日期字符串
        :param ph_spec: 参数占位符
        :param prefix: 前缀字符串
        :return:
        """
        try:
            date_val = datetime.strptime(date_str, "%Y-%m-%d").date()
        except ValueError:
            raise ValueError(f"{prefix} 日期值 '{date_str}' 无效")

        self._compare_date(ph_spec.min_val, date_val, ph_spec, prefix, "min")
        self._compare_date(ph_spec.max_val, date_val, ph_spec, prefix, "max")

    @staticmethod
    def _compare_date(
        ref_val: Optional[str],
        target_date: date,
        prefix: str,
        bound_type: str,
    ) -> None:
        """
        比较日期边界
        :param ref_val:
        :param target_date:
        :param ph_spec:
        :param prefix:
        :param bound_type:
        :return:
        """
        if not ref_val:
            return
        try:
            ref_date = datetime.strptime(ref_val, "%Y-%m-%d").date()
            if bound_type == "min" and target_date < ref_date:
                raise ValueError(f"{prefix} 日期 {target_date} 早于最小值 {ref_val}")
            elif bound_type == "max" and target_date > ref_date:
                raise ValueError(f"{prefix} 日期 {target_date} 晚于最大值 {ref_val}")
        except ValueError:
            pass  # 忽略无效的边界值格式

    @staticmethod
    def _check_text_length(text: str, ph_spec: PlaceholderSpec, prefix: str) -> None:
        """
        校验文本长度
        :param text:
        :param ph_spec:
        :param prefix:
        :return:
        """
        text_len = len(text)
        if ph_spec.min_val is not None:
            try:
                min_len = int(ph_spec.min_val)
                if text_len < min_len:
                    raise ValueError(
                        f"{prefix} 文本长度 {text_len} 不足最小值 {min_len}"
                    )
            except ValueError:
                pass

        if ph_spec.max_val is not None:
            try:
                max_len = int(ph_spec.max_val)
                if text_len > max_len:
                    raise ValueError(
                        f"{prefix} 文本长度 {text_len} 超过最大值 {max_len}"
                    )
            except ValueError:
                pass

    @staticmethod
    def _is_valid_ipv4(value: str) -> bool:
        try:
            ipaddress.IPv4Address(value)
            return True
        except ipaddress.AddressValueError:
            return False

    @staticmethod
    def _is_valid_ipv6(value: str) -> bool:
        try:
            ipaddress.IPv6Address(value)
            return True
        except ipaddress.AddressValueError:
            return False


__all__ = [
    "CommandNode",
    "CommandParse",
    "PlaceholderSpec",
    "ParameterGroup",
    "ParametersParse",
    "CommandParse",
]
