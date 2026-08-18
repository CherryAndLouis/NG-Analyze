#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""手册扫描,只处理命令手册

AI_FingerPrint_UUID: 20260506-TZ154YBX
"""

import argparse
import json
import re
import hashlib
from pathlib import Path
from datetime import datetime

MODULE_PREFIX_MAP = {
    "IS-IS": "MOD_ISIS",
    "OSPF": "MOD_OSPF",
    "OSPFv3": "MOD_OSPFv3",
    "BGP": "MOD_BGP",
    "RIP": "MOD_RIP",
    "RIPng": "MOD_RIPNG"
}

class ManualIDGenerator:
    def __init__(self, base_dir: Path):
        self.base_dir = base_dir
        self.results = {"commands": {}}
        self.stats = {"total_commands": 0}

    def _load_json(self, json_path: Path) -> dict:
        with open(json_path, 'r', encoding='utf-8') as f:
            return json.load(f)

    def _get_module_prefix(self, module_name: str) -> str:
        normalized = module_name.strip()
        if normalized in MODULE_PREFIX_MAP:
            return MODULE_PREFIX_MAP[normalized]
        clean_name = re.sub(r'[^a-zA-Z0-9]', '', normalized)
        return clean_name[:8].upper() if clean_name else "GEN"

    def _identify_command_type(self, command_name: str) -> str:
        """识别命令类型：配置命令、观察命令、清除命令等"""
        command_name_lower = command_name.lower().strip()
        if command_name_lower.startswith('display ') or command_name_lower == 'display':
            return "display"
        elif command_name_lower.startswith('show ') or command_name_lower == 'show':
            return "display"
        elif command_name_lower.startswith('reset ') or command_name_lower == 'reset':
            return "reset"
        elif command_name_lower.startswith('undo ') or command_name_lower.startswith('clear '):
            return "undo"
        else:
            return "config"

    def _extract_press_structure(self, manual_path: Path) -> dict:
        """从手册路径提取出版物结构信息 - 通用方案

        只保留从 press 开始的相对路径信息，不包含项目根目录

        支持的路径格式：
        - press/09-三层技术-IP路由/05-IS-IS/IS-IS命令.json
        - press/04-虚拟化技术/03-IRF/IRF命令.json
        """
        parts = manual_path.parts

        # 找到 press 目录的位置
        press_idx = parts.index('press') if 'press' in parts else -1

        if press_idx >= 0 and press_idx + 2 < len(parts):
            # 提取一级目录（技术领域）
            level_1_raw = parts[press_idx + 1]
            level_1_name = re.sub(r'^\d+-', '', level_1_raw)

            # 提取二级目录（模块）
            level_2_raw = parts[press_idx + 2]
            level_2_name = re.sub(r'^\d+-', '', level_2_raw)

            return {
                # 一级目录信息（技术领域）
                "level_1": {
                    "raw": level_1_raw,
                    "name": level_1_name,
                    "id": level_1_raw.split('-')[0] if '-' in level_1_raw else ""
                },

                # 二级目录信息（模块）
                "level_2": {
                    "raw": level_2_raw,
                    "name": level_2_name,
                    "id": level_2_raw.split('-')[0] if '-' in level_2_raw else ""
                },

                # 文件信息
                "file": {
                    "name": manual_path.name,
                    "stem": manual_path.stem
                },

                # LLM友好的层级路径
                "hierarchy_for_llm": f"{level_1_name} > {level_2_name}",
                "category_path": f"{level_1_name}/{level_2_name}",

                # 完整层级（不包含命令本身）
                "levels": [level_1_name, level_2_name]
            }

        return {}

    def process_probe_manual(self, module_name: str, category_id: str, category_name: str = None) -> dict:
        """
        处理对应模块的Probe命令文件

        Probe命令文件查找优先级：
        1. <模块名> Probe命令.json (如: IS-IS Probe命令.json)
        2. <模块名>Probe命令.json (无空格，如: ISISProbe命令.json)
        3. <领域名> Probe命令.json (如: 接口管理 Probe命令.json)
        4. <领域名>Probe命令.json (无空格，如: 接口管理Probe命令.json)

        Args:
            module_name: 模块名称（如 "IS-IS"）
            category_id: 技术领域编号（如 "09"）
            category_name: 技术领域名称（如 "接口管理"），用于备选查找

        Returns:
            Probe命令索引字典
        """
        # 尝试多个文件名格式
        probe_file = None
        actual_probe_name = None

        # 优先级1: 尝试使用模块名（带空格）
        probe_file = self.base_dir / "91-Probe命令" / f"{module_name} Probe命令.json"
        if probe_file.exists():
            actual_probe_name = module_name
            print(f"  处理Probe命令: {module_name} Probe命令.json")
        else:
            # 优先级2: 尝试使用模块名（无空格）
            probe_file = self.base_dir / "91-Probe命令" / f"{module_name}Probe命令.json"
            if probe_file.exists():
                actual_probe_name = module_name
                print(f"  处理Probe命令: {module_name}Probe命令.json")

        # 如果模块名方式都失败，尝试领域名方式
        if not actual_probe_name and category_name:
            # 优先级3: 尝试使用领域名（带空格）
            probe_file = self.base_dir / "91-Probe命令" / f"{category_name} Probe命令.json"
            if probe_file.exists():
                actual_probe_name = category_name
                print(f"  处理Probe命令: {category_name} Probe命令.json (使用领域名)")
            else:
                # 优先级4: 尝试使用领域名（无空格）
                probe_file = self.base_dir / "91-Probe命令" / f"{category_name}Probe命令.json"
                if probe_file.exists():
                    actual_probe_name = category_name
                    print(f"  处理Probe命令: {category_name}Probe命令.json (使用领域名)")

        if not actual_probe_name:
            print(f"  未找到Probe命令文件: {module_name} Probe命令.json / {module_name}Probe命令.json / {category_name} Probe命令.json / {category_name}Probe命令.json")
            return {}

        data = self._load_json(probe_file)

        # 获取实际的文件名（用于 manual_path）
        actual_filename = probe_file.name
        relative_probe_path = f"press/91-Probe命令/{actual_filename}"

        # 构建Probe命令的press_structure
        probe_press_structure = {
            "level_1": {
                "raw": "91-Probe命令",
                "name": "Probe命令",
                "id": "91"
            },
            "level_2": {
                "raw": actual_filename.replace('.json', ''),
                "name": actual_filename.replace('.json', ''),
                "id": ""
            },
            "file": {
                "name": actual_filename,
                "stem": actual_filename.replace('.json', '')
            },
            "hierarchy_for_llm": f"Probe命令 > {actual_probe_name.replace(' Probe命令', '')}",
            "category_path": f"Probe命令/{actual_filename.replace(' Probe命令.json', '')}",
            "levels": ["Probe命令", actual_probe_name.replace(' Probe命令', '')]
        }

        probe_commands = {}

        for key, value in data.items():
            if key == "example_leafnode":
                continue

            parts = key.split('/')
            if len(parts) >= 2:
                command_name = parts[-1]
                title_path = parts[:-1]

                # 生成Probe命令的cmd_id（使用PROBE前缀）
                module_prefix = self._get_module_prefix(module_name)
                cmd_code = command_name.replace('-', '_').replace('.', '_').replace(' ', '_').upper()
                if len(cmd_code) > 50:
                    cmd_code = cmd_code[:50]
                cmd_id = f"L91_PROBE_{module_prefix}_{cmd_code}"

                block_id = self._generate_block_id(key)
                command_type = self._identify_command_type(command_name)

                # 构建完整的层级路径
                hierarchy_parts = probe_press_structure.get("levels", []).copy()
                hierarchy_parts.append(command_name)
                hierarchy_path = " > ".join(hierarchy_parts)

                command_info = {
                    "cmd_id": cmd_id,
                    "cmd_name": command_name,
                    "full_key": key,
                    "content": value.get("content", ""),
                    "module": f"{module_name} Probe命令",
                    "module_id": f"PROBE_{self._get_module_prefix(module_name)}",
                    "title_path": title_path,
                    "block_id": block_id,
                    "command_type": command_type,
                    "is_probe_command": True,  # 标识为Probe命令
                    "related_module": module_name,  # 关联的模块
                    "press_structure": probe_press_structure,
                    "hierarchy_path": hierarchy_path,
                    "manual_path": relative_probe_path,
                    "manual_type": "probe",
                    "generated_at": datetime.now().isoformat()
                }

                probe_commands[key] = command_info
                self.stats["total_commands"] += 1

        print(f"  已处理 {len(probe_commands)} 条Probe命令")
        return probe_commands

    def process_command_manual(self, manual_path: Path) -> dict:
        print(f"\n处理命令手册: {manual_path.name}")
        data = self._load_json(manual_path)
        module_name = re.sub(r'^\d+-', '', manual_path.parent.name)
        press_structure = self._extract_press_structure(manual_path)
        category_id = press_structure.get("level_1", {}).get("id", "")

        # 生成相对路径（从 press 开始）
        parts = manual_path.parts
        press_idx = parts.index('press') if 'press' in parts else -1
        relative_manual_path = f"press/{'/'.join(parts[press_idx + 1:])}" if press_idx >= 0 else str(manual_path)

        command_index = {}

        for key, value in data.items():
            if key == "example_leafnode":
                continue
            parts = key.split('/')
            if len(parts) >= 3:
                command_name = parts[-1]
                title_path = parts[:-1]

                command_type = self._identify_command_type(command_name)

                # 构建完整的层级路径（使用副本避免修改原始列表）
                hierarchy_parts = press_structure.get("levels", []).copy()
                hierarchy_parts.append(command_name)
                hierarchy_path = " > ".join(hierarchy_parts)

                command_info = {
                    "cmd_id": cmd_id,
                    "cmd_name": command_name,
                    "full_key": key,
                    "content": value.get("content", ""),
                    "module": module_name,
                    "module_id": self._get_module_prefix(module_name),
                    "title_path": title_path,
                    "block_id": block_id,
                    "command_type": command_type,
                    "press_structure": press_structure,
                    "hierarchy_path": hierarchy_path,
                    "manual_path": relative_manual_path,
                    "manual_type": "command",
                    "is_probe_command": False,
                    "generated_at": datetime.now().isoformat()
                }

                command_index[key] = command_info
                self.stats["total_commands"] += 1

        # 自动处理对应的Probe命令
        # 获取领域名称（如：接口管理）用于备选查找
        category_name = press_structure.get("level_1", {}).get("name", "")
        probe_commands = self.process_probe_manual(module_name, category_id, category_name=category_name)
        command_index.update(probe_commands)

        return command_index

    def _build_indexes(self, commands: dict) -> dict:
        """构建辅助索引"""
        indexes = {
            "by_category": {},
            "by_type": {"display": [], "config": [], "reset": [], "undo": []},
            "by_module": {}
        }

        for cmd_info in commands.values():
            cmd_id = cmd_info["cmd_id"]
            cmd_type = cmd_info["command_type"]
            press_struct = cmd_info["press_structure"]

            # 按类型索引
            if cmd_type in indexes["by_type"]:
                indexes["by_type"][cmd_type].append(cmd_id)

            # 按模块索引
            level_2_name = press_struct.get("level_2", {}).get("name", "")
            if level_2_name:
                indexes["by_module"].setdefault(level_2_name, []).append(cmd_id)

            # 按类别层级索引
            level_1_name = press_struct.get("level_1", {}).get("name", "")
            if level_1_name:
                indexes["by_category"].setdefault(level_1_name, {})
                indexes["by_category"][level_1_name].setdefault(level_2_name, {})
                indexes["by_category"][level_1_name][level_2_name].setdefault(cmd_type, [])
                indexes["by_category"][level_1_name][level_2_name][cmd_type].append(cmd_id)

        return indexes

    def save_results(self, output_path: str, module_name: str = None) -> None:
        """
        保存处理结果到JSON文件

        Args:
            output_path: 输出目录路径
            module_name: 模块名称（用于生成输出文件名）
                       如果为 None，则使用默认文件名 command_ids.json
        """
        output_dir = Path(output_path)
        output_dir.mkdir(parents=True, exist_ok=True)

        # 生成输出文件名
        if module_name:
            # 清理模块名中的特殊字符，只保留字母数字
            clean_name = re.sub(r'[^a-zA-Z0-9]', '', module_name)
            output_filename = f"{clean_name}_command_ids.json"
        else:
            output_filename = "command_ids.json"

        # 构建命令索引和辅助索引
        commands_dict = self.results["commands"]
        indexes = self._build_indexes(commands_dict)

        # 统计普通命令和Probe命令
        probe_count = sum(1 for info in commands_dict.values() if info.get("is_probe_command", False))
        normal_count = len(commands_dict) - probe_count

        # 使用 cmd_id 作为 key（保证全局唯一性）
        commands_by_cmd_id = {info["cmd_id"]: info for info in commands_dict.values()}

        command_index = {
            "metadata": {
                "generated_at": datetime.now().isoformat(),
                "generator_version": "2.3.0",
                "description": "命令手册索引 - 普通命令 + Probe命令 + 全局唯一cmd_id",
                "cmd_id_format": "L{category_id}_{module_prefix}_{cmd_code}",
                "cmd_id_example": "L09_MOD_ISIS_DISPLAY_ISIS",
                "probe_cmd_id_format": "L91_PROBE_{module_prefix}_{cmd_code}",
                "probe_cmd_id_example": "L91_PROBE_MOD_ISIS_DISPLAY_ISIS_PEER"
            },
            "statistics": {
                "total_commands": len(commands_dict),
                "normal_commands": normal_count,
                "probe_commands": probe_count
            },
            "commands": commands_by_cmd_id,
            "indexes": indexes
        }

        output_file = output_dir / output_filename
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(command_index, f, ensure_ascii=False, indent=2)

        print(f"\n{'='*60}")
        print("结果已保存")
        print(f"命令索引: {output_file}")
        print(f"\n统计信息:")
        print(f"  总命令数: {self.stats['total_commands']}")
        print(f"  普通命令: {normal_count}")
        print(f"  Probe命令: {probe_count}")
        print(f"\n辅助索引: 按类别({len(indexes['by_category'])})、按类型({len(indexes['by_type'])})、按模块({len(indexes['by_module'])})")

def main(press_dir: str = None, manual_path: str = None, output_dir: str = None):
    """
    主函数：处理命令手册并生成索引

    Args:
        press_dir: press 目录的路径。如果为 None，则使用默认路径
                   默认为项目根目录下的 press 目录
        manual_path: 要处理的命令手册相对路径（相对于 press_dir）
                    例如：09-三层技术-IP路由/05-IS-IS/IS-IS命令.json
        output_dir: 输出目录路径（相对于 press_dir 的父目录）
                   默认为 map_press/id_index

    示例:
        # 使用默认路径
        main()

        # 指定 press 目录路径
        main(press_dir="/path/to/press")

        # 指定要处理的命令手册
        main(manual_path="09-三层技术-IP路由/05-IS-IS/IS-IS命令.json")
    """
    if press_dir is None:
        # 默认路径：项目根目录下的 press 目录
        project_root = Path(__file__).parent.parent
        press_dir = project_root / "press"
    else:
        press_dir = Path(press_dir)

    # 输出目录
    if output_dir is None:
        output_dir = press_dir.parent / "map_press" / "id_index"
    else:
        output_dir = Path(output_dir)

    print(f"Press 目录: {press_dir}")
    print(f"输出目录: {output_dir}\n")

    generator = ManualIDGenerator(press_dir)

    # 处理命令手册
    module_name = None
    if manual_path:
        # 使用指定的命令手册
        command_manual = press_dir / manual_path
        # 从路径中提取模块名（用于生成输出文件名）
        if len(command_manual.parts) >= 3:
            module_name_raw = command_manual.parts[-2]
            module_name = re.sub(r'^\d+-', '', module_name_raw)
    else:
        # 默认：IS-IS 命令手册
        command_manual = press_dir / "09-三层技术-IP路由" / "05-IS-IS" / "IS-IS命令.json"
        module_name = "IS-IS"

    if command_manual.exists():
        command_index = generator.process_command_manual(command_manual)
        generator.results["commands"].update(command_index)
    else:
        print(f"未找到命令手册: {command_manual}")
        print(f"请使用 --manual 参数指定命令手册路径")
        print(f"示例: --manual 09-三层技术-IP路由/05-IS-IS/IS-IS命令.json")
        return

    # 清理模块名中的特殊字符（只保留字母数字）
    if module_name:
        clean_name = re.sub(r'[^a-zA-Z0-9]', '', module_name)
        module_name = clean_name if clean_name else "commands"

    generator.save_results(str(output_dir), module_name=module_name)

if __name__ == "__main__":
    # 解析命令行参数
    parser = argparse.ArgumentParser(
        description="手册ID预生成脚本 - 处理命令手册并生成索引"
    )
    parser.add_argument(
        "--press-dir",
        type=str,
        default=None,
        help="press 目录的路径（默认：项目根目录下的 press 目录）"
    )
    parser.add_argument(
        "--manual",
        type=str,
        default=None,
        help="要处理的命令手册相对路径（相对于 press_dir）"
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default=None,
        help="输出目录路径（相对于 press_dir 的父目录）"
    )

    args = parser.parse_args()

    # 调用主函数
    main(
        press_dir=args.press_dir,
        manual_path=args.manual,
        output_dir=args.output_dir
    )
