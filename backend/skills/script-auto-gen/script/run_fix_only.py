#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
run_fix_only.py

目的：从原流水线程序中摘选“部署环境→运行→失败提取→script-fix修复→回滚→重跑→最终卸载”的能力。
要求：与原程序相关逻辑尽量保持一致（入参、API调用、日志落盘、快照留痕、回滚与卸载）。

在保持原始逻辑 1:1 不变的前提下，新增三种能力：
1. 批处理能力：
   - 支持 --root-dir：遍历父目录下（可递归）所有包含 *.topox 的用例目录
   - 每个用例目录内可通过 --script-glob 指定脚本匹配规则（默认 test_*.py,test_case_0.py）
   - 批处理模式下：每个用例创建一个新的 RunFixOnlyProcessor 实例（避免状态串扰，且不改类内部逻辑）

2. 直接指定执行机IP（--executor-ip）：
   - 在部署时指定执行机IP，无需通过代理分配
   - 提高部署确定性

3. 快速执行模式（--executor-ip + --tbdx-file）：
   - 跳过环境部署（5-10分钟），直接使用已部署的TBDx环境
   - 适用于：环境已部署，需要快速验证修复的场景

用法示例（单用例，原行为不变）：
  python3 run_fix_only.py \
    --work-dir /path/to/case_dir \
    --version-path "\\\\\10.153.3.229\\软件平台3\\V7DEV\\...\\version\\release" \
    --max-fix-rounds 10

用法示例（批处理）：
  python3 run_fix_only.py \
    --root-dir /home/c22527/project/h16540/.temp_pipeline_work \
    --recursive \
    --script-glob "test_*.py,test_case_0.py" \
    --version-path "\\\\\10.153.3.229\\软件平台3\\V7DEV\\...\\version\\release" \
    --max-fix-rounds 10

用法示例（直接指定执行机）：
  python3 run_fix_only.py \
    --work-dir /path/to/case_dir \
    --version-path "\\\\\10.153.3.229\\软件平台3\\V7DEV\\...\\version\\release" \
    --executor-ip 10.141.187.13 \
    --max-fix-rounds 10

用法示例（快速执行模式）：
  python3 run_fix_only.py \
    --work-dir /path/to/case_dir \
    --executor-ip 10.141.187.13 \
    --tbdx-file environment.tbdx \
    --script test_case.py \
    --max-fix-rounds 10

用法示例（批处理快速执行）：
  python3 run_fix_only.py \
    --root-dir /home/c22527/project/h16540/.temp_pipeline_work \
    --recursive \
    --script-glob "test_*.py,test_case_0.py" \
    --executor-ip 10.141.187.13 \
    --tbdx-file environment.tbdx \
    --max-fix-rounds 10

目录要求（work-dir 内）：
  - test_*.py            # 必须
  - conftest.py          # 可选（存在则上传）
  - *.topox              # 部署模式下必须（任意topox文件）；TBDX模式下可选但建议保留
  - environment.tbdx     # 必须（快速执行模式下）
  - test_case.yaml       # 可选（用于修复prompt增强）
  - spec.md 或 templeate/spec.md  # 可选（用于修复prompt增强）

日期：2026-03-25
更新：2026-04-13（新增快速执行模式）

AI_FingerPrint_UUID: 20260325-rWVi36nT
"""

import os
import json
import glob
import shutil
import argparse
import asyncio
from typing import Dict, Optional, List, Tuple

# ----------------------------
# 与原程序一致：清除代理环境变量
# ----------------------------
proxy_vars = ["http_proxy", "https_proxy", "HTTP_PROXY", "HTTPS_PROXY"]
#for var in proxy_vars:
    #os.environ.pop(var, None)

# ----------------------------
# 与原程序一致：设置Anthropic相关环境变量
# ----------------------------
os.environ["ANTHROPIC_BASE_URL"] = "http://10.144.41.149:4000/"
os.environ["ANTHROPIC_AUTH_TOKEN"] = "xx"

# ----------------------------
# 依赖：与原程序一致的模块
# ----------------------------
from claude_agent_sdk import query, ClaudeAgentOptions
from massage_logger import MessageLogger

from example_upload_topox import upload_topox_and_deploy
from example_upload_scripts import upload_scripts_and_run
from example_quick_run import quick_run_scripts
from example_undeploy import undeploy_environment
from get_error_msg import extract_error_summary
from test_intent_extractor import extract_test_intent, format_test_intent_for_prompt


class RunFixOnlyProcessor:
    """只负责：部署环境/运行/修复/回滚/卸载（环境复用模式）"""

    def __init__(
        self,
        version_path: str = None,  # 改为可选参数
        max_fix_rounds: int = 10,
        executor_ip: str = None,
        tbdx_file: str = None,
        use_proxy: bool = True  # 新增参数，默认True保持兼容
    ):
        self.version_path = version_path
        self.max_fix_rounds = max_fix_rounds
        self.executor_ip = executor_ip  # 指定的执行机IP（可选）
        self.tbdx_file = tbdx_file    # TBDX文件路径（可选，用于快速执行模式）
        self.current_executor_ip = ""  # 实际使用的执行机IP
        self.use_proxy = use_proxy  # 是否通过代理执行

        # 验证参数组合
        if tbdx_file and not executor_ip:
            raise ValueError("快速执行模式（--tbdx-file）必须同时指定执行机IP（--executor-ip）")

        # 新增：仅在部署模式下要求version_path
        if not tbdx_file and not version_path:
            raise ValueError("部署模式必须提供--version-path参数（TBDX快速执行模式不需要此参数）")

    async def run_and_fix_until_pass(
        self,
        script_file: str,
        work_dir: str,
        topo_file: str,
    ) -> bool:
        """
        环境复用修复模式或快速执行模式：
          - 循环外部署一次（或跳过部署）
          - 循环内每轮：运行→失败提取→修复→回滚→下一轮
          - finally统一卸载（快速模式不卸载）
        """
        # 判断使用哪种模式
        is_quick_mode = bool(self.tbdx_file and self.executor_ip)
        mode_name = "快速执行（TBDx模式）" if is_quick_mode else "Run&Fix Only（环境复用）"

        print(f"\n{'='*80}")
        print(f"🚀 {mode_name}")
        print(f"{'='*80}")
        print(f"work_dir: {work_dir}")
        print(f"script  : {script_file}")
        if is_quick_mode:
            print(f"tbdx    : {self.tbdx_file}")
            print(f"executor: {self.executor_ip} (指定)")
        else:
            print(f"topo    : {topo_file}")
            print(f"version : {self.version_path}")
        print(f"max_fix_rounds: {self.max_fix_rounds}")
        print(f"{'='*80}\n")

        # 快速执行模式：不部署环境
        if is_quick_mode:
            print(f"    ⚡ 快速执行模式：跳过环境部署，直接使用TBDx指定的已部署环境")

            # 增加IP格式验证
            import re
            if not re.match(r'^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}$', self.executor_ip):
                print(f"    ❌ 指定的执行机IP格式无效: {self.executor_ip}")
                return False

            self.current_executor_ip = self.executor_ip
            print(f"    ✅ 使用执行机: {self.current_executor_ip}\n")
        # 部署模式：循环外部署一次环境
        else:
            print(f"    🚀 部署测试环境（所有修复轮次将复用此环境）...")
            deploy_success = self._deploy_environment(topo_file)
            if not deploy_success:
                print(f"    ❌ 环境部署失败，无法继续")
                return False

            print(f"    ✅ 环境部署成功，executor_ip: {self.current_executor_ip}")
            print(f"    💡 后续所有修复轮次将复用此环境\n")

        try:
            # 2) 修复循环
            for round_num in range(1, self.max_fix_rounds + 1):
                print(f"\n    🎯 第 {round_num}/{self.max_fix_rounds} 轮运行测试...")

                # 与原程序一致：轮次目录为 work_dir/{round_num-1}
                round_dir = os.path.join(work_dir, str(round_num - 1))
                os.makedirs(round_dir, exist_ok=True)

                # 与原程序一致：保存脚本+conftest快照
                self._save_round_snapshots(script_file, work_dir, round_dir)

                # 运行脚本（根据模式选择不同的运行方法）
                if is_quick_mode:
                    # 快速执行模式：直接使用TBDx运行
                    result = self._quick_run(
                        script_file=script_file,
                        work_dir=work_dir,
                        round_dir=round_dir,
                        use_proxy=self.use_proxy  # 传递use_proxy参数
                    )
                else:
                    # 部署模式：使用原有的运行方法
                    result = self._run_script_with_executor(
                        script_file=script_file,
                        work_dir=work_dir,
                        executor_ip=self.current_executor_ip,
                        round_dir=round_dir,
                        use_proxy=self.use_proxy  # 传递use_proxy参数
                    )

                # 判断是否通过
                if self._is_test_passed(result):
                    print(f"    ✅ 测试通过！")
                    return True

                # 修复前回滚（快速执行模式不需要回滚）
                if not is_quick_mode:
                    print(f"    🧹 修复前回滚配置...")
                    self._rollback_config(self.current_executor_ip)

                # 提取错误摘要
                print(f"    ⚠️  测试未通过，分析错误...")
                error_summary = self._extract_error_summary(result)
                if not error_summary:
                    print(f"    ⚠️  无法提取错误信息，停止修复")
                    return False

                error_str = str(error_summary) if error_summary else "未知错误"
                print(f"    📋 错误摘要: {error_str[:200]}...")

                # 调用 script-fix skill 修复
                print(f"    🔧 尝试修复...")
                fix_success = await self._call_script_fix_skill(
                    script_file=script_file,
                    error_summary=error_str,
                    work_dir=work_dir,
                    round_dir=round_dir
                )
                if not fix_success:
                    print(f"    ❌ 修复失败，但继续尝试...")

                # 修复后回滚（快速执行模式不需要回滚）
                if not is_quick_mode:
                    print(f"    🧹 修复后回滚配置...")
                    rollback_after_fix = self._rollback_config(self.current_executor_ip)
                    if not rollback_after_fix:
                        print(f"    ⚠️  回滚失败，但继续尝试...")

            print(f"    ❌ 已达到最大轮次 {self.max_fix_rounds}，停止修复")
            return False

        finally:
            # 3) 最终卸载（快速执行模式不卸载）
            if not is_quick_mode and self.current_executor_ip:
                print(f"\n    🧹 清理测试环境...")
                try:
                    undeploy_result = undeploy_environment(executor_ip=self.current_executor_ip)
                    if isinstance(undeploy_result, dict) and undeploy_result.get("success"):
                        print(f"    ✅ 环境清理成功")
                    else:
                        err = undeploy_result.get("error") if isinstance(undeploy_result, dict) else str(undeploy_result)
                        print(f"    ⚠️  环境清理失败: {err}")
                except Exception as e:
                    print(f"    ⚠️  清理失败: {e}")

    def _save_round_snapshots(self, script_file: str, work_dir: str, round_dir: str) -> None:
        """与原程序一致：保存脚本/Conftest快照到轮次目录"""
        try:
            script_snapshot = os.path.join(round_dir, "test_case_0.py")
            conftest_snapshot = os.path.join(round_dir, "conftest.py")

            if os.path.exists(script_file):
                shutil.copy2(script_file, script_snapshot)
                print(f"      📸 保存脚本快照: {os.path.basename(script_snapshot)}")

            conftest_path = os.path.join(work_dir, "conftest.py")
            if os.path.exists(conftest_path):
                shutil.copy2(conftest_path, conftest_snapshot)
                print(f"      📸 保存conftest快照: {os.path.basename(conftest_snapshot)}")
        except Exception as e:
            print(f"      ⚠️  保存快照失败: {e}")

    def _deploy_environment(self, topo_file: str) -> bool:
        """上传topox并部署，解析 data.data.return_info.executorip"""
        if not self.version_path:
            print(f"    ⚠️  未配置版本路径（--version-path），无法部署环境")
            return False

        if not os.path.exists(topo_file):
            print(f"    ⚠️  topox文件不存在，无法部署环境: {topo_file}")
            return False

        try:
            print(f"      📤 上传topox并部署...")
            topo_env = upload_topox_and_deploy(
                topox_file_path=topo_file,
                version_path=self.version_path,
                device_type="simware7dis",
                executor_ip=self.executor_ip  # 支持指定执行机IP
            )

            if not isinstance(topo_env, dict):
                print(f"      ❌ 部署失败：返回值类型错误 {type(topo_env)}")
                return False

            if not topo_env.get("success"):
                error_msg = topo_env.get("error", "Unknown error")
                # 如果用户指定了executor_ip但部署失败，提供更清晰的错误信息
                if self.executor_ip:
                    print(f"      ❌ 部署失败（使用指定执行机 {self.executor_ip}）: {error_msg}")
                    print(f"      💡 请检查执行机IP是否正确，以及是否有权限在该执行机上部署")
                else:
                    print(f"      ❌ 部署失败: {error_msg}")
                return False

            itc_env_config = topo_env.get("data", {})
            itc_env_config_status = itc_env_config.get("status", "")

            if itc_env_config_status == "error":
                error_msg = itc_env_config.get("message", "")
                print(f"      ❌ 环境部署错误: {error_msg}")
                return False

            itc_env_config_data = itc_env_config.get("data", {})
            if not isinstance(itc_env_config_data, dict):
                print(f"      ❌ 部署失败：data.data 不是字典类型")
                return False

            return_info = itc_env_config_data.get("return_info", {})
            if not isinstance(return_info, dict):
                print(f"      ❌ 部署失败：return_info 不是字典类型")
                return False

            # 修复：优先使用用户指定的executor_ip
            if self.executor_ip:
                # 如果用户指定了执行机IP，直接使用
                self.current_executor_ip = self.executor_ip
                print(f"      ✅ 使用用户指定的执行机IP: {self.current_executor_ip}")
                return True
            else:
                # 否则尝试从API返回的data中获取
                executor_ip = return_info.get("executorip", "")
                if not executor_ip:
                    print(f"      ❌ 部署失败：未获取到executor_ip")
                    print(f"      📋 调试信息:")
                    print(f"         itc_env_config: {itc_env_config}")
                    print(f"         itc_env_config_data: {itc_env_config_data}")
                    print(f"         return_info: {return_info}")
                    return False

                self.current_executor_ip = executor_ip
                return True

        except Exception as e:
            print(f"      ❌ 部署异常: {e}")
            import traceback
            traceback.print_exc()
            return False

    def _run_script_with_executor(
        self,
        script_file: str,
        work_dir: str,
        executor_ip: str,
        round_dir: str,
        use_proxy: bool = True  # 新增参数，默认True保持兼容
    ) -> Dict:
        """与原程序一致：上传 script/conftest/topox 并运行；保存 result.json"""
        try:
            print(f"      ▶️  运行测试脚本...")

            scripts_list = [script_file]

            conftest_path = os.path.join(work_dir, "conftest.py")
            if os.path.exists(conftest_path):
                scripts_list.append(conftest_path)

            # 查找topox文件（支持*.topox，不强制default.topox）
            topo_path = None
            for f in os.listdir(work_dir):
                if f.lower().endswith('.topox'):
                    topo_path = os.path.join(work_dir, f)
                    break
            if topo_path and os.path.exists(topo_path):
                scripts_list.append(topo_path)

            print(f"      📦 上传文件数量: {len(scripts_list)}")
            for i, f in enumerate(scripts_list, 1):
                file_size = os.path.getsize(f) if os.path.exists(f) else 0
                print(f"         {i}. {os.path.basename(f)} ({file_size} 字节)")

            run_result = upload_scripts_and_run(
                script_files=scripts_list,
                executor_ip=executor_ip,
                use_proxy=use_proxy  # 新增参数
            )

            # 与原程序一致：保存到轮次目录与工作区根目录
            round_result_file = os.path.join(round_dir, "result.json")
            with open(round_result_file, "w", encoding="utf-8") as f:
                json.dump(run_result, f, ensure_ascii=False, indent=2)
            print(f"      💾 保存运行结果: {os.path.basename(round_dir)}/result.json")

            workspace_result_file = os.path.join(work_dir, "result.json")
            with open(workspace_result_file, "w", encoding="utf-8") as f:
                json.dump(run_result, f, ensure_ascii=False, indent=2)

            return run_result

        except Exception as e:
            print(f"      ❌ 运行失败: {e}")
            import traceback
            traceback.print_exc()
            return {"success": False, "message": f"运行失败: {e}"}

    def _is_test_passed(self, run_result: Dict) -> bool:
        """与原程序一致：粗粒度判定"""
        if not isinstance(run_result, dict):
            return False
        if not run_result.get("success"):
            return False

        data = run_result.get("data", {})
        if isinstance(data, dict) and data.get("status") == "error":
            return False

        failure_keywords = ["脚本执行失败", "执行失败 (错误码:", "FAIL", "ERROR", "failed"]
        message = str(run_result.get("message", ""))
        data_str = str(data)

        for keyword in failure_keywords:
            if keyword in message or keyword in data_str:
                return False

        return True

    def _extract_error_summary(self, run_result: Dict) -> Optional[str]:
        """与原程序一致：extract_error_summary(run_result)"""
        try:
            return extract_error_summary(run_result)
        except Exception as e:
            print(f"      ⚠️  提取错误摘要失败: {e}")
            return None

    async def _call_script_fix_skill(
        self,
        script_file: str,
        error_summary: str,
        work_dir: str,
        round_dir: str
    ) -> bool:
        """
        与原程序一致：携带测试意图 + YAML + spec.md + 错误信息，调用 script-fix；
        输出日志到 work_dir/script_fix_log.json，并复制到 round_dir/stream_fix_script_response_log.json
        """
        log_file = os.path.join(work_dir, "script_fix_log.json")
        message_logger = MessageLogger(log_file)

        # 与原程序一致：提取测试意图
        print(f"      🔍 提取测试意图...")
        test_intent = extract_test_intent(work_dir)

        # 与原程序一致：读取 YAML（可选）
        yaml_content = ""
        yaml_file = os.path.join(work_dir, "test_case.yaml")
        if os.path.exists(yaml_file):
            try:
                with open(yaml_file, "r", encoding="utf-8") as f:
                    yaml_content = f.read()
                print(f"      ✅ 已读取 YAML 文件 ({len(yaml_content)} 字符)")
            except Exception as e:
                print(f"      ⚠️  读取 YAML 文件失败: {e}")

        # 与原程序一致：读取 spec.md（可选，两个候选路径）
        spec_content = ""
        spec_paths = [
            os.path.join(work_dir, "templeate", "spec.md"),
            os.path.join(work_dir, "spec.md"),
        ]
        for spec_path in spec_paths:
            if os.path.exists(spec_path):
                try:
                    with open(spec_path, "r", encoding="utf-8") as f:
                        spec_content = f.read()
                    print(f"      ✅ 已读取 spec.md ({len(spec_content)} 字符)")
                    break
                except Exception as e:
                    print(f"      ⚠️  读取 spec.md 失败: {e}")

        # 与原程序一致的 prompt 结构与约束
        prompt = f"""调用 skill: script-fix

## 📋 测试意图（最高优先级）
{format_test_intent_for_prompt(test_intent)}

## 📄 YAML 内容
{yaml_content[:1000] if yaml_content else "未提供"}

## 📋 测试规范 (spec.md)
{spec_content[:500] if spec_content else "未提供"}

## ❌ 错误信息
{error_summary}

## 🎯 修复要求
1. **首先理解测试意图**：根据上述测试目的和场景理解要验证什么
2. **不要盲目修改**：如果设备输出与预期不符，先确认是配置问题还是预期问题
3. **修复语法错误**：检查 Python 语法、导入语句、变量命名
4. **修复命令行错误**：使用 match_command.py 查找正确命令
5. **修复 CheckCommand 错误**：分析实际设备输出，修正 expect 参数

直接修改脚本文件，不要创建新文件。
"""

        options = ClaudeAgentOptions(
            cwd=work_dir,
            model="glm-5",
            setting_sources=["user"],
            permission_mode="bypassPermissions",
        )

        print(f"      📤 调用 script-fix skill...")

        try:
            async for message in query(prompt=prompt, options=options):
                message_logger.append_message(message)

                # 与原程序一致：尽量少量打印关键内容
                if hasattr(message, "content"):
                    for block in message.content:
                        if hasattr(block, "text"):
                            text = block.text
                            if "修复" in text or "✅" in text or "❌" in text:
                                print(f"      {text[:100]}")
                elif hasattr(message, "subtype"):
                    if message.subtype == "success":
                        print(f"      ✅ Script-fix skill执行成功")

            # 与原程序一致：复制修复日志到轮次目录
            if os.path.exists(log_file):
                round_log_path = os.path.join(round_dir, "stream_fix_script_response_log.json")
                shutil.copy2(log_file, round_log_path)
                print(f"      💾 保存修复日志: {os.path.basename(round_dir)}/stream_fix_script_response_log.json")

            return True

        except Exception as e:
            print(f"      ❌ Script-fix skill执行失败: {e}")
            import traceback
            traceback.print_exc()
            return False

    def _quick_run(
        self,
        script_file: str,
        work_dir: str,
        round_dir: str,
        use_proxy: bool = True  # 新增参数，默认True保持兼容
    ) -> Dict:
        """
        快速执行模式：使用TBDx文件直接运行脚本
        """
        try:
            print(f"      ⚡ 快速执行：使用TBDx文件直接运行...")

            # 准备脚本列表
            scripts_list = [script_file]

            # 添加conftest（如果存在）
            conftest_path = os.path.join(work_dir, "conftest.py")
            if os.path.exists(conftest_path):
                scripts_list.append(conftest_path)

            # 查找topox文件（可能需要）
            topox_path = None
            # 查找任意topox文件
            for f in os.listdir(work_dir):
                if f.lower().endswith('.topox'):
                    topox_path = os.path.join(work_dir, f)
                    print(f"      ✅ 找到topox文件: {f}")
                    break

            print(f"      📦 上传文件数量: {len(scripts_list)} + ({os.path.basename(topox_path) if topox_path else '无topox'})")
            for i, f in enumerate(scripts_list, 1):
                file_size = os.path.getsize(f) if os.path.exists(f) else 0
                print(f"         {i}. {os.path.basename(f)} ({file_size} 字节)")
            if topox_path:
                file_size = os.path.getsize(topox_path) if os.path.exists(topox_path) else 0
                print(f"         +. {os.path.basename(topox_path)} ({file_size} 字节)")

            # 调用快速执行接口
            run_result = quick_run_scripts(
                executor_ip=self.current_executor_ip,
                tbdx_file_path=self.tbdx_file,
                script_files=scripts_list,
                topox_file_path=topox_path,  # 新增：传递topox文件
                use_proxy=use_proxy  # 新增参数
            )

            # 与原程序一致：保存到轮次目录与工作区根目录
            round_result_file = os.path.join(round_dir, "result.json")
            with open(round_result_file, "w", encoding="utf-8") as f:
                json.dump(run_result, f, ensure_ascii=False, indent=2)
            print(f"      💾 保存运行结果: {os.path.basename(round_dir)}/result.json")

            workspace_result_file = os.path.join(work_dir, "result.json")
            with open(workspace_result_file, "w", encoding="utf-8") as f:
                json.dump(run_result, f, ensure_ascii=False, indent=2)

            return run_result

        except Exception as e:
            print(f"      ❌ 快速执行失败: {e}")
            import traceback
            traceback.print_exc()
            return {"success": False, "message": f"快速执行失败: {e}"}

    def _rollback_config(self, executor_ip: str) -> bool:
        """与原程序一致：POST /aigc/restoreconfiguration，json={"executorip": ip}"""
        try:
            print(f"      🔄 回滚配置到初始状态 (executor_ip: {executor_ip})...")

            from filter_run_result import AIGCClient
            import requests

            client = AIGCClient()
            url = f"{client.base_url}/aigc/restoreconfiguration"
            data = {"executorip": f"{executor_ip}"}

            response = requests.post(
                url,
                json=data,
                proxies={"http": None, "https": None},
                timeout=60
            )

            if response.status_code == 200:
                result = response.json()
                return_code = result.get("return_code", "")
                return_info = result.get("return_info", "")

                if return_code == "200":
                    print(f"      ✅ 配置回滚成功")
                    return True
                else:
                    print(f"      ⚠️  配置回滚失败: {return_info}")
                    return False
            else:
                print(f"      ⚠️  配置回滚失败: HTTP {response.status_code}")
                return False

        except Exception as e:
            print(f"      ⚠️  回滚异常: {e}")
            import traceback
            traceback.print_exc()
            return False


def guess_script_file(work_dir: str) -> str:
    """脚本名稳定 test_*.py：与原流水线生成脚本时的查找逻辑保持一致"""
    cands = sorted(glob.glob(os.path.join(work_dir, "test_*.py")))
    if not cands:
        raise FileNotFoundError(f"未找到脚本 test_*.py in {work_dir}")
    return cands[0]


# =============================================================================
# 新增：批处理（不改原逻辑，只新增）
# =============================================================================

def find_case_dirs(root_dir: str, recursive: bool = True) -> List[str]:
    """
    找用例目录：以"包含 *.topox"为判断标准（比仅依赖 TC 前缀更稳）。
    """
    root_dir = os.path.abspath(root_dir)
    case_dirs: List[str] = []

    if recursive:
        for r, ds, fs in os.walk(root_dir):
            # 查找任意topox文件
            has_topox = any(f.lower().endswith('.topox') for f in fs)
            if has_topox:
                case_dirs.append(r)
    else:
        for name in os.listdir(root_dir):
            p = os.path.join(root_dir, name)
            if os.path.isdir(p):
                # 查找任意topox文件
                files = os.listdir(p)
                has_topox = any(f.lower().endswith('.topox') for f in files)
                if has_topox:
                    case_dirs.append(p)

    return sorted(set(case_dirs))


def pick_script_by_glob(work_dir: str, script_glob: str) -> str:
    """
    批处理中脚本选择：支持多个 pattern（逗号分隔）。
    不影响原单用例逻辑（单用例仍然默认 guess_script_file: test_*.py）。
    """
    patterns = [p.strip() for p in (script_glob or "").split(",") if p.strip()]
    if not patterns:
        patterns = ["test_*.py"]

    cands: List[str] = []
    for pat in patterns:
        cands.extend(glob.glob(os.path.join(work_dir, pat)))

    cands = sorted(set(cands))
    if not cands:
        raise FileNotFoundError(f"未找到脚本 ({script_glob}) in {work_dir}")
    return cands[0]


async def batch_run(
    root_dir: str,
    version_path: str = None,  # 改为可选参数
    max_fix_rounds: int = 10,
    recursive: bool = False,
    script_glob: str = "test_*.py,test_case_0.py",
    executor_ip: str = None,
    tbdx_file: str = None,
    use_proxy: bool = True,  # 新增参数，默认True保持兼容
) -> int:
    case_dirs = find_case_dirs(root_dir, recursive=recursive)
    if not case_dirs:
        print(f"❌ 未在 {root_dir} 下找到包含 *.topox 的用例目录")
        return 2

    print(f"✅ 共发现 {len(case_dirs)} 个用例目录（包含 *.topox）")
    failed: List[Tuple[str, str]] = []

    for i, work_dir in enumerate(case_dirs, 1):
        print(f"\n{'='*80}")
        print(f"[{i}/{len(case_dirs)}] ▶️ 批处理用例目录: {work_dir}")
        print(f"{'='*80}")

        # 查找第一个topox文件
        topo_file = None
        for f in os.listdir(work_dir):
            if f.lower().endswith('.topox'):
                topo_file = os.path.join(work_dir, f)
                break

        # 检查是否找到topox文件
        if not topo_file:
            print(f"⚠️  跳过目录（未找到topox文件）: {work_dir}")
            failed.append((work_dir, f"未找到topox文件"))
            continue

        try:
            script_file = pick_script_by_glob(work_dir, script_glob=script_glob)

            # 关键点：每个用例创建一个新的 runner（不改类内部状态逻辑）
            runner = RunFixOnlyProcessor(
                version_path=version_path,
                max_fix_rounds=max_fix_rounds,
                executor_ip=executor_ip,
                tbdx_file=tbdx_file,
                use_proxy=use_proxy  # 新增参数
            )

            ok = await runner.run_and_fix_until_pass(
                script_file=script_file,
                work_dir=work_dir,
                topo_file=topo_file
            )
            if not ok:
                failed.append((work_dir, f"测试未通过: {os.path.basename(script_file)}"))

        except Exception as e:
            # 不让单个用例终止整个批处理
            failed.append((work_dir, f"error: {e}"))

    print("\n" + "=" * 80)
    print("批处理完成")
    print(f"总计: {len(case_dirs)}，成功: {len(case_dirs) - len(failed)}，失败: {len(failed)}")
    if failed:
        print("失败列表：")
        for wd, reason in failed:
            print(f" - {wd}  ({reason})")
    print("=" * 80)

    return 0 if not failed else 2


def main():
    parser = argparse.ArgumentParser(description="只部署/运行/修复（复用环境）；新增 root-dir 批处理和快速执行模式")

    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument(
        "--work-dir",
        default="",
        help="单用例工作目录（包含 test_*.py、*.topox；conftest.py 可选）"
    )
    mode.add_argument(
        "--root-dir",
        default="",
        help="批处理父目录（遍历其下包含 *.topox 的用例目录）"
    )

    # 单用例参数（保持原语义）
    parser.add_argument(
        "--script",
        default="",
        help="脚本路径（默认自动在 work-dir 下查找 test_*.py）"
    )
    parser.add_argument(
        "--topo",
        default="",
        help="topox路径（默认在 work-dir 下查找第一个 *.topox 文件）"
    )

    # 快速执行模式参数（新功能）
    parser.add_argument(
        "--executor-ip",
        help="执行机IP地址（可选，用于指定执行机或快速执行模式）"
    )
    parser.add_argument(
        "--tbdx-file",
        help="TBDX文件路径（可选，与--executor-ip一起使用时启用快速执行模式）"
    )
    parser.add_argument(
        "--use-proxy",
        dest="use_proxy",
        action="store_true",
        default=True,
        help="是否通过代理执行脚本（默认True，使用--no-use-proxy禁用代理）"
    )
    parser.add_argument(
        "--no-use-proxy",
        dest="use_proxy",
        action="store_false",
        help="禁用代理，直接调用执行机（与指定executor_ip配合使用）"
    )

    # 批处理参数（新增，不影响单用例默认行为）
    parser.add_argument(
        "--recursive",
        action="store_true",
        help="批处理模式下，递归扫描 root-dir（建议开启）"
    )
    parser.add_argument(
        "--script-glob",
        default="test_*.py,test_case_0.py",
        help="批处理模式下脚本匹配 glob（逗号分隔），默认: test_*.py,test_case_0.py"
    )

    # 公共参数
    parser.add_argument(
        "--max-fix-rounds",
        type=int,
        default=10,
        help="最大修复轮次（默认 10）"
    )
    parser.add_argument(
        "--version-path",
        required=False,
        help="simware版本路径（用于部署环境，TBDX快速执行模式不需要）"
    )
    args = parser.parse_args()

    # -------------------------
    # 单用例模式：保持原逻辑不变
    # -------------------------
    if args.work_dir:
        work_dir = os.path.abspath(args.work_dir)
        if not os.path.isdir(work_dir):
            raise SystemExit(f"work-dir 不存在或不是目录: {work_dir}")

        script_file = os.path.abspath(args.script) if args.script else guess_script_file(work_dir)
        if not os.path.exists(script_file):
            raise SystemExit(f"脚本不存在: {script_file}")

        # 查找topox文件（支持*.topox，不强制default.topox）
        if args.topo:
            topo_file = os.path.abspath(args.topo)
        else:
            # 在work_dir下查找第一个topox文件
            topo_file = None
            for f in os.listdir(work_dir):
                if f.lower().endswith('.topox'):
                    topo_file = os.path.join(work_dir, f)
                    break
            if not topo_file:
                raise SystemExit(f"未找到topox文件（部署必须）: {work_dir}")

        if not os.path.exists(topo_file):
            raise SystemExit(f"topox文件不存在（部署必须）: {topo_file}")

        runner = RunFixOnlyProcessor(
            version_path=args.version_path,
            max_fix_rounds=args.max_fix_rounds,
            executor_ip=args.executor_ip,
            tbdx_file=args.tbdx_file,
            use_proxy=args.use_proxy  # 新增参数
        )

        ok = asyncio.run(runner.run_and_fix_until_pass(
            script_file=script_file,
            work_dir=work_dir,
            topo_file=topo_file
        ))

        raise SystemExit(0 if ok else 2)

    # -------------------------
    # 批处理模式：新增逻辑
    # -------------------------
    root_dir = os.path.abspath(args.root_dir)
    if not os.path.isdir(root_dir):
        raise SystemExit(f"root-dir 不存在或不是目录: {root_dir}")

    code = asyncio.run(batch_run(
        root_dir=root_dir,
        version_path=args.version_path,
        max_fix_rounds=args.max_fix_rounds,
        recursive=args.recursive,
        script_glob=args.script_glob,
        executor_ip=args.executor_ip,
        tbdx_file=args.tbdx_file,
        use_proxy=args.use_proxy  # 新增参数
    ))
    raise SystemExit(code)


if __name__ == "__main__":
    main()