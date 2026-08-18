#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Press配置手册和命令手册图片路径修复工具

功能：
1. 扫描press目录下所有配置手册（*配置.json）和命令手册（*命令.json）JSON文件
2. 识别并转换图片路径（Windows绝对路径 -> Linux可访问路径）
3. 自动删除图片后的宽高属性（如 {width="5.673in" height="1.657in"}）
4. 转换.wmf和.emf格式图片为.png（方便模型读取）
5. 生成图片路径映射报告
6. 可选：直接修改JSON文件
7. 可选：修改前备份原文件

使用方法：
    # 预览模式（不修改文件）
    python fix_image_paths.py --preview

    # 执行模式（修改文件，不备份）
    python fix_image_paths.py --apply

    # 执行模式（修改文件并备份）
    python fix_image_paths.py --apply --backup

    # 处理指定模块
    python fix_image_paths.py --module ARP --apply

    # 生成详细报告
    python fix_image_paths.py --report
AI_FingerPrint_UUID: 20260428-B0z7vpVX
"""

import os
import re
import json
import shutil
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Tuple
import argparse


class ImagePathFixer:
    """图片路径修复器"""

    def __init__(self, press_root="", backup=False, convert_images=False):
        self.press_root = Path(press_root)
        if not self.press_root.exists():
            raise ValueError(f"Press目录不存在: {press_root}")

        # 是否备份原文件
        self.backup = backup

        # 是否转换图片格式
        self.convert_images = convert_images

        # 统计信息
        self.stats = {
            'total_files': 0,
            'files_with_images': 0,
            'total_images': 0,
            'fixed_images': 0,
            'removed_attributes': 0,  # 新增：删除的宽高属性数
            'converted_images': 0,  # 新增：转换的图片数
            'failed_conversions': [],  # 新增：转换失败的图片列表
            'errors': []
        }

        # 图片路径映射
        self.image_mappings = []

    def find_config_files(self, module_filter: str = None) -> List[Path]:
        """
        查找所有配置手册和命令手册JSON文件

        支持多种目录结构：
        1. 标准结构：press/领域/模块/*配置.json 或 *命令.json
        2. 特殊结构1：press/领域/*命令.json（领域下直接有JSON文件，如 91-Probe命令/）
        3. 特殊结构2：press/特殊目录/*命令.json（直接在press根目录下）

        Args:
            module_filter: 模块名过滤（如"ARP"），None表示处理所有模块

        Returns:
            配置文件路径列表
        """
        config_files = set()  # 使用set避免重复

        # 遍历press根目录下的所有一级目录
        for domain_dir in self.press_root.iterdir():
            if not domain_dir.is_dir():
                continue

            # 在这个目录下直接查找JSON文件（处理特殊结构1和2）
            direct_files = []
            for file in domain_dir.glob("*命令.json"):
                direct_files.append(file)
            for file in domain_dir.glob("*配置.json"):
                direct_files.append(file)

            # 模块名过滤
            if direct_files:
                if module_filter:
                    filtered = []
                    for file in direct_files:
                        # 从文件名中提取模块名
                        module_name = file.stem.replace('配置', '').replace('命令', '')
                        if module_filter.lower() in module_name.lower():
                            filtered.append(file)
                    config_files.update(filtered)
                else:
                    config_files.update(direct_files)

            # 遍历模块目录（处理标准结构）
            for module_dir in domain_dir.iterdir():
                if not module_dir.is_dir():
                    continue

                # 查找配置JSON文件和命令JSON文件
                for file in module_dir.glob("*配置.json"):
                    # 模块名过滤
                    if module_filter:
                        module_name = module_dir.name.split('-', 1)[-1] if '-' in module_dir.name else module_dir.name
                        if module_filter.lower() not in module_name.lower():
                            continue
                    config_files.add(file)

                for file in module_dir.glob("*命令.json"):
                    # 模块名过滤
                    if module_filter:
                        module_name = module_dir.name.split('-', 1)[-1] if '-' in module_dir.name else module_dir.name
                        if module_filter.lower() not in module_name.lower():
                            continue
                    config_files.add(file)

        return sorted(config_files)

    def extract_image_info(self, content: str) -> List[Dict]:
        r"""
        从内容中提取图片信息

        支持两种格式：
        1. Windows路径格式：![alt](D:\Documents\...\image.emf){width="..." height="..."}
        2. Linux路径格式：![图片](/home/g23702/project/press/...\image.emf){width="..." height="..."}

        会自动捕获并删除图片后的宽高属性

        Args:
            content: 配置内容

        Returns:
            图片信息列表
        """
        images = []
        import re

        # 使用正则表达式统一处理两种格式
        # 格式1: Windows路径：![alt](D:\Documents\...)\{width="..." height="..."}
        # 格式2: Linux路径：![图片](/path/to/file.ext)\{width="..." height="..."}
        # 匹配任意图片标记，包括可选的宽高属性
        pattern = r'!\[[^\]]*\]\(([^)]+\.(?:emf|wmf|png|jpg|jpeg|gif|svg))\)(\s*\{[^}]*\})?'

        for match in re.finditer(pattern, content, re.DOTALL):
            full_match = match.group(0)  # 完整匹配，包括宽高属性
            image_path = match.group(1)   # 图片路径

            # 处理Windows路径
            if 'D:' in image_path or image_path.startswith('D:'):
                # 提取相对路径
                path_part = image_path

                # 提取相对路径
                v9b_idx = path_part.find('V9B88_MD')
                if v9b_idx != -1:
                    relative_path = path_part[v9b_idx + len('V9B88_MD\\'):].replace('\\', '/')
                else:
                    relative_path = path_part.replace('D:\\Documents\\press文档\\V9B88_MD\\', '').replace('\\', '/')

                # 提取图片文件名
                image_filename = relative_path.split('/')[-1]

                images.append({
                    'original_path': path_part,
                    'relative_path': relative_path,
                    'image_filename': image_filename,
                    'full_match': full_match
                })
            else:
                # 处理Linux路径
                # 从Linux路径中提取相对路径
                # 例如：/home/g23702/project/press/08-三层技术-IP业务/01-ARP/ARP配置/media/image1.emf
                if '/press/' in image_path:
                    relative_path = image_path.split('/press/', 1)[1]
                else:
                    # 如果路径中没有/press/，尝试其他方式提取
                    relative_path = '/'.join(image_path.split('/')[-4:])  # 取最后4段

                # 提取图片文件名
                image_filename = relative_path.split('/')[-1]

                images.append({
                    'original_path': image_path,
                    'relative_path': relative_path,
                    'image_filename': image_filename,
                    'full_match': full_match
                })

        return images

    def convert_to_png(self, image_path: Path) -> Path:
        """
        将.wmf或.emf格式图片转换为.png格式

        支持多种转换工具：
        1. ImageMagick (convert/magick命令)
        2. Inkscape
        3. libwmf (wmftopng命令)
        4. LibreOffice (通过ImageMagick delegate)

        Args:
            image_path: 原始图片路径

        Returns:
            转换后的.png图片路径，如果不需要转换或转换失败则返回原路径
        """
        # 检查是否是需要转换的格式
        if image_path.suffix.lower() not in ['.wmf', '.emf']:
            return image_path

        # 生成.png文件路径
        png_path = image_path.with_suffix('.png')

        # 如果.png文件已存在，直接使用
        if png_path.exists():
            # 复用已有的png文件
            self.stats['converted_images'] += 1
            return png_path

        # 如果原文件不存在，返回原路径
        if not image_path.exists():
            # 记录文件不存在
            self.stats['failed_conversions'].append({
                'image': str(image_path),
                'reason': '原文件不存在'
            })
            return image_path

        # 尝试多种转换工具
        converters = [
            # Inkscape（推荐，对WMF/EMF支持较好）
            {
                'name': 'Inkscape',
                'cmd': ['inkscape', str(image_path), '--export-type=png', '--export-filename', str(png_path)],
                'check_cmd': 'inkscape'
            },
            # ImageMagick magick命令
            {
                'name': 'ImageMagick magick',
                'cmd': ['magick', str(image_path), str(png_path)],
                'check_cmd': 'magick'
            },
            # ImageMagick convert命令
            {
                'name': 'ImageMagick convert',
                'cmd': ['convert', str(image_path), str(png_path)],
                'check_cmd': 'convert'
            },
            # libwmf (wmftopng，仅支持WMF)
            {
                'name': 'wmftopng',
                'cmd': ['wmftopng', str(image_path), str(png_path)],
                'check_cmd': 'wmftopng',
                'valid_only': ['.wmf']  # 仅对.wmf文件有效
            }
        ]

        errors = []

        for converter in converters:
            # 检查工具是否可用
            try:
                # 检查命令是否存在
                if subprocess.run(['which', converter['check_cmd']],
                                capture_output=True, timeout=5).returncode != 0:
                    continue

                # 检查是否仅对特定格式有效
                if 'valid_only' in converter:
                    if image_path.suffix.lower() not in converter['valid_only']:
                        continue

                # 尝试转换
                result = subprocess.run(converter['cmd'],
                                      capture_output=True, text=True, timeout=30)

                if result.returncode == 0 and png_path.exists() and png_path.stat().st_size > 0:
                    # 转换成功
                    self.stats['converted_images'] += 1
                    return png_path
                else:
                    # 记录错误信息
                    error_msg = result.stderr.strip() if result.stderr else '未知错误'
                    errors.append(f"{converter['name']}: {error_msg}")

            except (subprocess.TimeoutExpired, FileNotFoundError, Exception) as e:
                errors.append(f"{converter['name']}: {str(e)}")
                continue

        # 所有转换工具都失败，记录失败信息
        failure_reason = f"所有转换工具均失败: {'; '.join(errors[:2])}"  # 只保留前2个错误
        self.stats['failed_conversions'].append({
            'image': str(image_path),
            'reason': failure_reason
        })

        return image_path

    def convert_image_path(self, original_path: str, relative_path: str, convert_images: bool = False) -> str:
        """
        转换图片路径为Linux可访问格式

        Args:
            original_path: 原始Windows路径
            relative_path: 相对路径
            convert_images: 是否转换图片格式为.png

        Returns:
            转换后的路径
        """
        # 转换为Linux路径格式，使用self.press_root
        linux_path = self.press_root / relative_path

        # 如果需要转换图片格式
        if convert_images:
            linux_path = self.convert_to_png(linux_path)

        # 生成新的图片标记（简化格式）
        return f'![图片]({linux_path})'

    def fix_config_file(self, config_file: Path, dry_run: bool = True) -> Dict:
        """
        修复单个配置文件中的图片路径

        Args:
            config_file: 配置文件路径
            dry_run: 是否为预览模式（True不修改文件）

        Returns:
            修复结果信息
        """
        result = {
            'file': str(config_file),
            'module': config_file.parent.name,
            'images_found': 0,
            'images_fixed': 0,
            'success': False,
            'error': None,
            'backup_file': None
        }

        try:
            # 读取JSON文件
            with open(config_file, 'r', encoding='utf-8') as f:
                data = json.load(f)

            # 处理每个配置项
            total_images = 0
            for key, value in data.items():
                if 'content' not in value:
                    continue

                content = value['content']
                images = self.extract_image_info(content)

                if images:
                    total_images += len(images)
                    result['images_found'] += len(images)

                    # 记录图片映射
                    for img in images:
                        self.image_mappings.append({
                            'module': result['module'],
                            'config_key': key,
                            'original_path': img['original_path'],
                            'relative_path': img['relative_path'],
                            'image_filename': img['image_filename'],
                            'new_path': str(self.press_root / img['relative_path'])
                        })

                    # 替换图片路径
                    new_content = content
                    for img in images:
                        old_mark = img['full_match']
                        new_mark = self.convert_image_path(img['original_path'], img['relative_path'],
                                                            convert_images=self.convert_images)

                        # 统计删除的宽高属性
                        if '{width=' in old_mark or '{height=' in old_mark:
                            self.stats['removed_attributes'] += 1

                        new_content = new_content.replace(old_mark, new_mark)

                    value['content'] = new_content
                    result['images_fixed'] += len(images)

            # 如果有图片且不是预览模式，保存文件
            if total_images > 0 and not dry_run:
                # 如果启用备份，先备份原文件
                if self.backup:
                    backup_file = config_file.with_suffix('.json.backup')
                    shutil.copy2(config_file, backup_file)
                    result['backup_file'] = str(backup_file)

                # 保存修改后的文件
                with open(config_file, 'w', encoding='utf-8') as f:
                    json.dump(data, f, ensure_ascii=False, indent=4)

                result['success'] = True
            elif total_images > 0:
                # 预览模式
                result['success'] = True
            else:
                result['success'] = True

            # 更新统计
            self.stats['total_files'] += 1
            if total_images > 0:
                self.stats['files_with_images'] += 1
                self.stats['total_images'] += total_images
                self.stats['fixed_images'] += result['images_fixed']

        except Exception as e:
            result['error'] = str(e)
            self.stats['errors'].append({
                'file': str(config_file),
                'error': str(e)
            })

        return result

    def process_all(self, module_filter: str = None, dry_run: bool = True) -> List[Dict]:
        """
        处理所有配置文件

        Args:
            module_filter: 模块名过滤
            dry_run: 是否为预览模式

        Returns:
            处理结果列表
        """
        config_files = self.find_config_files(module_filter)
        results = []

        print(f"\n找到 {len(config_files)} 个配置文件")
        print(f"模式: {'预览（不修改文件）' if dry_run else '执行（将修改文件）'}\n")

        for i, config_file in enumerate(config_files, 1):
            print(f"[{i}/{len(config_files)}] 处理: {config_file.relative_to(self.press_root)}")
            result = self.fix_config_file(config_file, dry_run)
            results.append(result)

            if result['images_found'] > 0:
                print(f"  ✓ 找到 {result['images_found']} 个图片")
                if not dry_run and result['backup_file']:
                    print(f"  ✓ 已备份到: {Path(result['backup_file']).name}")
            if result['error']:
                print(f"  ✗ 错误: {result['error']}")

        # 如果启用了图片转换且有失败，显示警告
        if self.convert_images and self.stats['failed_conversions']:
            print(f"\n⚠ 警告: {len(self.stats['failed_conversions'])} 个图片转换失败")
            print("提示: 安装 inkscape 可以提高转换成功率")
            print("```bash")
            print("sudo apt install -y inkscape")
            print("```")

            # 显示前3个失败示例
            print("\n失败示例:")
            for failure in self.stats['failed_conversions'][:3]:
                print(f"  - {Path(failure['image']).name}")
                print(f"    原因: {failure['reason']}")

            if len(self.stats['failed_conversions']) > 3:
                print(f"  ... 还有 {len(self.stats['failed_conversions']) - 3} 个失败")
            print()

        return results

    def generate_report(self, results: List[Dict], output_file: str = None):
        """
        生成详细报告

        Args:
            results: 处理结果列表
            output_file: 输出文件路径（可选）
        """
        report_lines = []
        report_lines.append("=" * 80)
        report_lines.append("Press配置手册图片路径修复报告")
        report_lines.append("=" * 80)
        report_lines.append(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report_lines.append("")

        # 统计信息
        report_lines.append("## 统计信息")
        report_lines.append(f"总文件数: {self.stats['total_files']}")
        report_lines.append(f"包含图片的文件数: {self.stats['files_with_images']}")
        report_lines.append(f"图片总数: {self.stats['total_images']}")
        report_lines.append(f"修复的图片数: {self.stats['fixed_images']}")
        report_lines.append(f"删除的宽高属性数: {self.stats['removed_attributes']}")
        if self.convert_images:
            report_lines.append(f"转换为PNG的图片数: {self.stats['converted_images']}")
            report_lines.append(f"转换失败的图片数: {len(self.stats['failed_conversions'])}")
        report_lines.append(f"错误数: {len(self.stats['errors'])}")
        report_lines.append("")

        # 详细结果
        report_lines.append("## 详细结果")
        for result in results:
            if result['images_found'] > 0 or result['error']:
                report_lines.append(f"\n### {result['module']}")
                report_lines.append(f"文件: {result['file']}")
                if result['images_found'] > 0:
                    report_lines.append(f"找到图片: {result['images_found']}")
                    report_lines.append(f"修复图片: {result['images_fixed']}")
                if result['backup_file']:
                    report_lines.append(f"备份文件: {result['backup_file']}")
                if result['error']:
                    report_lines.append(f"错误: {result['error']}")

        # 图片映射表
        if self.image_mappings:
            report_lines.append("\n## 图片路径映射")
            report_lines.append("")
            for mapping in self.image_mappings[:20]:  # 只显示前20个
                report_lines.append(f"模块: {mapping['module']}")
                report_lines.append(f"  原路径: {mapping['original_path']}")
                report_lines.append(f"  新路径: {mapping['new_path']}")
                report_lines.append("")

            if len(self.image_mappings) > 20:
                report_lines.append(f"... 还有 {len(self.image_mappings) - 20} 个映射")

        # 转换失败的图片列表
        if self.stats['failed_conversions']:
            report_lines.append("\n## 转换失败的图片")
            report_lines.append("提示：安装 inkscape 可以提高转换成功率")
            report_lines.append("```bash")
            report_lines.append("sudo apt install -y inkscape")
            report_lines.append("```")
            report_lines.append("")

            for failure in self.stats['failed_conversions'][:50]:  # 只显示前50个
                report_lines.append(f"**图片**: {failure['image']}")
                report_lines.append(f"  **原因**: {failure['reason']}")
                report_lines.append("")

            if len(self.stats['failed_conversions']) > 50:
                report_lines.append(f"... 还有 {len(self.stats['failed_conversions']) - 50} 个转换失败")

        # 错误列表
        if self.stats['errors']:
            report_lines.append("\n## 错误列表")
            for error in self.stats['errors']:
                report_lines.append(f"- {error['file']}: {error['error']}")

        report_lines.append("\n" + "=" * 80)

        report_content = "\n".join(report_lines)

        # 输出到文件或控制台
        if output_file:
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write(report_content)
            print(f"\n报告已保存到: {output_file}")
        else:
            print("\n" + report_content)

    def generate_image_index(self, output_file: str = "image_index.json"):
        """
        生成图片索引文件

        Args:
            output_file: 输出文件路径
        """
        # 按模块分组
        index = {}
        for mapping in self.image_mappings:
            module = mapping['module']
            if module not in index:
                index[module] = []

            index[module].append({
                'config_key': mapping['config_key'],
                'original_path': mapping['original_path'],
                'new_path': mapping['new_path'],
                'image_filename': mapping['image_filename']
            })

        # 保存索引
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(index, f, ensure_ascii=False, indent=2)

        print(f"\n图片索引已保存到: {output_file}")


def main():
    # 获取脚本所在目录
    script_dir = Path(__file__).parent.absolute()

    # 默认press根目录
    # 脚本在 /project/tools/ 下
    # press目录在 /project/press/ 下
    # 所以需要向上两级
    default_press_root = script_dir.parent

    parser = argparse.ArgumentParser(description='Press配置手册图片路径修复工具')
    parser.add_argument('--preview', action='store_true', help='预览模式（不修改文件）')
    parser.add_argument('--apply', action='store_true', help='执行模式（修改文件）')
    parser.add_argument('--backup', action='store_true', help='修改文件前进行备份（默认不备份）')
    parser.add_argument('--convert', action='store_true', help='转换.wmf和.emf图片为.png格式（默认不转换）')
    parser.add_argument('--module', type=str, help='只处理指定模块（如ARP）')
    parser.add_argument('--report', type=str, help='生成报告到指定文件')
    parser.add_argument('--index', action='store_true', help='生成图片索引文件')
    parser.add_argument('--press-root', type=str, default=str(default_press_root),
                       help=f'Press根目录（默认：{default_press_root}）')

    args = parser.parse_args()

    # 默认为预览模式
    dry_run = not args.apply

    # 创建修复器
    try:
        fixer = ImagePathFixer(args.press_root, backup=args.backup, convert_images=args.convert)
    except ValueError as e:
        print(f"错误: {e}")
        return 1

    # 处理配置文件
    print("=" * 80)
    print("Press配置手册图片路径修复工具")
    print("=" * 80)

    results = fixer.process_all(module_filter=args.module, dry_run=dry_run)

    # 生成报告
    if args.report:
        fixer.generate_report(results, args.report)
    else:
        fixer.generate_report(results)

    # 生成图片索引
    if args.index:
        fixer.generate_image_index()

    # 如果是执行模式，显示提示信息
    if not dry_run:
        print("\n重要提示：")
        if args.backup:
            print("- 原文件已备份为 *.json.backup")
            print("- 如需恢复，可以使用备份文件覆盖原文件")
        else:
            print("- 未启用备份，原文件已被直接修改")
            print("- 建议使用版本控制系统（如Git）管理文件")

    return 0


if __name__ == '__main__':
    exit(main())
