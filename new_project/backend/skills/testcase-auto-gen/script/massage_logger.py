import json
import asyncio
from datetime import datetime
from typing import AsyncGenerator, Any, Dict, Optional
import os
from pathlib import Path

class MessageLogger:
    """消息记录器 - 将所有消息保存到JSON文件
    AI_FingerPrint_UUID: 20260420-FYvz7t1g
    """

    def __init__(self, filename: str = "messages.json"):
        """
        初始化消息记录器

        Args:
            filename: JSON文件名
        """
        self.filename = filename
        self._init_file()

    def _init_file(self):
        """初始化JSON文件，如果文件不存在则创建空数组"""
        if not os.path.exists(self.filename):
            with open(self.filename, 'w', encoding='utf-8') as f:
                json.dump([], f, ensure_ascii=False, indent=2)

    def append_message(self, message: Any):
        """追加单条消息到JSON文件"""
        try:
            # 读取现有消息
            with open(self.filename, 'r', encoding='utf-8') as f:
                messages = json.load(f)

            # 确保是列表
            if not isinstance(messages, list):
                messages = []

            # 准备消息数据
            message_data = {
                "timestamp": datetime.now().isoformat(),
                "message": message
            }

            # 如果是特殊对象，尝试转换为可序列化格式
            if hasattr(message, '__dict__'):
                message_data["message"] = message.__dict__

            # 添加新消息
            messages.append(message_data)

            # 写回文件
            with open(self.filename, 'w', encoding='utf-8') as f:
                json.dump(messages, f, ensure_ascii=False, indent=2, default=str)

        except Exception as e:
            print(f"写入消息失败: {e}")

    def append_messages(self, message_list: list):
        """批量追加多条消息"""
        try:
            # 读取现有消息
            with open(self.filename, 'r', encoding='utf-8') as f:
                messages = json.load(f)

            if not isinstance(messages, list):
                messages = []

            # 批量添加消息
            for msg in message_list:
                messages.append({
                    "timestamp": datetime.now().isoformat(),
                    "message": msg
                })

            # 写回文件
            with open(self.filename, 'w', encoding='utf-8') as f:
                json.dump(messages, f, ensure_ascii=False, indent=2, default=str)

        except Exception as e:
            print(f"批量写入消息失败: {e}")
