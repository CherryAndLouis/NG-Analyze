#!/usr/bin/env python3
"""
分类 display 命令的字段，用于生成 CheckCommand 验证脚本。

输入: cmd_ke JSON 文件（来自 h3c-knowledge-query 技能）
输出:
  - 终端格式化输出（人类可读）
  - JSON 输出（--output_file 参数，供 agent 消费）

AI_FingerPrint_UUID: 20260525-N6iNihM7
"""

import argparse
import json
import os
import re
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any

import yaml
from config import PROJECT_BASE

# 默认分类规则关键词
DEFAULT_RULES = {
    "must_keywords": ["ip address", "mac address", "type", "vlan id"],
    "recommend_keywords": ["interface", "vlan", "peer", "neighbor", "state", "status"],
    "optional_keywords": [ "time", "count", "seconds", "packets", "bytes"],
    "exclude_keywords": ["slot", "index"]
}


class FieldClassifier:
    """字段分类器"""

    def __init__(self, input_json: Dict[str, Any], overrides: Optional[Dict] = None):
        self.cmd = input_json.get("cmd", "")
        self.original_query = input_json.get("query", self.cmd)  # 保存原始查询命令
        self.display_info_table = input_json.get("display_info_table", [])
        self.examples = input_json.get("examples", "")

        self.overrides = overrides or {"command_overrides": {}, "global_overrides": {}, "rules": {}}
        self.rules = {**DEFAULT_RULES, **self.overrides.get("rules", {})}

    def clean_examples(self) -> List[str]:
        """
        清洗 examples 字段，提取纯输出行。

        清洗规则：
        1. 跳过注释行（以 # 开头）
        2. 跳过命令执行行（以 <Sysname> 或 <H3C> 等系统提示符开头）
        3. 空行也跳过
        4. 跳过元数据/汇总行（匹配 Total entries/count 等汇总信息）
        5. 遇到 "N.  命令显示信息描述表" 或 "+--" 或 "---" 格式线 → 截断
        6. 剩下的行即为纯输出行
        """
        lines = self.examples.split('\n')
        cleaned = []

        for line in lines:
            stripped = line.strip()

            # 规则1: 跳过注释行
            if stripped.startswith('#'):
                continue

            # 规则2: 跳过命令执行行
            # 检测命令执行行（支持转义和非转写形式）
            if stripped.startswith(('<Sysname>', '<H3C>', 'Sysname', 'H3C', r'\<Sysname\>', r'\<H3C\>')):
                continue

            # 规则3: 跳过空行
            if not stripped:
                continue

            # 规则4: 跳过元数据/汇总行
            lower_line = stripped.lower()
            if any(lower_line.startswith(p) for p in ("total entries found", "total entries:", "total count:", "total")):
                continue

            # 规则5: 遇到字段描述表标记，截断
            if (stripped.startswith(('命令显示信息描述表', 'display information description')) or
                '命令显示信息描述表' in line or
                stripped.startswith(('+--', '---'))):
                break

            cleaned.append(line)

        return cleaned

    def detect_format_type(self, cleaned_examples: List[str]) -> str:
        """
        识别输出格式类型。

        使用行级投票：统计匹配 key_value 的行数和匹配 table 的行数，
        选择匹配更多的格式类型。

        格式类型 key_value 的识别特征：
          输出行中包含 "字段名: 值" 的键值对模式
          字段名必须是 display_info_table 中定义的 field 名（精确匹配）
          一行可能包含多个 KV 对

        格式类型 table 的识别特征：
          输出行中包含列名行，列名与 display_info_table 中的 field 名一致
          不包含冒号分隔符

        默认值：无法识别时默认为 table
        """
        field_names_lower = {f["field"].lower() for f in self.display_info_table}

        kv_matches = 0
        table_matches = 0

        for line in cleaned_examples:
            stripped = line.strip()
            has_colon = ':' in stripped

            # 检测 key_value 模式
            if has_colon:
                parts = stripped.split(':')
                potential_field = parts[0].strip().lower()
                if potential_field in field_names_lower:
                    kv_matches += 1
                    continue

            # 检测 table 模式：检查该行是否包含多个字段名
            matched_fields = 0
            for fname in field_names_lower:
                if fname in stripped.lower():
                    matched_fields += 1

            # 如果一行匹配 2 个以上字段名且没有冒号，视为 table 数据行
            if matched_fields >= 2 and not has_colon:
                table_matches += 1

        # 决策：投票数多的胜出，key_value 优先平局
        if kv_matches >= table_matches and kv_matches > 0:
            return "key_value"

        return "table"

    def classify_field(self, field_name: str, description: str = "") -> Tuple[str, str]:
        """
        对单个字段进行分类，返回 (category, source)

        三级覆写优先级：
        1. 命令级覆写 (command_overrides)
        2. 全局字段覆写 (global_overrides)
        3. 规则关键词调参 (rules) → 兜底为 recommend
        """
        field_name_lower = field_name.lower()
        description_lower = description.lower()

        # 优先级1: 命令级覆写
        cmd_override = self.overrides.get("command_overrides", {}).get(self.cmd) or {}
        if cmd_override:
            field_override = cmd_override.get("fields", {}).get(field_name)
            if field_override:
                return field_override, "override"

        # 优先级2: 全局字段覆写
        global_override = self.overrides.get("global_overrides", {}).get(field_name)
        if global_override:
            return global_override, "override"

        # 优先级3: 规则关键词匹配（仅精确匹配字段名，避免误匹配）
        field_name_lower = field_name.lower()

        # must 关键词（仅精确匹配字段名）
        for keyword in self.rules.get("must_keywords", []):
            if keyword.lower() == field_name_lower:
                return "must", "auto"

        # exclude 关键词（仅精确匹配字段名）
        for keyword in self.rules.get("exclude_keywords", []):
            if keyword.lower() == field_name_lower:
                return "exclude", "auto"

        # recommend 关键词（仅精确匹配字段名）
        for keyword in self.rules.get("recommend_keywords", []):
            if keyword.lower() == field_name_lower:
                return "recommend", "auto"

        # optional 关键词（仅精确匹配字段名）
        for keyword in self.rules.get("optional_keywords", []):
            if keyword.lower() == field_name_lower:
                return "optional", "auto"

        # 默认: optional（不匹配任何关键词的字段归为可选）
        return "optional", "auto"

    def validate_overrides(self, results: List[Dict]) -> List[str]:
        """
        验证覆写配置的正确性。

        校验规则：
          1. 命令级覆写中的命令名必须在 JSON results 中存在
          2. 字段级覆写中的字段名必须在 display_info_table 中存在
          3. 全局覆写中的字段名如果都不存在，输出警告但不中断
          4. 纯覆写命令（指定了 field_list）跳过验证

        返回: 警告信息列表
        """
        warnings = []
        valid_fields = {f["field"] for f in self.display_info_table}

        # 验证命令级覆写
        cmd_overrides = self.overrides.get("command_overrides", {})
        for cmd, override_data in cmd_overrides.items():
            # 纯覆写命令跳过验证（字段定义在 field_list 中，不在 display_info_table）
            if override_data.get("field_list"):
                continue

            if cmd != self.cmd:
                # 跳过不匹配的命令警告，由 classify_segments 处理未配置的命令警告
                continue

            for field in override_data.get("fields", {}).keys():
                if field not in valid_fields:
                    warnings.append(f"⚠️  覆写项忽略：命令 '{cmd}' 的字段 '{field}' 不存在于 display_info_table 中")

        # 验证全局覆写
        global_overrides = self.overrides.get("global_overrides", {})
        for field in global_overrides.keys():
            if field not in valid_fields:
                warnings.append(f"⚠️  覆写项忽略：全局字段 '{field}' 不存在于 display_info_table 中")

        return warnings

    def classify_all(self) -> Dict[str, Any]:
        """
        执行完整的分类流程。

        支持多段解析：如果 examples 包含多个命令变体的输出，
        会为每个变体生成独立的 segments 分类结果。

        返回: 包含 cmd 和 segments 的字典，segments 中包含所有分类信息
        """
        # ── 前置检查: display_info_table 是否为空 ──
        if not self.display_info_table:
            return {
                "raw_cmd": self.original_query,
                "segments": [],
                "not_found_display_info": True,
                "warnings": [
                    f"警告: 命令 '{self.original_query}' 的输入JSON中没有找到 display_info_table 字段，"
                    "该命令可能不是 display 类命令或 cmd_ke 索引未提取字段信息"
                ]
            }

        # ── 步骤1: 解析多段结构 ──
        boundaries = self._parse_field_table_boundaries()
        field_groups = self._split_fields_by_boundaries(boundaries)

        # ── 步骤2: 对各段进行分类 ──
        segments, warnings = self.classify_segments(field_groups)

        # ── 步骤3: 验证覆写配置（基于第一段的分类） ──
        if segments:
            override_warnings = self.validate_overrides(segments[0]["classification"])
        else:
            override_warnings = []

        return {
            "raw_cmd": self.original_query,
            "segments": segments,
            "warnings": warnings + override_warnings
        }

    # ──────────────────────────────
    # 多段解析 (multi-segment) 方法
    # ──────────────────────────────

    def _parse_field_table_boundaries(self) -> List[Dict[str, Any]]:
        """
        从 examples 中解析字段描述表边界。

        字段描述表的格式：
          "N. <command>命令显示信息描述表"
          或
          "N. <command>命令显示信息描述表"
          (N 为数字序号)

        返回: 排序后的边界列表，每个元素包含：
          - command: 提取的命令名
          - label: 完整匹配文本
        """
        boundaries = []
        for line in self.examples.split('\n'):
            stripped = line.strip()
            # 匹配 "N. xxx命令显示信息描述表" 模式
            import re
            m = re.match(r'\d+\.\s*(.+?)命令显示信息描述表', stripped)
            if m:
                cmd = m.group(1).strip()
                boundaries.append({"command": cmd, "label": stripped})

        return boundaries

    def _split_fields_by_boundaries(self, boundaries: List[Dict]) -> List[Dict[str, Any]]:
        """
        根据字段描述表边界，将 display_info_table 分成多组。

        利用字段名重复检测来确定分界：
          - display_info_table 中字段的顺序是各命令变体的字段按顺序拼接
          - 当一个已见过的字段名再次出现时，表示进入了下一个命令变体
          - 所有重复字段中第一次出现的索引即为分界点

        返回: 命令-字段组列表，每个元素：
          - command: 子命令名（来自边界命令）
          - fields: 该命令的 display_info_table 字段子集
        """
        if not boundaries:
            return [{"command": self.cmd, "fields": list(self.display_info_table)}]

        bound_cmds = [b["command"] for b in boundaries]

        # 检测重复字段名，找到"新段开始"的位置
        seen_fields = {}
        duplicate_starts = set()

        for idx, fi in enumerate(self.display_info_table):
            fname = fi["field"].lower()
            if fname in seen_fields:
                duplicate_starts.add(idx)
            else:
                seen_fields[fname] = idx

        if not duplicate_starts:
            # 没有重复 → 整表属于第1个边界命令
            return [{"command": bound_cmds[0], "fields": list(self.display_info_table)}]

        # 最小的重复索引即为第1个分界点
        boundary = min(duplicate_starts)

        result = []
        # 第1组: fields[0:boundary]
        result.append({
            "command": bound_cmds[0],
            "fields": self.display_info_table[:boundary]
        })
        # 剩余组: fields[boundary:]
        result.append({
            "command": bound_cmds[-1] if len(bound_cmds) > 1 else bound_cmds[0],
            "fields": self.display_info_table[boundary:]
        })

        return result

    def _parse_output_segments(self) -> List[Dict[str, Any]]:
        """
        从 examples 中解析命令输出片段。

        每个命令输出片段:
          - cmd: 提取的命令名
          - output_lines: 该命令的原始输出行（不含字段描述表）

        解析规则:
          1. 按 <Sysname> 行分割
          2. 从 <Sysname> 行提取命令
          3. 丢弃字段描述表（匹配 "命令显示信息描述表" 的行及其后内容需截断）
        """
        lines = self.examples.split('\n')
        segments = []
        current_cmd = None
        current_lines = []
        in_field_table = False

        for line in lines:
            stripped = line.strip()
            lower_line = stripped.lower()

            # 检测字段描述表起始 → 截断当前段
            if ('命令显示信息描述表' in stripped and
                    any(c.isdigit() for c in stripped[:5]) and
                    stripped[0].isdigit()):
                # 遇到字段描述表 → 当前段结束
                if current_cmd and current_lines:
                    # 统计有效输出行，忽略过少的段（可能只有头部元数据）
                    valid_count = sum(1 for l in current_lines if l.strip())
                    if valid_count >= 2:
                        segments.append({
                            "cmd": current_cmd,
                            "output_lines": list(current_lines)
                        })
                current_cmd = None
                current_lines = []
                in_field_table = True
                continue

            # 字段描述表区域中的行跳过
            if in_field_table:
                # 检测字段描述表结束：遇到新的 \# 注释行（新段开始）
                if stripped.startswith('#') or stripped.startswith('\\#'):
                    in_field_table = False
                else:
                    continue

            # 检测命令执行行
            if stripped.startswith(('<Sysname>', '<H3C>', r'\<Sysname\>', r'\<H3C\>')):
                # 保存之前的段
                if current_cmd and current_lines:
                    valid_count = sum(1 for l in current_lines if l.strip())
                    if valid_count >= 2:
                        segments.append({
                            "cmd": current_cmd,
                            "output_lines": list(current_lines)
                        })

                # 提取命令名
                cmd_text = stripped
                for prefix in (r'\<Sysname\>', r'\<H3C\>', '<Sysname>', '<H3C>'):
                    if cmd_text.startswith(prefix):
                        cmd_text = cmd_text[len(prefix):].strip()
                        break

                current_cmd = cmd_text
                current_lines = []
                continue

            # 跳过注释行、空行
            if not stripped or stripped.startswith('#'):
                continue

            # 输出行
            if current_cmd:
                current_lines.append(line)

        # 最后一段
        if current_cmd and current_lines:
            valid_count = sum(1 for l in current_lines if l.strip())
            if valid_count >= 2:
                segments.append({
                    "cmd": current_cmd,
                    "output_lines": list(current_lines)
                })

        return segments

    def _deduplicate_segments(self, segments: List[Dict]) -> List[Dict]:
        """
        合并命令名相同的连续段（如两个 display ospf routing verbose 示例）。
        """
        if not segments:
            return segments

        merged = [dict(segments[0])]
        for seg in segments[1:]:
            if seg["cmd"] == merged[-1]["cmd"]:
                merged[-1]["output_lines"].extend(seg["output_lines"])
            else:
                merged.append(dict(seg))
        return merged

    def _classify_segment_fields(self, segment_cmd: str, field_groups: List[Dict]) -> List[Dict]:
        """
        为指定命令名匹配对应的字段组，并执行分类。

        匹配规则（按优先级）:
          1. 完全匹配（segment_cmd == field_command）
          2. segment_cmd 以 field_command 结尾（如 display ospf 1 lsdb → display ospf lsdb）
          3. field_command 是 segment_cmd 的后缀
          4. 兜底: 使用第1个字段组

        返回: 分类结果列表
        """
        matched_fields = None

        # 优先级1: 精确匹配
        for g in field_groups:
            if g["command"].strip() == segment_cmd.strip():
                matched_fields = g["fields"]
                break

        # 优先级2: 段命令以组命令结尾
        if matched_fields is None:
            for g in field_groups:
                field_cmd = g["command"].strip()
                if segment_cmd.strip().endswith(field_cmd):
                    matched_fields = g["fields"]
                    break

        # 优先级3: 组命令包含在段命令中
        if matched_fields is None:
            for g in field_groups:
                field_cmd = g["command"].strip()
                if field_cmd in segment_cmd or segment_cmd in field_cmd:
                    matched_fields = g["fields"]
                    break

        # 兜底: 使用所有字段
        if matched_fields is None:
            matched_fields = self.display_info_table

        # 执行分类
        classification = []
        for field_info in matched_fields:
            field_name = field_info["field"]
            description = field_info.get("description", "")
            category, source = self.classify_field(field_name, description)
            classification.append({
                "field": field_name,
                "description": description,
                "category": category,
                "source": source
            })

        return classification

    def _get_pure_override_segments(self, output_segments: List[Dict]) -> List[Dict]:
        """
        从覆写配置中找出纯覆写命令（examples 中没有的命令）。

        返回: 纯覆写命令段列表
        """
        existing_cmds = {seg["cmd"] for seg in output_segments}
        cmd_overrides = self.overrides.get("command_overrides", {})

        pure_segments = []
        for cmd_name, override_data in cmd_overrides.items():
            # 跳过已存在于 examples 中的命令
            if cmd_name in existing_cmds:
                continue

            # 检查是否有 field_list（纯覆写命令必须指定）
            field_list = override_data.get("field_list")
            if not field_list:
                continue

            # 仅当纯覆写命令与当前查询相关时才包含
            if not (self.original_query.startswith(cmd_name) or cmd_name.startswith(self.original_query)):
                continue

            pure_segments.append({
                "cmd": cmd_name,
                "override_data": override_data,
                "is_pure_override": True
            })

        return pure_segments

    def classify_segments(self, field_groups: List[Dict]) -> Tuple[List[Dict], List[str]]:
        """
        对每个 output segment 执行完整的分类。

        返回: (段分类结果列表, 警告列表)
        """
        # 1. 解析输出片段
        output_segments = self._parse_output_segments()
        output_segments = self._deduplicate_segments(output_segments)

        # 2. 找出纯覆写命令段（仅在覆写中存在，examples 中没有）
        pure_override_segments = self._get_pure_override_segments(output_segments)

        # 检查在 field_overrides.yaml 中配置了但既没有 examples 回显也没有 field_list 的命令
        # 仅检查与当前输入相关的命令，避免输出无关命令的警告
        cmd_overrides = self.overrides.get("command_overrides", {})
        existing_cmds = {seg["cmd"] for seg in output_segments}
        pure_override_cmds = {seg["cmd"] for seg in pure_override_segments}
        warnings = []

        # 确定当前查询相关的命令范围，用于警告过滤
        relevant_cmds = {self.original_query,}
        for seg in output_segments:
            relevant_cmds.add(seg["cmd"])

        for cmd_name, override_data in cmd_overrides.items():
            if cmd_name not in existing_cmds and cmd_name not in pure_override_cmds:
                # 跳过与当前查询无关的命令（避免输出无关警告）
                if cmd_name not in relevant_cmds:
                    continue
                # 该命令在覆写配置中，但既没有 examples 回显也没有 field_list
                warnings.append(
                    f"⚠️  命令 '{cmd_name}' 在覆写配置中存在但无法处理："
                    f"examples 中无对应回显，且缺少 field_list 配置"
                )

        if not output_segments and not pure_override_segments:
            # 没有解析出分段 → 退化为单段
            # 检查是否有 cmd_type 覆写
            cmd_override = self.overrides.get("command_overrides", {}).get(self.cmd) or {}
            override_type = cmd_override.get("cmd_type")
            format_type = override_type if override_type else "unknown"

            classification = self._classify_segment_fields(self.cmd, field_groups)
            must_fields = [c["field"] for c in classification if c["category"] == "must"]
            recommend_fields = [c["field"] for c in classification if c["category"] == "recommend"]
            syntax_demo = self._generate_syntax_demo(format_type, must_fields, recommend_fields)

            return [{
                "cmd": self.cmd,
                "format_type": format_type,
                "classification": classification,
                "must_fields": must_fields,
                "recommend_fields": recommend_fields,
                "optional_fields": [c["field"] for c in classification if c["category"] == "optional"],
                "table_header": [c["field"] for c in classification if c["category"] != "exclude"] if format_type == "table" else [],
                "syntax_demo": syntax_demo
            }], warnings

        # 3. 合并实际段和纯覆写段
        all_segments = output_segments + pure_override_segments

        # 4. 对每段执行分类
        results = []
        for seg in all_segments:
            seg_cmd = seg["cmd"]

            if seg.get("is_pure_override"):
                # 纯覆写命令：直接从覆写配置生成分类结果
                override_data = seg["override_data"]
                field_list = override_data.get("field_list", [])
                field_overrides = override_data.get("fields", {})
                format_type = override_data.get("cmd_type", "unknown")

                classification = []
                for field_info in field_list:
                    field_name = field_info["field"]
                    description = field_info.get("description", "")
                    category = field_overrides.get(field_name, "optional")
                    classification.append({
                        "field": field_name,
                        "description": description,
                        "category": category,
                        "source": "override"
                    })
            else:
                # 正常命令：自动分类
                classification = self._classify_segment_fields(seg_cmd, field_groups)

                # 检测格式类型（优先使用 cmd_type 覆写）
                cmd_override = self.overrides.get("command_overrides", {}).get(seg_cmd) or {}
                override_type = cmd_override.get("cmd_type")
                if override_type:
                    format_type = override_type
                else:
                    format_type = self._detect_format_for_segment(seg["output_lines"], classification)

            # 按类别分组（去重，保留首次出现顺序）
            must_fields = list(dict.fromkeys(
                c["field"] for c in classification if c["category"] == "must"))
            recommend_fields = list(dict.fromkeys(
                c["field"] for c in classification if c["category"] == "recommend"))
            optional_fields = list(dict.fromkeys(
                c["field"] for c in classification if c["category"] == "optional"))

            # 生成 syntax_demo
            syntax_demo = self._generate_syntax_demo(format_type, must_fields, recommend_fields)

            # table_header
            table_header = []
            if format_type == "table":
                table_header = [c["field"] for c in classification if c["category"] != "exclude"]

            results.append({
                "cmd": seg_cmd,
                "format_type": format_type,
                "classification": classification,
                "must_fields": must_fields,
                "recommend_fields": recommend_fields,
                "optional_fields": optional_fields,
                "table_header": table_header,
                "syntax_demo": syntax_demo
            })

        return results, warnings

    def _detect_format_for_segment(self, output_lines: List[str], classification: List[Dict]) -> str:
        """对单个段的输出行检测格式类型"""
        if not output_lines:
            return "unknown"

        field_names_lower = {c["field"].lower() for c in classification}

        kv_matches = 0
        table_matches = 0

        for line in output_lines:
            stripped = line.strip()
            has_colon = ':' in stripped

            # 检测 key_value 模式
            if has_colon:
                parts = stripped.split(':')
                potential_field = parts[0].strip().lower()
                if potential_field in field_names_lower:
                    kv_matches += 1
                    continue

            # 检测 table 模式
            matched_fields = 0
            for fname in field_names_lower:
                if fname in stripped.lower():
                    matched_fields += 1

            if matched_fields >= 2 and not has_colon:
                table_matches += 1

        if kv_matches >= table_matches and kv_matches > 0:
            return "key_value"
        if table_matches > 0:
            return "table"

        return "unknown"

    def _generate_syntax_demo(self, format_type: str, must_fields: List[str], recommend_fields: List[str]) -> Dict[str, str]:
        """生成 syntax_demo 模板"""
        if format_type == "unknown":
            # 无法确定格式，返回空占位
            return {
                "minimal": "# 格式类型未知，无法生成语法模板\nexpect=['']\n",
                "standard": "# 格式类型未知，无法生成语法模板\nexpect=['']\n"
            }

        if format_type == "table":
            # _table() 参数规则：前半部分列名，后半部分值，一一对应
            # 只包含选取的字段，保持选取顺序

            minimal_demo = f"# 最小检查（仅 must 字段）\n"
            if must_fields:
                cols = ", ".join(must_fields)
                placeholders = ", ".join(f"<{f}>" for f in must_fields)
                minimal_demo += f"expect=['_table({cols}, {placeholders})']\n"
            else:
                minimal_demo += "expect=['_table()']\n"

            standard_demo = "# 标准检查（must + recommend 字段）\n"
            all_check_fields = must_fields + recommend_fields
            if all_check_fields:
                cols = ", ".join(all_check_fields)
                placeholders = ", ".join(f"<{f}>" for f in all_check_fields)
                standard_demo += f"expect=['_table({cols}, {placeholders})']\n"
            else:
                standard_demo += "expect=['_table()']\n"

            return {
                "minimal": minimal_demo,
                "standard": standard_demo
            }

        else:  # key_value
            # 连续字符串匹配，一行一个 expect 项
            # 一行多 KV 对则整行作为一条

            minimal_demo = "# 最小检查（仅 must 字段）\n"
            if must_fields:
                pair_str = " ".join(f"{f}: <{f}>" for f in must_fields)
                minimal_demo += f"expect=['{pair_str}']\n"
            else:
                minimal_demo += "expect=['']\n"

            standard_demo = "# 标准检查（must + recommend 字段）\n"
            all_check_fields = must_fields + recommend_fields
            if all_check_fields:
                pair_str = " ".join(f"{f}: <{f}>" for f in all_check_fields)
                standard_demo += f"expect=['{pair_str}']\n"
            else:
                standard_demo += "expect=['']\n"

            return {
                "minimal": minimal_demo,
                "standard": standard_demo
            }


def load_config(config_path: Path) -> Dict:
    """加载覆写配置文件"""
    if not config_path.exists():
        return {}

    with open(config_path, 'r', encoding='utf-8') as f:
        cfg = yaml.safe_load(f) or {}

    # 确保各覆写字段不为 None
    for key in ("command_overrides", "global_overrides", "rules"):
        if not cfg.get(key):
            cfg[key] = {}
    return cfg


def print_terminal_output(result: Dict[str, Any], result_index: int = 0, total_results: int = 1) -> None:
    """打印人类可读的终端输出"""
    category_icons = {
        "must": "◆",
        "recommend": "◇",
        "optional": "○",
        "exclude": "×"
    }

    category_labels = {
        "must": "必须",
        "recommend": "推荐",
        "optional": "可选",
        "exclude": "排除"
    }

    segments = result.get("segments", [])

    print(f"\n{'='*60}")
    print(f"命令: {result['raw_cmd']}")
    if total_results > 1:
        print(f"result 索引: {result_index} (共 {total_results} 个)")
    if len(segments) > 1:
        print(f"段数量: {len(segments)}")
    print(f"{'='*60}\n")

    # ── 处理 display_info_table 未找到的情况 ──
    if result.get("not_found_display_info"):
        print("⚠️  未找到 display_info_table")
        print("输入JSON中缺少 display_info_table 字段，该命令可能不是 display 类命令或 cmd_ke 索引未提取字段信息。")
        print()

    # ── 输出各段分类 ──
    for idx, seg in enumerate(segments):
        header = f"─── 段 {idx+1}: {seg['cmd']} ───" if len(segments) > 1 else f"─── {seg['cmd']} ───"
        print(header)
        print(f"    格式类型: {seg['format_type']}")

        if seg["classification"]:
            print(f"    字段:")
            for c in seg["classification"]:
                icon = category_icons.get(c["category"], "?")
                label = category_labels.get(c["category"], "未知")
                source_note = f" ({c['source']})" if c["source"] == "override" else ""
                print(f"      {icon}  {c['field']:24} → {label:6}{source_note}")

        if seg["format_type"] == "table" and seg.get("table_header"):
            print(f"    table_header = {json.dumps(seg['table_header'], ensure_ascii=False)}")

        # 打印 syntax_demo（unknown 格式也会显示占位信息）
        print(f"  {seg['syntax_demo']['minimal'].replace(chr(10), chr(10) + '  ')}")
        if seg['format_type'] != "unknown":  # unknown 时只显示 minimal，避免重复
            print(f"  {seg['syntax_demo']['standard'].replace(chr(10), chr(10) + '  ')}")
        print()

    # 打印警告
    if result.get("warnings"):
        print(f"警告:")
        for w in result["warnings"]:
            print(f"  {w}")

    print(f"\n{'='*60}\n")


def main():
    parser = argparse.ArgumentParser(description="分类 display 命令的字段")
    parser.add_argument("--input", help="输入的 cmd_ke JSON 文件路径（与 --stdin 二选一）")
    parser.add_argument("--stdin", action="store_true", help="从标准输入读取 JSON 数据（与 --input 二选一）")
    parser.add_argument("--result-index", type=int, default=0,
        help="使用第几个 result（从 0 开始）。当 query 匹配非第一个 result 时使用此参数")
    parser.add_argument("--output_file", help="输出 JSON 文件路径（可选）")

    args = parser.parse_args()

    if not args.input and not args.stdin:
        print("错误: 必须指定 --input 或 --stdin", file=sys.stderr)
        sys.exit(1)

    # 读取输入 JSON
    if args.stdin:
        input_data = json.load(sys.stdin)
    else:
        input_path = Path(args.input)
        if not input_path.exists():
            print(f"错误: 输入文件不存在: {input_path}", file=sys.stderr)
            sys.exit(1)
        with open(input_path, 'r', encoding='utf-8') as f:
            input_data = json.load(f)

    # ── 按索引选择 result ──
    if isinstance(input_data, dict) and "results" in input_data:
        results = input_data["results"]
        if not results:
            print("错误: JSON 中没有找到 results", file=sys.stderr)
            sys.exit(1)

        # 验证 result_index 范围
        if args.result_index < 0 or args.result_index >= len(results):
            print(f"错误: result_index {args.result_index} 无效 "
                  f"（范围 0-{len(results)-1}）", file=sys.stderr)
            sys.exit(1)

        cmd_data = results[args.result_index]
        # 保留顶层的 query 字段（可能与 cmd 不同，如 query="display ospf lsdb summary" → cmd="display ospf lsdb"）
        if "query" in input_data:
            cmd_data["query"] = input_data["query"]
    elif isinstance(input_data, list):
        if not input_data:
            print("错误: 输入列表为空", file=sys.stderr)
            sys.exit(1)
        if args.result_index < 0 or args.result_index >= len(input_data):
            print(f"错误: result_index {args.result_index} 无效 "
                  f"（范围 0-{len(input_data)-1}）", file=sys.stderr)
            sys.exit(1)
        cmd_data = input_data[args.result_index]
    else:
        if args.result_index != 0:
            print("警告: 输入不是 results 结构，--result-index 被忽略", file=sys.stderr)
        cmd_data = input_data

    # 加载覆写配置
    config_path = PROJECT_BASE / "config" / "field_overrides.yaml"
    overrides = load_config(config_path)

    # 执行分类
    classifier = FieldClassifier(cmd_data, overrides)
    result = classifier.classify_all()

    # 输出到终端
    total_results = 1
    if isinstance(input_data, dict) and "results" in input_data:
        total_results = len(input_data["results"])
    elif isinstance(input_data, list):
        total_results = len(input_data)
    print_terminal_output(result, result_index=args.result_index, total_results=total_results)

    # 输出 JSON 文件（如果指定）
    if args.output_file:
        output_path = Path(args.output_file)
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        print(f"JSON 结果已写入: {output_path}")


if __name__ == "__main__":
    main()
