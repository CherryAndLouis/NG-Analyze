#!/usr/bin/env python3
"""
示例：快速执行脚本（复用已部署环境）

使用方式：
    python example_quick_run.py

或指定参数：
    python example_quick_run.py --executor-ip 10.141.187.13 --tbdx-file test.tbdx --scripts test.py




AI_FingerPrint_UUID: 20260413-V7B5nGxR
"""

import argparse
import sys
from pathlib import Path

try:
    import requests
except ImportError:
    print("错误: 需要安装 requests 库")
    print("请运行: pip install requests")
    sys.exit(1)


# API 配置
API_BASE_URL = "http://10.144.41.149:5032"
API_ENDPOINT = f"{API_BASE_URL}/api/v1/quick-run"


def quick_run_scripts(
    executor_ip: str,
    tbdx_file_path: str,
    script_files: list,
    topox_file_path: str = None,
    conftest_file_path: str = None,
    api_url: str = API_BASE_URL,
    use_proxy: bool = True  # 新增参数，默认True保持兼容
) -> dict:
    """
    快速执行脚本（复用已部署环境）

    Args:
        executor_ip: 执行机IP地址（必填）
        tbdx_file_path: TBDX文件路径（必填）
        script_files: 脚本文件路径列表（至少一个）
        topox_file_path: Topox文件路径（可选）
        conftest_file_path: Conftest文件路径（可选）
        api_url: API 服务器地址
        use_proxy: 是否通过代理执行（默认True）

    Returns:
        dict: API 响应结果
    """
    # 验证执行机IP
    if not executor_ip:
        return {
            "success": False,
            "error": "必须提供执行机IP地址"
        }

    # 验证TBDX文件
    tbdx_path = Path(tbdx_file_path)
    if not tbdx_path.exists():
        return {
            "success": False,
            "error": f"TBDX文件不存在: {tbdx_file_path}"
        }

    # 验证TBDX文件扩展名
    if not tbdx_path.suffix.lower() == ".tbdx":
        return {
            "success": False,
            "error": f"只支持 .tbdx 文件，当前文件: {tbdx_path.suffix}"
        }

    # 验证脚本文件
    valid_files = []
    for file_path in script_files:
        path = Path(file_path)
        if not path.exists():
            print(f"警告: 脚本文件不存在，跳过: {file_path}")
            continue
        valid_files.append(path)

    if not valid_files:
        return {
            "success": False,
            "error": "没有有效的脚本文件"
        }

    # 准备请求数据
    url = f"{api_url}/api/v1/quick-run"

    # 准备文件列表
    files = []

    # 添加TBDX文件（必填）
    files.append((
        "tbdx_file",
        (
            tbdx_path.name,
            open(tbdx_path, "rb"),
            "application/octet-stream"
        )
    ))

    # 添加Topox文件（可选）
    if topox_file_path:
        topox_path = Path(topox_file_path)
        if topox_path.exists():
            files.append((
                "topox_file",
                (
                    topox_path.name,
                    open(topox_path, "rb"),
                    "application/octet-stream"
                )
            ))

    # 添加Conftest文件（可选）
    if conftest_file_path:
        conftest_path = Path(conftest_file_path)
        if conftest_path.exists():
            files.append((
                "conftest_file",
                (
                    conftest_path.name,
                    open(conftest_path, "rb"),
                    "application/octet-stream"
                )
            ))

    # 添加脚本文件（至少一个）
    for script_path in valid_files:
        files.append((
            "script_files",
            (
                script_path.name,
                open(script_path, "rb"),
                "application/octet-stream"
            )
        ))

    data = {
        "executor_ip": executor_ip
    }

    # 根据use_proxy配置代理
    proxies = None if use_proxy else {"http": None, "https": None}

    try:
        print(f"\n{'='*60}")
        print(f"快速执行脚本（复用已部署环境）")
        print(f"{'='*60}")
        print(f"API 地址: {url}")
        print(f"执行机IP: {executor_ip}")
        print(f"执行模式: {'通过代理' if use_proxy else '直接执行'}")
        print(f"TBDX 文件: {tbdx_file_path}")
        if topox_file_path:
            print(f"Topox 文件: {topox_file_path}")
        if conftest_file_path:
            print(f"Conftest 文件: {conftest_file_path}")
        print(f"脚本文件数量: {len(valid_files)}")
        print(f"脚本文件列表:")
        for i, script_path in enumerate(valid_files, 1):
            print(f"  {i}. {script_path.name} ({script_path.stat().st_size} 字节)")
        print(f"{'='*60}\n")

        # 发送请求
        response = requests.post(url, files=files, data=data, proxies=proxies, timeout=1800)

        # 关闭所有文件
        for item in files:
            item[1][1].close()

        # 解析响应
        result = response.json()

        if response.status_code == 200:
            print("✅ 快速执行成功！")
            print(f"\n响应信息:")
            print(f"  状态: {result.get('status')}")
            print(f"  消息: {result.get('message')}")

            if result.get("data"):
                data = result["data"]
                print(f"\n执行结果:")

                if "temp_dir_name" in data:
                    print(f"  临时目录名: {data['temp_dir_name']}")
                if "temp_dir_path" in data:
                    print(f"  临时目录路径: {data['temp_dir_path']}")
                if "temp_dir_unc" in data:
                    print(f"  临时目录 UNC: {data['temp_dir_unc']}")

                if "saved_files" in data:
                    print(f"  已保存文件:")
                    for saved_file in data["saved_files"]:
                        print(f"    - {saved_file['filename']}")

                if "run_result" in data:
                    print(f"  运行结果: {data['run_result']}")

                if "return_code" in data:
                    print(f"  返回代码: {data['return_code']}")

            return {
                "success": True,
                "data": result
            }
        else:
            print(f"❌ 快速执行失败！HTTP {response.status_code}")
            print(f"\n错误信息:")
            print(f"  状态: {result.get('status')}")
            print(f"  消息: {result.get('message')}")
            if result.get("data"):
                print(f"  详细信息: {result['data']}")

            return {
                "success": False,
                "error": result.get("message", "未知错误"),
                "data": result
            }

    except requests.exceptions.Timeout:
        return {
            "success": False,
            "error": "请求超时（脚本执行可能需要较长时间）"
        }
    except requests.exceptions.ConnectionError:
        return {
            "success": False,
            "error": f"无法连接到 API 服务器: {api_url}"
        }
    except Exception as e:
        return {
            "success": False,
            "error": f"请求异常: {str(e)}"
        }


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description="快速执行脚本（复用已部署环境）",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 基本用法（执行单个脚本）
  python example_quick_run.py --executor-ip 10.141.187.13 --tbdx-file test.tbdx --scripts test.py

  # 执行多个脚本
  python example_quick_run.py --executor-ip 10.141.187.13 --tbdx-file test.tbdx --scripts test1.py test2.py

  # 包含Topox文件
  python example_quick_run.py --executor-ip 10.141.187.13 --tbdx-file test.tbdx --topox-file test.topox --scripts test.py

  # 包含Conftest文件
  python example_quick_run.py --executor-ip 10.141.187.13 --tbdx-file test.tbdx --conftest-file conftest.py --scripts test.py

  # 使用通配符（bash）
  python example_quick_run.py --executor-ip 10.141.187.13 --tbdx-file test.tbdx --scripts *.py

  # 指定 API 服务器
  python example_quick_run.py --executor-ip 10.141.187.13 --tbdx-file test.tbdx --scripts test.py --api-url http://10.111.8.68:3001
        """
    )

    parser.add_argument(
        "--executor-ip",
        required=True,
        help="执行机IP地址（必填）"
    )
    parser.add_argument(
        "--tbdx-file",
        required=True,
        help="TBDX文件路径（必填，用于指定使用哪个已部署的环境）"
    )
    parser.add_argument(
        "--scripts",
        nargs="+",
        required=True,
        help="脚本文件路径（至少一个，支持多个）"
    )
    parser.add_argument(
        "--topox-file",
        help="Topox文件路径（可选）"
    )
    parser.add_argument(
        "--conftest-file",
        help="Conftest文件路径（可选）"
    )
    parser.add_argument(
        "--api-url",
        default=API_BASE_URL,
        help=f"API 服务器地址（默认: {API_BASE_URL}）"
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

    args = parser.parse_args()

    # 调用执行函数
    result = quick_run_scripts(
        executor_ip=args.executor_ip,
        tbdx_file_path=args.tbdx_file,
        script_files=args.scripts,
        topox_file_path=args.topox_file,
        conftest_file_path=args.conftest_file,
        api_url=args.api_url,
        use_proxy=args.use_proxy  # 新增参数
    )

    # 根据结果设置退出码
    if result.get("success"):
        sys.exit(0)
    else:
        print(f"\n错误: {result.get('error')}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
