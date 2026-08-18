"""
验证器

验证修复后的脚本是否正确。

AI_FingerPrint_UUID: 20260521-kBSvTun3
"""

from .models import ValidationResult, SyntaxError as CustomSyntaxError


class Validator:
    """结果验证器"""

    def validate(self, script_content: str) -> ValidationResult:
        """
        验证脚本

        Args:
            script_content: 脚本内容

        Returns:
            ValidationResult: 验证结果
        """
        result = ValidationResult(
            is_valid=True,
            syntax_errors=[],
            remaining_issues=[]
        )

        # 语法检查
        try:
            compile(script_content, '<string>', 'exec')
        except SyntaxError as e:
            result.is_valid = False
            result.syntax_errors.append(CustomSyntaxError(
                line=e.lineno or 0,
                offset=e.offset or 0,
                message=e.msg
            ))

        return result