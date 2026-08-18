#!/usr/bin/env python3
# run_and_fix_engine.py
import os
import json
import asyncio
import sys
import subprocess
import shutil
# 添加项目路径到 sys.path（用于导入本地模块）
project_path = os.path.expanduser("~/project/h16540")
if os.path.exists(project_path):
    sys.path.append(project_path)

# ⭐ v3.3修复：导入Claude Agent SDK（用于调用script_fix skill）
try:
    from claude_agent_sdk import query, ClaudeAgentOptions
    CLAUDE_AGENT_SDK_AVAILABLE = True
except ImportError:
    print("     ⚠️  Claude Agent SDK不可用，script_fix skill调用将被禁用")
    CLAUDE_AGENT_SDK_AVAILABLE = False

try:
    from example_upload_topox import upload_topox_and_deploy
    from example_upload_scripts import upload_scripts_and_run
    from example_undeploy import undeploy_environment
except ImportError:
    print("     ⚠️  无法导入上传模块，运行修复功能将被禁用")
    upload_topox_and_deploy = None
    upload_scripts_and_run = None
    undeploy_environment = None

class RunAndFixEngine:
    """运行和修复引擎

    改进点：
    1. 环境复用模式：只部署一次，所有轮次复用
    2. 修复前回滚配置：避免配置残留
    3. 统一环境释放：使用 finally 块确保释放

        
AI_FingerPrint_UUID: 20260429-Hmp5MUNB
"""

    def __init__(self, args):
        self.args = args
        self.max_rounds = args.max_fix_rounds
        self.current_executor_ip = ""  # ⭐ 新增：保存当前部署的 executor_ip

    async def run(self, work_dir, topox_file, conftest_file, demo_file):
        """运行和修复

        环境复用模式：
        - 在循环外部署一次环境
        - 所有修复轮次复用同一个环境
        - 在 finally 块中统一释放环境
        """
        if not upload_topox_and_deploy or not upload_scripts_and_run:
            print("     ⚠️  运行修复功能不可用")
            return 0

        # ⭐ 步骤1: 在循环外部署环境（只部署一次）
        print(f"\n  🚀 部署测试环境（所有修复轮次将复用此环境）...")
        executor_ip = await self._deploy_environment(topox_file)
        if not executor_ip:
            print(f"  ❌ 环境部署失败，无法继续")
            return 0

        self.current_executor_ip = executor_ip
        print(f"  ✅ 环境部署成功，executor_ip: {self.current_executor_ip}")
        print(f"  💡 后续所有修复轮次将复用此环境\n")

        try:
            # ⭐ 步骤2: 修复循环（复用环境）
            for round_num in range(self.max_rounds):
                print(f"\n  🔄 第{round_num + 1}轮运行和修复")

                # 1. 创建轮次目录
                round_dir = os.path.join(work_dir, "conftest_validate", str(round_num))
                os.makedirs(round_dir, exist_ok=True)

                # 2. 保存脚本快照
                self._save_script_snapshots(conftest_file, demo_file, round_dir)

                # 3. 运行脚本（复用 executor_ip）
                print(f"     📤 运行测试脚本...")
                run_result = await self._run_scripts(self.current_executor_ip, conftest_file, demo_file)

                # 4. 保存result.json
                result_json = os.path.join(round_dir, "result.json")
                with open(result_json, 'w', encoding='utf-8') as f:
                    json.dump(run_result, f, ensure_ascii=False, indent=2)

                # 5. 检查结果
                if self._check_test_passed(run_result):
                    print(f"     ✅ 测试通过！")
                    return round_num + 1

                # 6. ⭐ 新增：修复前回滚配置（清除上一轮的配置残留）
                print(f"     🧹 修复前回滚配置...")
                rollback_success = await self._rollback_config(self.current_executor_ip)
                if not rollback_success:
                    print(f"     ⚠️  回滚失败，但继续修复")

                # 7. 提取错误并修复
                error_summary = self._extract_error_summary(run_result)
                print(f"     📋 错误摘要: {error_summary[:200]}...")

                fixed = await self._fix_conftest(conftest_file, error_summary, work_dir, round_dir)

                if not fixed:
                    print(f"     ❌ 修复失败，停止修复")
                    break

            return self.max_rounds

        finally:
            # ⭐ 步骤3: 统一释放环境
            if self.current_executor_ip:
                print(f"\n  🧹 清理测试环境...")
                await self._cleanup_environment(self.current_executor_ip)

    def _save_script_snapshots(self, conftest_file, demo_file, round_dir):
        """保存脚本快照到轮次目录"""
        try:
            # 保存 conftest.py
            if os.path.exists(conftest_file):
                snapshot = os.path.join(round_dir, "conftest.py")
                shutil.copy2(conftest_file, snapshot)
                print(f"     📸 保存conftest快照")

            # 保存 test_demo.py
            if os.path.exists(demo_file):
                snapshot = os.path.join(round_dir, os.path.basename(demo_file))
                shutil.copy2(demo_file, snapshot)
                print(f"     📸 保存test_demo快照")
        except Exception as e:
            print(f"     ⚠️  保存快照失败: {e}")

    async def _deploy_environment(self, topox_file: str, max_retries: int = 3):
        """部署环境（带超时和重试）"""
        if not upload_topox_and_deploy:
            return None

        for attempt in range(max_retries):
            try:
                # 直接调用同步函数，不要使用 await
                result = upload_topox_and_deploy(
                    topox_file_path=topox_file,
                    version_path=self.args.version_path,
                    device_type="simware9cen",
                    api_url=self.args.api_url
                )

                # 检查返回值
                if not isinstance(result, dict):
                    print(f"     ⚠️  部署返回值格式错误: {type(result)}")
                    if attempt < max_retries - 1:
                        await asyncio.sleep(5)
                        continue
                    return None

                if not result.get("success"):
                    print(f"     ⚠️  部署失败: {result.get('error', '未知错误')}")
                    if attempt < max_retries - 1:
                        await asyncio.sleep(5)
                        continue
                    return None

                # 提取 executor_ip
                # result 结构：{"success": True, "data": {...完整的API响应...}}
                api_response = result.get("data", {})
                if not isinstance(api_response, dict):
                    print(f"     ⚠️  API响应格式错误: {type(api_response)}")
                    if attempt < max_retries - 1:
                        await asyncio.sleep(5)
                        continue
                    return None

                # API 响应中的 data 字段
                response_data = api_response.get("data", {})
                if not isinstance(response_data, dict):
                    print(f"     ⚠️  响应data字段格式错误: {type(response_data)}")
                    if attempt < max_retries - 1:
                        await asyncio.sleep(5)
                        continue
                    return None

                # 尝试多种可能的字段名和路径
                executor_ip = None

                # 路径1: data.data.deploy_result.executor_ip (新格式)
                if "deploy_result" in response_data:
                    deploy_result = response_data["deploy_result"]
                    if isinstance(deploy_result, dict):
                        executor_ip = deploy_result.get("executor_ip") or deploy_result.get("executorip")

                # 路径2: data.data.return_info.executorip (旧格式，兼容 main_yaml_to_script.py)
                if not executor_ip and "return_info" in response_data:
                    return_info = response_data["return_info"]
                    if isinstance(return_info, dict):
                        executor_ip = return_info.get("executorip")

                # 路径3: data.data.executorip (直接在 data 下)
                if not executor_ip:
                    executor_ip = response_data.get("executorip") or response_data.get("executor_ip")

                if executor_ip:
                    return executor_ip

                # 打印调试信息
                print(f"     ⚠️  无法从响应中提取 executor_ip")
                print(f"     📋 调试信息:")
                print(f"        API响应状态: {api_response.get('status')}")
                print(f"        API响应消息: {api_response.get('message')}")
                print(f"        response_data 键: {list(response_data.keys()) if isinstance(response_data, dict) else type(response_data)}")
                if attempt < max_retries - 1:
                    await asyncio.sleep(5)
                    continue
                return None

            except Exception as e:
                print(f"     ❌ 部署异常: {e}")
                if attempt < max_retries - 1:
                    print(f"     ⚠️  重试 {attempt + 1}/{max_retries}")
                    await asyncio.sleep(10)
                    continue
                else:
                    return None

        return None

    async def _run_scripts(self, executor_ip: str, conftest_file: str, demo_file: str):
        """运行脚本"""
        if not upload_scripts_and_run:
            return {}

        try:
            # 直接调用同步函数，不要使用 await
            result = upload_scripts_and_run(
                executor_ip=executor_ip,
                script_files=[conftest_file, demo_file]
            )
            return result
        except Exception as e:
            print(f"     ❌ 运行脚本失败: {e}")
            return {}

    async def _rollback_config(self, executor_ip: str) -> bool:
        """回滚配置

        清除设备上的配置残留，为下一轮测试做准备
        """
        if not undeploy_environment:
            print(f"     ⚠️  undeploy_environment 不可用，跳过回滚")
            return False

        try:
            # 注意：这里只清理配置，不释放环境
            # undeploy_environment 会清理配置并释放环境
            # 我们需要只清理配置，不释放环境
            # 暂时先调用 undeploy，后续可能需要添加只回滚配置的API
            print(f"     📋 回滚配置（executor_ip: {executor_ip}）...")
            result = undeploy_environment(executor_ip=executor_ip)

            if result.get("success"):
                print(f"     ✅ 配置回滚成功")
                return True
            else:
                print(f"     ⚠️  配置回滚失败: {result.get('error', '未知错误')}")
                return False

        except Exception as e:
            print(f"     ❌ 配置回滚异常: {e}")
            return False

    async def _cleanup_environment(self, executor_ip: str):
        """清理环境

        释放执行机资源
        """
        if not undeploy_environment:
            print(f"     ⚠️  undeploy_environment 不可用，跳过清理")
            return

        try:
            print(f"     📋 清理环境（executor_ip: {executor_ip}）...")
            result = undeploy_environment(executor_ip=executor_ip)

            if result.get("success"):
                print(f"     ✅ 环境清理成功")
            else:
                print(f"     ⚠️  环境清理失败: {result.get('error', '未知错误')}")

            # 清空 executor_ip
            self.current_executor_ip = ""

        except Exception as e:
            print(f"     ❌ 环境清理异常: {e}")
            self.current_executor_ip = ""

    async def _fix_conftest(self, conftest_file: str, error_summary: str,
                          work_dir: str, round_dir: str) -> bool:
        """使用script_fix skill修复conftest"""

        # 方式1: 使用脚本调用
        return await self._fix_with_script(work_dir, error_summary, conftest_file, round_dir)

    async def _fix_with_script(self, work_dir: str, error_summary: str,
                              conftest_file: str, round_dir: str) -> bool:
        """使用Claude Agent SDK调用script_fix skill修复脚本

        v3.3修复：
        - 使用Claude Agent SDK的query()函数
        - 不检查main.py文件
        - 通过prompt传递修复任务

        Args:
            work_dir: 工作目录
            error_summary: 错误摘要
            conftest_file: conftest.py文件路径
            round_dir: 轮次目录

        Returns:
            是否修复成功
        """
        # ⭐ v3.3：检查Claude Agent SDK是否可用
        if not CLAUDE_AGENT_SDK_AVAILABLE:
            print(f"     ⚠️  Claude Agent SDK不可用，跳过修复")
            return False

        # ⭐ 构建prompt
        # 限制error_summary长度，避免超过API限制
        error_summary_limited = error_summary[:2000] if error_summary else "未知错误"

        prompt = f"""调用 skill: script-fix

## 🎯 修复目标
修复conftest.py文件中的错误，确保测试脚本能够正常运行。

## ❌ 错误信息
{error_summary_limited}

## 📋 文件信息
- 文件路径: {conftest_file}
- 工作目录: {work_dir}

## ⚠️ 修复要求
1. 直接修改conftest.py文件，不要创建新文件
2. 保持pytest fixture格式（@fixture装饰器，yield语句）
3. 不要修改测试背景的逻辑
4. 确保所有CheckCommand的参数正确

请开始修复。
"""

        # ⭐ 配置Claude Agent选项
        options = ClaudeAgentOptions(
            cwd=round_dir,  # ⭐ 使用round_dir作为工作目录
            model="anthropic/glm-5",
            setting_sources=["user"],
            permission_mode="bypassPermissions",
        )

        print(f"     📤 调用 script-fix skill...")

        try:
            # ⭐ 使用query函数调用skill
            success = False
            async for message in query(prompt=prompt, options=options):
                # 打印关键信息
                if hasattr(message, 'content'):
                    for block in message.content:
                        if hasattr(block, 'text'):
                            text = block.text
                            # 打印包含关键信息的文本
                            if "修复" in text or "✅" in text or "❌" in text or "完成" in text:
                                print(f"     {text[:100]}")
                elif hasattr(message, 'subtype'):
                    if message.subtype == "success":
                        print(f"     ✅ Script-fix skill执行成功")
                        success = True

            # ⭐ 修复后复制文件到轮次目录
            if success:
                round_conftest = os.path.join(round_dir, "conftest.py")
                if os.path.exists(conftest_file):
                    shutil.copy2(conftest_file, round_conftest)
                    print(f"     💾 已保存修复后的conftest.py到轮次目录")

                print(f"     ✅ 脚本修复完成")
                return True
            else:
                print(f"     ❌ 脚本修复失败")
                return False

        except Exception as e:
            print(f"     ❌ 调用script_fix skill异常: {e}")
            import traceback
            traceback.print_exc()
            return False

    def _check_test_passed(self, run_result: dict) -> bool:
        """检查测试是否通过

        检查顺序（与main_yaml_to_script.py保持一致）：
        1. 检查HTTP请求是否成功
        2. 检查API响应的status字段
        3. 检查test_failed标记
        4. 检查return_info.Result字段

        修复版本：v3.1
        修复问题：脚本执行失败（status=error）被误判为测试通过
        """
        # 1. HTTP请求失败
        if not run_result.get('success', False):
            return False

        # 2. 检查test_failed标记
        if run_result.get('test_failed', False):
            return False

        # 3. ⭐ 关键修复：检查data.status字段
        data = run_result.get('data', {})
        if isinstance(data, dict):
            # 如果status明确为"error"，判定为失败
            if data.get('status') == 'error':
                return False

            # 4. ⭐ 进一步检查return_info.Result（测试实际结果）
            inner_data = data.get('data', {})
            return_info_str = inner_data.get('return_info', '')
            if return_info_str and isinstance(return_info_str, str):
                try:
                    return_info = json.loads(return_info_str)
                    result = return_info.get('Result', '')

                    # 只检查顶层结果，避免匹配到重试历史中的 FAIL
                    if result == 'FAIL':
                        return False
                    elif result == 'PASS':
                        return True
                    else:
                        # Result 字段不存在或为空，保守判定为失败
                        return False
                except (json.JSONDecodeError, TypeError):
                    # 解析失败，保守判定为失败
                    pass

        # 默认保守判定：只有明确为PASS才算通过
        return False

    def _extract_error_summary(self, run_result: dict) -> str:
        """提取错误摘要"""
        errors = run_result.get('errors', [])
        if not errors:
            # 如果没有 errors 字段，尝试其他可能的字段
            if 'error' in run_result:
                return str(run_result['error'])
            if 'message' in run_result:
                return str(run_result['message'])
            return "未知错误"

        summary = []
        for error in errors[:5]:  # 限制前5个错误
            summary.append(str(error))

        return "\n".join(summary)
