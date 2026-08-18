"""
SirchMunk知识库检索客户端
用于检索历史测试用例数据，提供给AI参考




AI_FingerPrint_UUID: 20260525-lQNCnt4z
"""
import requests
import os
from typing import Optional, Dict, List

# SirchMunk API配置
SIRCH_API_URL = "http://10.41.38.255:8584/api/v1/search"
SIRCH_DEFAULT_PATH = r"C:\Users\h25380\.sirchmunk\data"

# 可通过环境变量配置
SIRCH_API_URL = os.getenv("SIRCH_API_URL", SIRCH_API_URL)
SIRCH_DATA_PATH = os.getenv("SIRCH_DATA_PATH", SIRCH_DEFAULT_PATH)


def get_sirch_response(
    query: str,
    paths: Optional[List[str]] = None,
    max_retries: int = 3,
    timeout: int = 60
) -> Dict:
    """
    从SirchMunk知识库检索历史测试用例

    Args:
        query: 检索查询（如模块名、功能描述）
        paths: 知识库路径列表（默认使用环境变量或默认路径）
        max_retries: 最大重试次数
        timeout: 请求超时时间（秒）

    Returns:
        检索结果字典：
        {
            "success": True/False,
            "data": "检索到的历史测试用例数据",
            "error": "错误信息（如果失败）",
            "query": "检索查询"
        }
    """
    if paths is None:
        paths = [SIRCH_DATA_PATH]

    payload = {
        "query": query,
        "paths": paths,
    }

    for attempt in range(max_retries):
        try:
            response = requests.post(
                SIRCH_API_URL,
                json=payload,
                timeout=timeout
            )
            response.raise_for_status()

            result = response.json()
            if result.get("success"):
                return {
                    "success": True,
                    "data": result.get("data", ""),
                    "query": query
                }
            else:
                return {
                    "success": False,
                    "error": "检索失败：API返回success=False",
                    "query": query
                }

        except requests.exceptions.Timeout:
            print(f"⚠️  SirchMunk API超时（尝试 {attempt + 1}/{max_retries}）")
            if attempt == max_retries - 1:
                return {
                    "success": False,
                    "error": f"API超时（{timeout}秒）",
                    "query": query
                }

        except requests.exceptions.ConnectionError:
            print(f"⚠️  SirchMunk API连接失败（尝试 {attempt + 1}/{max_retries}）")
            if attempt == max_retries - 1:
                return {
                    "success": False,
                    "error": "无法连接到SirchMunk API",
                    "query": query
                }

        except Exception as e:
            return {
                "success": False,
                "error": f"检索失败：{str(e)}",
                "query": query
            }

    return {
        "success": False,
        "error": "达到最大重试次数",
        "query": query
    }


def format_historical_cases_for_prompt(
    module: str,
    funDes: str = "",
    max_cases: int = 3,
    round_dir: str = None
) -> str:
    """
    检索历史测试用例并格式化为Prompt片段

    Args:
        module: 模块名（如"配置BGP路由聚合"）
        funDes: 功能描述
        max_cases: 最大返回案例数（当前版本未使用，保留参数）
        round_dir: 轮次目录路径（用于记录日志，可选）

    Returns:
        格式化的Prompt片段（可直接插入到prompt中）
    """
    # 构建检索查询
    query = f"{module}"

    # 提取功能描述中的关键词
    if funDes:
        # 取前100个字符作为查询补充
        query += f" {funDes[:100]}"

    print(f"🔍 【SirchMunk】正在检索历史测试用例...")
    print(f"   查询: {query[:100]}...")

    # 调用检索API
    result = get_sirch_response(query)

    if not result.get("success"):
        print(f"⚠️  SirchMunk检索失败: {result.get('error')}")
        print(f"   将不使用历史测试用例参考")
        return ""

    data = result.get("data", "")
    if not data  or data == "未找到历史测试用例":
        print(f"⚠️  SirchMunk未找到相关历史测试用例")
        return ""

    # 格式化为Prompt片段
    prompt_section = f"""
===============================================================================
📚 历史测试用例参考（来自知识库）
===============================================================================

以下是从知识库中检索到的与"{module}"相关的历史测试用例，
请参考这些用例的结构、验证点和测试方法，生成新的测试用例：

{data}

===============================================================================
⚠️ 使用历史用例的建议：
===============================================================================

1. **参考结构**: 学习历史用例的test_background、steps结构
2. **参考验证点**: 学习历史用例的expected字段中的验证命令
3. **参考组网**: 学习历史用例的topology、interface_connectivity设计
4. **避免重复**: 不要直接复制历史用例，要根据当前功能描述调整
5. **保持创新**: 在参考的基础上，生成更完善的测试用例
6. **双端口流量验证**: 确保使用Port1发包+Port2收包的双端口模式

===============================================================================

"""

    print(f"✅ SirchMunk检索成功，已添加到Prompt（{len(prompt_section)}字符）")

    # 记录日志到轮次目录（如果提供了round_dir参数）
    if round_dir:
        try:
            from utils.sirchmunk_logger import log_sirchmunk_retrieval
            log_sirchmunk_retrieval(round_dir, query, prompt_section)
        except Exception as e:
            print(f"⚠️  日志记录失败（不影响主流程）: {e}")

    return prompt_section


# 向后兼容：保留原test_sirch.py的接口
def get_sirch_response_legacy(query):
    """
    原test_sirch.py的接口（向后兼容）

    Args:
        query: 检索查询

    Returns:
        检索结果字符串（原格式）
    """
    result = get_sirch_response(query)
    if result.get("success"):
        return result.get("data", "未找到历史测试用例")
    else:
        return "未找到历史测试用例"


if __name__ == "__main__":
    # 测试代码
    print("=== SirchMunk客户端测试 ===\n")

    # 测试1：简单查询
    print("测试1: 检索'BGP路由聚合'相关历史用例")
    result = format_historical_cases_for_prompt("配置BGP路由聚合", "")
    if result:
        print(f"✅ 检索成功，结果长度: {len(result)}字符")
    else:
        print("⚠️  检索失败或未找到结果")

    print("\n" + "="*60 + "\n")

    # 测试2：使用原接口
    print("测试2: 使用原接口get_sirch_response_legacy")
    legacy_result = get_sirch_response_legacy("IS-IS路由优先级")
    print(f"结果: {legacy_result[:100]}...")
