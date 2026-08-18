"""
报告生成器

生成校验和修复结果的报告。


AI_FingerPrint_UUID: 20260521-OP91Wo6i
"""

from typing import List

from .models import ProcessingResult, Issue


class Reporter:
    """报告生成器"""

    def generate_console_report(self, result: ProcessingResult) -> str:
        """
        生成控制台报告

        Args:
            result: 处理结果

        Returns:
            str: 彩色控制台输出
        """
        lines = []

        # 统计信息
        total_issues = len(result.issues)
        auto_fixable = sum(1 for i in result.issues if i.auto_fixable)
        need_manual = total_issues - auto_fixable
        warnings = sum(1 for i in result.issues if i.severity.value == 'warning')

        lines.append(f"检测到问题: {total_issues} 个")
        lines.append(f"  可自动修复: {auto_fixable} 个")
        lines.append(f"  需手动处理: {need_manual} 个")
        lines.append(f"  警告提示: {warnings} 个")

        if result.fix_records:
            lines.append(f"\n已修复 {len(result.fix_records)} 个问题:")

            for record in result.fix_records[:5]:
                lines.append(f"  - {record.message}")
            if len(result.fix_records) > 5:
                lines.append(f"  ... 还有 {len(result.fix_records) - 5} 条修复记录")

        if need_manual > 0:
            lines.append(f"\n⚠️  存在 {need_manual} 个无法自动修复的问题:")
            manual_issues = [i for i in result.issues if not i.auto_fixable][:5]
            for issue in manual_issues:
                lines.append(f"  - {issue.type} (Line {issue.line_number}): {issue.message}")
            if need_manual > 5:
                lines.append(f"  ... 还有 {need_manual - 5} 个问题")

        return '\n'.join(lines)

    def generate_markdown_report(self, result: ProcessingResult) -> str:
        """
        生成 Markdown 格式的报告

        Args:
            result: 处理结果

        Returns:
            str: Markdown 格式报告
        """
        lines = []

        lines.append("# CheckCommand API 校验报告\n")
        lines.append(f"## 统计信息\n")
        lines.append(f"- 总问题数: {len(result.issues)} 个")
        lines.append(f"- 可自动修复: {sum(1 for i in result.issues if i.auto_fixable)} 个")
        lines.append(f"- 需手动处理: {sum(1 for i in result.issues if not i.auto_fixable)} 个")
        lines.append(f"- 警告提示: {sum(1 for i in result.issues if i.severity.value == 'warning')} 个")

        if result.fix_records:
            lines.append(f"\n## 修复记录\n")
            for i, record in enumerate(result.fix_records, 1):
                lines.append(f"### {i}. {record.issue_type}")
                lines.append(f"- 位置: Line {record.line_number}")
                lines.append(f"- 描述: {record.message}")
                lines.append(f"- 修复前: `{record.before}`")
                lines.append(f"- 修复后: `{record.after}`")
                lines.append("")

        if result.issues:
            lines.append(f"\n## 问题详情\n")

            # 按类型分组
            by_type = {}
            for issue in result.issues:
                if issue.type not in by_type:
                    by_type[issue.type] = []
                by_type[issue.type].append(issue)

            for issue_type, issues in by_type.items():
                lines.append(f"### {issue_type}\n")
                for issue in issues:
                    lines.append(f"- **Line {issue.line_number}**: {issue.message}")
                    if issue.suggestion:
                        lines.append(f"  - 建议: {issue.suggestion}")
                    lines.append("")

        return '\n'.join(lines)