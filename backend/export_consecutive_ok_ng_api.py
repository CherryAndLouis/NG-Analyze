"""
连续OK后NG分析导出脚本
通过调用API接口导出连续N次OK后最近一次NG的脚本分析报告

使用方法:
    python export_consecutive_ok_ng_api.py [--version V9] [--output ./output.xlsx] [--host http://127.0.0.1:5000]

参数说明:
    --version: 版本号，默认V9
    --output: 输出文件路径，默认 ./连续OK后NG分析_{version}_{date}.xlsx
    --host: 服务地址，默认 http://127.0.0.1:5000
"""
# -*- coding: utf-8 -*-
import argparse
import requests
from datetime import date
import os
import sys
import os
import json
import datetime
from datetime import timezone, timedelta
from collections import defaultdict
from ftplib import FTP
import requests
import yaml
from openpyxl import Workbook, load_workbook
import win32com.client as win32
from ftplib import FTP, error_perm
import os
from collections import defaultdict
from openpyxl import Workbook
from pygerrit2 import GerritRestAPI, HTTPBasicAuth

# ========= FTP 配置 =========
FTP_HOST = "10.141.228.14"
FTP_PORT = 21                       # 默认 21，如果你们不是 21，请改
FTP_USER = "ftp-comware1"          # 向运维确认
FTP_PASS = "QRfAjn"      # 向运维确认
FTP_TARGET_DIR = "/data-in/l18630"  # 对应 ftp://10.141.228.14/data-in/l18630/
# ============================
def export_consecutive_ok_ng(version='V9', host='http://127.0.0.1:5000', output=None):
    """
    通过API接口导出连续OK后NG分析报告
    
    Args:
        version: 版本号
        host: 服务地址
        output: 输出文件路径
    
    Returns:
        保存的文件路径
    """
    # 构建API URL
    api_url = f"{host}/api/task-management/export/consecutive-ok-ng"
    
    # 构建请求参数
    params = {'version': version}
    
    print(f"正在请求: {api_url}")
    print(f"参数: version={version}")
    
    try:
        # 发送请求
        response = requests.get(api_url, params=params, timeout=300)
        
        if response.status_code == 200:
            # 确定输出文件名
            if not output:
                output = f'OK_NG_{version}_{date.today().strftime("%Y%m%d")}.xlsx'
            
            # 确保输出目录存在
            output_dir = os.path.dirname(output)
            if output_dir and not os.path.exists(output_dir):
                os.makedirs(output_dir)
            
            # 保存文件
            with open(output, 'wb') as f:
                f.write(response.content)
            
            print(f"导出成功! 文件保存至: {output}")
            print(f"文件大小: {len(response.content)} bytes")
            return output
        else:
            print(f"导出失败! HTTP状态码: {response.status_code}")
            print(f"错误信息: {response.text}")
            return None
            
    except requests.exceptions.Timeout:
        print("请求超时! 请检查服务是否正常运行或增加超时时间")
        return None
    except requests.exceptions.ConnectionError:
        print(f"连接失败! 请检查服务地址 {host} 是否正确")
        return None
    except Exception as e:
        print(f"导出失败: {e}")
        return None

def upload_to_ftp(local_path, remote_dir):
    """
    把本地文件上传到 FTP 指定目录。
    local_path: 本地文件完整路径
    remote_dir: FTP 目录（如 /data-in/l18630 或 data-in/l18630）
    """
    if not os.path.exists(local_path):
        print(f"FTP 上传失败，本地文件不存在: {local_path}")
        return

    filename = os.path.basename(local_path)

    ftp = FTP()
    ftp.connect(FTP_HOST, FTP_PORT, timeout=30)
    ftp.login(FTP_USER, FTP_PASS)
    print(f"已连接 FTP: {FTP_HOST}:{FTP_PORT}")
    print("登录后初始目录:", ftp.pwd())

    # 统一处理 remote_dir，拆成各级目录名
    # remote_dir 可能是 "/data-in/l18630" 或 "data-in/l18630"
    parts = [p for p in remote_dir.strip("/").split("/") if p]

    # 逐级进入 / 创建目录（用相对路径）
    for p in parts:
        try:
            ftp.cwd(p)           # 尝试进入该子目录
        except error_perm:
            print(f"目录不存在，尝试创建: {p}")
            try:
                ftp.mkd(p)       # 创建当前子目录（相对路径）
                ftp.cwd(p)       # 再进入
            except error_perm as e:
                print(f"创建/进入目录 {p} 失败: {e}")
                ftp.quit()
                return

    print("切换后的目录:", ftp.pwd())

    # 上传文件
    with open(local_path, "rb") as f:
        ftp.storbinary("STOR " + filename, f)

    print(f"FTP 上传完成: {local_path} -> {ftp.pwd()}/{filename}")
    ftp.quit()

def main():
    parser = argparse.ArgumentParser(description='导出连续OK后NG分析报告')
    parser.add_argument('--version', default='V9', help='版本号，默认V9')
    parser.add_argument('--output', default=None, help='输出文件路径')
    parser.add_argument('--host', default='http://10.41.38.9:5000', help='服务地址')
    
    args = parser.parse_args()
    
    result = export_consecutive_ok_ng(
        version=args.version,
        host=args.host,
        output=args.output
    )
    
    if result:
        upload_to_ftp(result, FTP_TARGET_DIR)
        sys.exit(0)
    else:
        sys.exit(1)


if __name__ == '__main__':
    main()