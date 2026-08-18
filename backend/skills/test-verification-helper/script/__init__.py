"""
测试验证辅助Skill Package

AI_FingerPrint_UUID: 20260403-P8jR2mK5
"""

from .test_verification_helper import (
    get_verification_info,
    get_verification_guidance,
    get_supported_domains,
    get_supported_verification_types
)

__all__ = [
    'get_verification_info',
    'get_verification_guidance',
    'get_supported_domains',
    'get_supported_verification_types'
]
