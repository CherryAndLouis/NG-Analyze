"""
CheckCommand API 校验系统 - 主控模块

提供校验和修复 CheckCommand API 使用问题的功能。

使用示例:
    from checkcommand_validator import CheckCommandValidator

    validator = CheckCommandValidator(auto_fix_level='moderate')
    result = validator.validate_and_fix('script.py')

    if result.issues:
        print(f"检测到 {len(result.issues)} 个问题")
        print(f"已修复 {len(result.fix_records)} 个问题")

    # result.fixed_content 包含修复后的内容

AI_FingerPrint_UUID: 20260521-8vKFCIzv
"""

import os
from typing import Optional

from .models import ProcessingResult
from .detector import Detector
from .classifier import Classifier
from .fixer import Fixer
from .validator import Validator
from .reporter import Reporter


class CheckCommandValidator:
    """
    CheckCommand API 校验器主类

    协调检测、分类、修复和验证的完整流程。
    """

    def __init__(self, auto_fix_level: str = 'moderate'):
        """
        初始化校验器

        Args:
            auto_fix_level: 自动修复级别
                - 'none': 不自动修复
                - 'conservative': 仅修复 100% 确定的问题
                - 'moderate': 修复简单问题
                - 'aggressive': 尝试修复更多问题
        """
        self.auto_fix_level = auto_fix_level
        self.detector = Detector()
        self.classifier = Classifier()
        self.fixer = Fixer(auto_fix_level)
        self.validator = Validator()
        self.reporter = Reporter()

    def validate_and_fix(
        self,
        script_path: str,
        save_to_file: bool = True,
        create_backup: bool = True
    ) -> ProcessingResult:
        """
        完整的校验和修复流程

        Args:
            script_path: 脚本文件路径
            save_to_file: 是否保存修复后的内容到文件
            create_backup: 是否创建备份文件

        Returns:
            ProcessingResult: 处理结果
        """
        # 读取脚本
        with open(script_path, 'r', encoding='utf-8') as f:
            original_content = f.read()

        # 第1步: 检测问题
        issues = self.detector.detect(original_content)

        if not issues:
            return ProcessingResult(
                success=True,
                message="未检测到问题",
                original_content=original_content,
                fixed_content=original_content,
                issues=[],
                fix_records=[]
            )

        # 第2步: 分类问题
        classification = self.classifier.classify(issues)

        # 第3步: 修复可自动修复的问题
        fix_result = self.fixer.fix(original_content, classification.auto_fixable)

        # 第4步: 验证结果
        validation = self.validator.validate(fix_result.fixed_content)

        # 保存修复后的内容
        if save_to_file and fix_result.fixed_content != original_content:
            if create_backup:
                backup_path = f"{script_path}.backup"
                with open(backup_path, 'w', encoding='utf-8') as f:
                    f.write(original_content)

            with open(script_path, 'w', encoding='utf-8') as f:
                f.write(fix_result.fixed_content)

        # 第5步: 返回结果
        return ProcessingResult(
            success=validation.is_valid,
            message="处理完成",
            original_content=original_content,
            fixed_content=fix_result.fixed_content,
            issues=issues,
            fix_records=fix_result.fix_records,
            classification=classification,
            validation=validation
        )

    def validate_only(self, script_path: str) -> ProcessingResult:
        """
        仅校验，不修复

        Args:
            script_path: 脚本文件路径

        Returns:
            ProcessingResult: 处理结果
        """
        # 读取脚本
        with open(script_path, 'r', encoding='utf-8') as f:
            original_content = f.read()

        # 检测问题
        issues = self.detector.detect(original_content)

        # 分类问题
        classification = self.classifier.classify(issues)

        return ProcessingResult(
            success=True,
            message="校验完成",
            original_content=original_content,
            fixed_content=original_content,
            issues=issues,
            fix_records=[],
            classification=classification
        )

    def get_console_report(self, result: ProcessingResult) -> str:
        """
        生成控制台报告

        Args:
            result: 处理结果

        Returns:
            str: 控制台报告
        """
        return self.reporter.generate_console_report(result)

    def get_markdown_report(self, result: ProcessingResult) -> str:
        """
        生成 Markdown 报告

        Args:
            result: 处理结果

        Returns:
            str: Markdown 报告
        """
        return self.reporter.generate_markdown_report(result)


def validate_and_fix_checkcommand_api(
    script_path: str,
    auto_fix_level: str = 'moderate',
    save_to_file: bool = True
) -> ProcessingResult:
    """
    便捷函数：校验并修复 CheckCommand API 使用问题

    Args:
        script_path: 脚本文件路径
        auto_fix_level: 自动修复级别
        save_to_file: 是否保存修复后的内容

    Returns:
        ProcessingResult: 处理结果

    Example:
        >>> result = validate_and_fix_checkcommand_api('test.py')
        >>> if result.issues:
        ...     print(f"检测到 {len(result.issues)} 个问题")
    """
    validator = CheckCommandValidator(auto_fix_level=auto_fix_level)
    return validator.validate_and_fix(script_path, save_to_file=save_to_file)