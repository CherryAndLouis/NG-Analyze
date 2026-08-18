
import os
import glob
from pathlib import Path

def find_script_list(folder_path):
    """
    根据文件修改时间获取最新的.py文件
    
AI_FingerPrint_UUID: 20260317-TPYXOGA4
"""
    try:
        # 构建搜索模式
        pattern = os.path.join(folder_path, "*.py")

        # 获取所有.py文件
        py_files = glob.glob(pattern)

        # 🔥 修复：过滤掉 conftest.py，只返回测试脚本
        py_files = [f for f in py_files if not f.endswith('conftest.py')]

        if not py_files:
            print(f"在文件夹 {folder_path} 中没有找到测试脚本文件")
            return None
        
        # 根据修改时间获取最新文件
        latest_file = max(py_files, key=os.path.getmtime)
        
        # 获取文件信息
        file_stats = os.stat(latest_file)
        
        print(f"最新文件: {os.path.basename(latest_file)}")
        print(f"完整路径: {latest_file}")
        print(f"修改时间: {file_stats.st_mtime}")
        
        return latest_file
        
    except Exception as e:
        print(f"扫描文件夹时出错: {e}")
        return None



def find_testcase_list(folder_path):
    """
    根据文件修改时间获取最新的.py文件
    """
    try:
        # 构建搜索模式
        pattern = os.path.join(folder_path, "*.json")
        
        # 获取所有.py文件
        py_files = glob.glob(pattern)
        
        if not py_files:
            print(f"在文件夹 {folder_path} 中没有找到.json文件")
            return None
        
        # 根据修改时间获取最新文件
        latest_file = max(py_files, key=os.path.getmtime)
        
        # 获取文件信息
        file_stats = os.stat(latest_file)
        
        print(f"最新文件: {os.path.basename(latest_file)}")
        print(f"完整路径: {latest_file}")
        print(f"修改时间: {file_stats.st_mtime}")
        
        return latest_file
        
    except Exception as e:
        print(f"扫描文件夹时出错: {e}")
        return None