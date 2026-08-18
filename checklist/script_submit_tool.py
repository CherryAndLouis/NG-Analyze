#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
脚本提交工具 - 用于将AI生成的测试脚本提交到Gerrit评审

功能：
1. 读取Excel文件中的测试用例信息
2. 修改脚本中的case_no和author
3. 重命名脚本和拓扑文件
4. 移动文件到Gerrit仓库路径
5. 提交Gerrit评审

使用方法：
python script_submit_tool.py
"""

import os
import sys
import re
import shutil
import subprocess
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import pandas as pd
from pathlib import Path


class ScriptSubmitTool:
    def __init__(self, root):
        self.root = root
        self.root.title("脚本提交工具 - Gerrit评审提交")
        self.root.geometry("700x500")
        self.root.resizable(True, True)
        
        self.setup_ui()
        
    def setup_ui(self):
        """设置UI界面"""
        # 主框架
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 输入框区域
        input_frame = ttk.LabelFrame(main_frame, text="配置", padding="10")
        input_frame.pack(fill=tk.X, pady=5)
        
        # Gerrit本地归档路径
        ttk.Label(input_frame, text="Gerrit本地归档路径:").grid(row=0, column=0, sticky=tk.W, pady=5)
        self.gerrit_path_entry = ttk.Entry(input_frame, width=60)
        self.gerrit_path_entry.grid(row=0, column=1, sticky=tk.EW, pady=5)
        ttk.Button(input_frame, text="选择", command=self.select_gerrit_path).grid(row=0, column=2, padx=5)
        
        # AI生成脚本路径
        ttk.Label(input_frame, text="AI生成脚本路径:").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.ai_script_path_entry = ttk.Entry(input_frame, width=60)
        self.ai_script_path_entry.grid(row=1, column=1, sticky=tk.EW, pady=5)
        ttk.Button(input_frame, text="选择", command=self.select_ai_script_path).grid(row=1, column=2, padx=5)
        
        # 作者名
        ttk.Label(input_frame, text="作者名:").grid(row=2, column=0, sticky=tk.W, pady=5)
        self.author_entry = ttk.Entry(input_frame, width=60)
        self.author_entry.grid(row=2, column=1, sticky=tk.EW, pady=5)
        
        # 模块名和编号（合并输入）
        ttk.Label(input_frame, text="模块信息:").grid(row=3, column=0, sticky=tk.W, pady=5)
        self.module_info_entry = ttk.Entry(input_frame, width=60)
        self.module_info_entry.grid(row=3, column=1, sticky=tk.EW, pady=5)
        ttk.Label(input_frame, text="格式：40.03.01.01_ARP").grid(row=3, column=2, sticky=tk.W, padx=5)
        
        # Gerrit评审信息
        ttk.Label(input_frame, text="Gerrit评审主题:").grid(row=4, column=0, sticky=tk.W, pady=5)
        self.review_subject_entry = ttk.Entry(input_frame, width=60)
        self.review_subject_entry.insert(0, "提交AI生成测试脚本")
        self.review_subject_entry.grid(row=4, column=1, sticky=tk.EW, pady=5)
        
        input_frame.columnconfigure(1, weight=1)
        
        # 操作按钮区域 - 放在进度显示区域之前
        button_frame = ttk.Frame(main_frame, padding="10")
        button_frame.pack(fill=tk.X, pady=5)
        
        ttk.Button(button_frame, text="执行提交", command=self.execute_submit).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="预览信息", command=self.preview_info).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="清空日志", command=self.clear_log).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="退出", command=self.root.quit).pack(side=tk.RIGHT, padx=5)
        
        # 进度显示区域
        progress_frame = ttk.LabelFrame(main_frame, text="执行进度", padding="10")
        progress_frame.pack(fill=tk.BOTH, expand=True, pady=5)
        
        # 进度条
        self.progress_bar = ttk.Progressbar(progress_frame, mode='determinate', length=100)
        self.progress_bar.pack(fill=tk.X, pady=5)
        
        # 进度文本
        self.progress_text = tk.Text(progress_frame, height=10, wrap=tk.WORD)
        self.progress_text.pack(fill=tk.BOTH, expand=True)
        
        # 滚动条
        scrollbar = ttk.Scrollbar(progress_frame, orient=tk.VERTICAL, command=self.progress_text.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.progress_text.configure(yscrollcommand=scrollbar.set)
        
        
    def select_gerrit_path(self):
        """选择Gerrit本地归档路径"""
        path = filedialog.askdirectory(title="选择Gerrit本地归档路径")
        if path:
            self.gerrit_path_entry.delete(0, tk.END)
            self.gerrit_path_entry.insert(0, path)
            
    def select_ai_script_path(self):
        """选择AI生成脚本路径"""
        path = filedialog.askdirectory(title="选择AI生成脚本路径")
        if path:
            self.ai_script_path_entry.delete(0, tk.END)
            self.ai_script_path_entry.insert(0, path)
            
    def log(self, message):
        """添加日志信息"""
        self.progress_text.insert(tk.END, message + "\n")
        self.progress_text.see(tk.END)
        self.root.update()
        
    def clear_log(self):
        """清空日志"""
        self.progress_text.delete(1.0, tk.END)
        self.progress_bar['value'] = 0
        
    def parse_module_info(self, module_info_str):
        """解析用户输入的模块信息字符串
        
        输入格式：40.03.01.01_ARP
        输出：{'module_name': 'ARP', 'module_number': '40_03_01_1'}
        
        转换规则：40.03.01.01 -> 40_03_01_1（去掉前导零，用下划线分隔）
        """
        module_info_str = module_info_str.strip()
        
        # 匹配格式：xxx.xxx.xxx.xxx_模块名 或 xxx_x_x_x_x_模块名
        match = re.match(r'^(\d+)\.?(\d+)\.?(\d+)\.?(\d+)[_-](.+)$', module_info_str)
        if match:
            num1 = match.group(1)
            num2 = match.group(2)
            num3 = match.group(3)
            num4 = match.group(4).lstrip('0') or '0'  # 去掉前导零
            module_name = match.group(5).strip()
            module_number = f"{num1}_{num2}_{num3}_{num4}"
            return {'module_name': module_name, 'module_number': module_number}
        
        # 尝试其他格式：模块名_x_x_x_x
        match2 = re.match(r'^([A-Za-z]+)[_-](\d+)_(\d+)_(\d+)_(\d+)$', module_info_str)
        if match2:
            module_name = match2.group(1)
            module_number = f"{match2.group(2)}_{match2.group(3)}_{match2.group(4)}_{match2.group(5)}"
            return {'module_name': module_name, 'module_number': module_number}
        
        raise ValueError(f"无法解析模块信息: {module_info_str}\n请使用格式：40.03.01.01_ARP")
        
    def get_module_info(self, gerrit_path):
        """从Gerrit路径获取模块名和模块编号
        
        规则：查找格式为 xxx.xxx.xxx.xxx_模块名 的文件夹
        例如：30.1.5.09_BGP
             30.1.5.09 是模块编号，BGP 是模块名
             模块编号转换：30.1.5.09 -> 30_1_5_9（去掉前导零）
        
        返回: {'module_name': 'BGP', 'module_number': '30_1_5_9'}
        """
        path_parts = Path(gerrit_path).parts
        
        # 查找格式为 xxx.xxx.xxx.xxx_模块名 的文件夹
        for part in path_parts:
            match = re.match(r'^(\d+)\.(\d+)\.(\d+)\.(\d+)_(.+)$', part)
            if match:
                num1 = match.group(1)
                num2 = match.group(2)
                num3 = match.group(3)
                num4 = match.group(4).lstrip('0') or '0'  # 去掉前导零
                module_name = match.group(5)
                module_number = f"{num1}_{num2}_{num3}_{num4}"
                return {'module_name': module_name, 'module_number': module_number}
        
        # 如果没找到上述格式，尝试查找 xxx_x_x_x_x 格式
        for part in path_parts:
            match2 = re.match(r'^([A-Za-z]+)_(\d+)_(\d+)_(\d+)_(\d+)$', part)
            if match2:
                module_name = match2.group(1)
                module_number = f"{match2.group(2)}_{match2.group(3)}_{match2.group(4)}_{match2.group(5)}"
                return {'module_name': module_name, 'module_number': module_number}
        
        # 最后取最后一个带_的文件夹名
        for part in reversed(path_parts):
            if '_' in part:
                parts = part.split('_')
                if len(parts) >= 2:
                    # 判断哪部分是模块名（字母开头）
                    for i, p in enumerate(parts):
                        if p and p[0].isalpha():
                            module_name = p
                            remaining = parts[:i] + parts[i+1:]
                            module_number = '_'.join(remaining)
                            return {'module_name': module_name, 'module_number': module_number}
        
        raise ValueError(f"无法从路径解析模块名和模块编号: {gerrit_path}")
        
    def find_excel_file(self, ai_script_path):
        """查找Excel文件"""
        excel_files = []
        for ext in ['*.xlsx', '*.xls']:
            excel_files.extend(Path(ai_script_path).glob(ext))
        if not excel_files:
            raise FileNotFoundError(f"路径中未找到Excel文件: {ai_script_path}")
        return excel_files[0]
        
    def read_excel_data(self, excel_path):
        """读取Excel数据"""
        df = pd.read_excel(excel_path)
        self.log(f"读取Excel文件: {excel_path}")
        self.log(f"列名: {list(df.columns)}")
        
        # 提取关键信息
        results = []
        for idx, row in df.iterrows():
            case_no = row.get('测试用例系统编号', '')
            case_name = row.get('测试用例名称', '')
            if not case_no:
                case_no = row.get('用例编号', '')
            if not case_name:
                case_name = row.get('用例名称', '')
            # 只要有测试用例名称就认为是有效用例
            if case_name and pd.notna(case_name) and str(case_name).strip():
                results.append({
                    'case_no': str(case_no) if pd.notna(case_no) else '',
                    'case_name': str(case_name).strip()
                })
                self.log(f"  用例: {case_name.strip()}, 系统编号: {case_no}")
                
        self.log(f"找到 {len(results)} 个测试用例")
        return results
        
    def find_script_file_by_name(self, ai_script_path, case_name):
        """根据测试用例名称在所有py脚本中查找匹配的脚本文件
        
        搜索脚本内容中的测试标题或测试用例名称来匹配
        """
        ai_path = Path(ai_script_path)
        
        # 查找所有test_开头的py脚本
        all_scripts = []
        # 根目录下的脚本
        for script in ai_path.glob("test_*.py"):
            all_scripts.append(script)
        # 子目录下的脚本
        for script in ai_path.glob("**/test_*.py"):
            all_scripts.append(script)
        
        # 在每个脚本中搜索测试用例名称
        for script_path in all_scripts:
            try:
                content = script_path.read_text(encoding='utf-8')
                # 搜索测试标题或用例名称
                if case_name in content:
                    return script_path
            except Exception:
                continue
                
        raise FileNotFoundError(f"未找到包含测试用例名称 '{case_name}' 的脚本文件")
        
    def modify_script_content(self, script_path, case_no, author):
        """修改脚本内容"""
        content = script_path.read_text(encoding='utf-8')
        
        # 修改 case_no - 使用单引号包裹的正则表达式
        pattern_case_no = r'case_no\s*=\s*[\'"]([^\'"]*)[\'"]'
        new_case_no = f"case_no = '{case_no}'"
        content = re.sub(pattern_case_no, new_case_no, content)
        
        # 修改 author
        pattern_author = r'author\s*=\s*[\'"]([^\'"]*)[\'"]'
        new_author = f"author = '{author}'"
        content = re.sub(pattern_author, new_author, content)
        
        return content
        
    def generate_new_script_name(self, module_info, case_no):
        """生成新的脚本名称
        
        格式：test_模块名_模块编号_测试用例编号_1_1_1.py
        例如：test_BGP_30_1_5_9_123_1_1_1.py
        """
        module_name = module_info['module_name']
        module_number = module_info['module_number']
        return f"test_{module_name}_{module_number}_{case_no}_1_1_1.py"
        
    def generate_topox_name(self, gerrit_path):
        """生成拓扑文件名称
        
        规则：取路径中最后一个带_的文件夹名称
        例如：BGP_4_12_0_1 -> BGP_4_12_0_1.topox
        """
        path_parts = Path(gerrit_path).parts
        
        # 取最后一个带_的文件夹名
        for part in reversed(path_parts):
            if '_' in part:
                return f"{part}.topox"
        
        raise ValueError(f"路径中未找到带_的文件夹名称: {gerrit_path}")
        
    def find_topox_file(self, ai_script_path):
        """查找拓扑文件"""
        ai_path = Path(ai_script_path)
        
        # 检查根目录下的 default.topox
        default_topox = ai_path / "default.topox"
        if default_topox.exists():
            return default_topox
            
        # 检查其他位置的 default.topox
        for topox in ai_path.glob("**/default.topox"):
            return topox
            
        # 检查其他 .topox 文件
        for topox in ai_path.glob("**/*.topox"):
            return topox
            
        raise FileNotFoundError(f"未找到拓扑文件（default.topox）")
        
    def find_pre_archiving_path(self, gerrit_path):
        """从Gerrit路径查找Pre-archiving-cmwtest文件夹"""
        path_parts = Path(gerrit_path).parts
        for i, part in enumerate(path_parts):
            if 'Pre-archiving-cmwtest' in part or 'pre-archiving-cmwtest' in part.lower():
                return Path(*path_parts[:i+1])
        return None
        
    def reset_gerrit_repo(self, repo_root_path):
        """重置Gerrit仓库 - 在仓库根目录执行清理操作"""
        self.log(f"正在重置Gerrit仓库: {repo_root_path}")
        
        # Step 1: git checkout -- . 丢弃所有已修改的文件
        result = subprocess.run(
            ['git', 'checkout', '--', '.'],
            cwd=repo_root_path,
            capture_output=True,
            text=True
        )
        self.log("git checkout -- . 完成")
        
        # Step 2: git clean -fd 删除所有未跟踪的文件和目录
        result = subprocess.run(
            ['git', 'clean', '-fd'],
            cwd=repo_root_path,
            capture_output=True,
            text=True
        )
        self.log("git clean -fd 完成")
        
        # Step 3: git fetch origin 获取远程仓库的最新信息
        result = subprocess.run(
            ['git', 'fetch', 'origin'],
            cwd=repo_root_path,
            capture_output=True,
            text=True
        )
        if result.returncode != 0:
            self.log(f"git fetch origin 失败: {result.stderr}")
            raise RuntimeError(f"获取远程仓库信息失败: {result.stderr}")
        self.log("git fetch origin 完成")
        
        # Step 4: git reset --hard origin/master 重置当前分支到远程分支的最新提交
        result = subprocess.run(
            ['git', 'reset', '--hard', 'origin/master'],
            cwd=repo_root_path,
            capture_output=True,
            text=True
        )
        if result.returncode != 0:
            self.log(f"git reset --hard origin/master 失败: {result.stderr}")
            raise RuntimeError(f"重置到远程分支失败: {result.stderr}")
        self.log("git reset --hard origin/master 完成")
        
        # Step 5: git pull --rebase
        result = subprocess.run(
            ['git', 'pull', '--rebase'],
            cwd=repo_root_path,
            capture_output=True,
            text=True
        )
        self.log("git pull --rebase 完成")
        self.log("Gerrit仓库已完整重置")
        
    def submit_to_gerrit(self, gerrit_path, subject):
        """提交到Gerrit评审"""
        self.log(f"正在提交Gerrit评审...")
        
        # git add
        result = subprocess.run(
            ['git', 'add', '.'],
            cwd=gerrit_path,
            capture_output=True,
            text=True
        )
        
        if result.returncode != 0:
            self.log(f"git add 失败: {result.stderr}")
            raise RuntimeError(f"git add 失败: {result.stderr}")
            
        self.log("文件已添加到暂存区")
        
        # git commit
        result = subprocess.run(
            ['git', 'commit', '-m', subject],
            cwd=gerrit_path,
            capture_output=True,
            text=True
        )
        
        if result.returncode != 0:
            self.log(f"git commit 输出: {result.stdout}")
            self.log(f"git commit 错误: {result.stderr}")
            if "nothing to commit" in result.stdout:
                self.log("没有变更需要提交")
                return
                
        self.log(f"提交完成: {subject}")
        
        # git push
        result = subprocess.run(
            ['git', 'push'],
            cwd=gerrit_path,
            capture_output=True,
            text=True
        )
        
        if result.returncode != 0:
            self.log(f"git push 失败: {result.stderr}")
            raise RuntimeError(f"提交Gerrit评审失败: {result.stderr}")
            
        self.log("已提交到Gerrit评审")
        self.log(f"推送结果: {result.stdout}")
        
    def preview_info(self):
        """预览信息"""
        self.clear_log()
        
        gerrit_path = self.gerrit_path_entry.get().strip()
        ai_script_path = self.ai_script_path_entry.get().strip()
        author = self.author_entry.get().strip()
        module_info_str = self.module_info_entry.get().strip()
        
        if not gerrit_path:
            messagebox.showwarning("警告", "请输入Gerrit本地归档路径")
            return
            
        if not ai_script_path:
            messagebox.showwarning("警告", "请输入AI生成脚本路径")
            return
            
        if not author:
            messagebox.showwarning("警告", "请输入作者名")
            return
            
        if not module_info_str:
            messagebox.showwarning("警告", "请输入模块信息（格式：40.03.01.01_ARP）")
            return
            
        try:
            # 解析模块信息
            module_info = self.parse_module_info(module_info_str)
            self.log(f"Gerrit路径: {gerrit_path}")
            self.log(f"模块信息输入: {module_info_str}")
            self.log(f"模块名: {module_info['module_name']}")
            self.log(f"模块编号: {module_info['module_number']}")
            
            # 查找Excel文件
            excel_path = self.find_excel_file(ai_script_path)
            self.log(f"Excel文件: {excel_path}")
            
            # 读取Excel数据
            cases = self.read_excel_data(excel_path)
            
            for case in cases:
                self.log(f"  用例名称: {case['case_name']}, 系统编号: {case['case_no']}")
                
            # 查找脚本文件（使用测试用例名称）
            for idx, case in enumerate(cases, 1):
                try:
                    script_path = self.find_script_file_by_name(ai_script_path, case['case_name'])
                    self.log(f"  脚本文件: {script_path.name}")
                    
                    # 生成新名称（包含测试用例编号）
                    new_name = self.generate_new_script_name(module_info, case['case_no'])
                    self.log(f"  新脚本名: {new_name}")
                except FileNotFoundError as e:
                    self.log(f"  警告: {e}")
                    
            # 查找拓扑文件
            try:
                topox_path = self.find_topox_file(ai_script_path)
                self.log(f"拓扑文件: {topox_path.name}")
                new_topox_name = self.generate_topox_name(gerrit_path)
                self.log(f"新拓扑名: {new_topox_name}")
            except FileNotFoundError as e:
                self.log(f"警告: {e}")
                
            # 检查Gerrit路径下是否存在conftest.py和__init__.py
            gerrit_path_obj = Path(gerrit_path)
            ai_path_obj = Path(ai_script_path)
            
            gerrit_conftest = gerrit_path_obj / "conftest.py"
            gerrit_init = gerrit_path_obj / "__init__.py"
            ai_conftest = ai_path_obj / "conftest.py"
            ai_init = ai_path_obj / "__init__.py"
            
            self.log(f"Gerrit路径下 conftest.py: {'存在' if gerrit_conftest.exists() else '不存在'}")
            self.log(f"Gerrit路径下 __init__.py: {'存在' if gerrit_init.exists() else '不存在'}")
            self.log(f"AI路径下 conftest.py: {'存在' if ai_conftest.exists() else '不存在'}")
            self.log(f"AI路径下 __init__.py: {'存在' if ai_init.exists() else '不存在'}")
            
            if not gerrit_conftest.exists() and ai_conftest.exists():
                self.log("将复制 conftest.py 到 Gerrit路径")
            if not gerrit_init.exists() and ai_init.exists():
                self.log("将复制 __init__.py 到 Gerrit路径")
            
            # 检查Gerrit仓库 - 直接查找Pre-archiving-cmwtest文件夹并检查.git
            path_parts = Path(gerrit_path).parts
            pre_archiving_path = None
            for part in path_parts:
                if 'Pre-archiving-cmwtest' in part or 'pre-archiving-cmwtest' in part.lower():
                    # 找到Pre-archiving-cmwtest文件夹
                    # 需要重新构建完整路径
                    for i, p in enumerate(path_parts):
                        if 'Pre-archiving-cmwtest' in p or 'pre-archiving-cmwtest' in p.lower():
                            pre_archiving_path = Path(*path_parts[:i+1])
                            break
                    break
            
            if pre_archiving_path and pre_archiving_path.exists():
                git_folder = pre_archiving_path / '.git'
                if git_folder.exists():
                    self.log(f"Pre-archiving-cmwtest路径: {pre_archiving_path}")
                    self.log(f"Gerrit仓库: 有效Git仓库 (.git文件夹存在)")
                else:
                    self.log(f"Pre-archiving-cmwtest路径: {pre_archiving_path}")
                    self.log(f"Gerrit仓库: 非Git仓库 (.git文件夹不存在)")
                    self.log("警告：后续Git操作可能失败！")
            else:
                self.log(f"Gerrit仓库: 未找到Pre-archiving-cmwtest文件夹")
                self.log("警告：后续Git操作可能失败！")
            
        except Exception as e:
            self.log(f"错误: {e}")
            messagebox.showerror("错误", str(e))
            
    def execute_submit(self):
        """执行提交"""
        self.clear_log()
        
        gerrit_path = self.gerrit_path_entry.get().strip()
        ai_script_path = self.ai_script_path_entry.get().strip()
        author = self.author_entry.get().strip()
        module_info_str = self.module_info_entry.get().strip()
        review_subject = self.review_subject_entry.get().strip()
        
        if not gerrit_path:
            messagebox.showwarning("警告", "请输入Gerrit本地归档路径")
            return
            
        if not ai_script_path:
            messagebox.showwarning("警告", "请输入AI生成脚本路径")
            return
            
        if not author:
            messagebox.showwarning("警告", "请输入作者名")
            return
            
        if not module_info_str:
            messagebox.showwarning("警告", "请输入模块信息（格式：40.03.01.01_ARP）")
            return
            
        if not review_subject:
            review_subject = "提交AI生成测试脚本"
            
        try:
            self.progress_bar['value'] = 0
                    
            # Step 1: 找到Pre-archiving-cmwtest仓库根目录
            self.log("Step 1: 查找Gerrit仓库根目录...")
            pre_archiving_path = self.find_pre_archiving_path(gerrit_path)
            if not pre_archiving_path:
                raise FileNotFoundError("路径中未找到Pre-archiving-cmwtest文件夹")
            self.log(f"Pre-archiving-cmwtest路径: {pre_archiving_path}")
                    
            # 检查.git文件夹
            git_folder = pre_archiving_path / '.git'
            if not git_folder.exists():
                raise FileNotFoundError(f"Gerrit仓库不存在.git文件夹: {pre_archiving_path}")
            self.log("Gerrit仓库: 有效Git仓库 (.git文件夹存在)")
            self.progress_bar['value'] = 10
                    
            # Step 2: 验证AI脚本路径
            self.log("Step 2: 验证AI脚本路径...")
            ai_path_obj = Path(ai_script_path)
            if not ai_path_obj.exists():
                raise FileNotFoundError(f"AI脚本路径不存在: {ai_script_path}")
            self.log(f"AI脚本路径: {ai_script_path}")
            self.progress_bar['value'] = 15
                    
            # Step 3: 查找Excel文件
            self.log("Step 3: 查找Excel文件...")
            excel_path = self.find_excel_file(ai_script_path)
            self.log(f"Excel文件: {excel_path}")
            self.progress_bar['value'] = 20
                    
            # Step 4: 读取Excel数据
            self.log("Step 4: 读取Excel数据...")
            cases = self.read_excel_data(excel_path)
            self.progress_bar['value'] = 30
                    
            # Step 5: 解析模块信息
            self.log("Step 5: 解析模块信息...")
            module_info = self.parse_module_info(module_info_str)
            self.log(f"模块信息输入: {module_info_str}")
            self.log(f"模块名: {module_info['module_name']}")
            self.log(f"模块编号: {module_info['module_number']}")
            self.progress_bar['value'] = 35
                    
            # Step 6: 预查找匹配的脚本文件
            self.log("Step 6: 预查找匹配的脚本文件...")
            matched_scripts = []
            for case in cases:
                try:
                    script_path = self.find_script_file_by_name(ai_script_path, case['case_name'])
                    matched_scripts.append({
                        'case': case,
                        'script_path': script_path
                    })
                    self.log(f"  匹配成功: {script_path.name} <-> 用例: {case['case_name']}")
                except FileNotFoundError as e:
                    self.log(f"  未匹配: 用例 '{case['case_name']}' - {e}")
                    
            self.log(f"找到 {len(matched_scripts)} 个匹配的脚本文件")
            self.progress_bar['value'] = 40
                    
            # 如果没有匹配的文件，提示并退出
            if len(matched_scripts) == 0:
                self.log("警告: 没有找到任何匹配的脚本文件，不执行后续操作")
                messagebox.showwarning("提示", "没有找到任何匹配的脚本文件，请检查Excel中的测试用例名称是否与脚本内容匹配")
                return
                    
            # Step 7: 重置Gerrit仓库（在仓库根目录执行）
            self.log("Step 7: 重置Gerrit仓库...")
            self.reset_gerrit_repo(str(pre_archiving_path))
            self.progress_bar['value'] = 50
                    
            # Step 8: 创建Gerrit目标路径（如果不存在）
            self.log("Step 8: 创建Gerrit目标路径...")
            gerrit_path_obj = Path(gerrit_path)
            if not gerrit_path_obj.exists():
                self.log(f"Gerrit路径不存在，正在创建: {gerrit_path}")
                gerrit_path_obj.mkdir(parents=True, exist_ok=True)
                self.log("路径已创建")
            else:
                self.log(f"Gerrit路径已存在: {gerrit_path}")
            self.progress_bar['value'] = 60
                    
            # Step 9: 处理脚本文件
            self.log("Step 9: 处理脚本文件...")
                    
            processed_count = 0
            for idx, item in enumerate(matched_scripts, 1):
                case = item['case']
                script_path = item['script_path']
                        
                self.log(f"  处理脚本: {script_path.name}")
                        
                # 生成新名称（包含测试用例编号）
                new_name = self.generate_new_script_name(module_info, case['case_no'])
                        
                # 复制脚本到Gerrit路径（先复制，再修改内容）
                new_script_path = gerrit_path_obj / new_name
                shutil.copy2(script_path, new_script_path)
                        
                # 修改复制后的脚本内容
                new_content = self.modify_script_content(new_script_path, case['case_no'], author)
                new_script_path.write_text(new_content, encoding='utf-8')
                self.log(f"    -> {new_name}")
                        
                processed_count += 1
                    
            self.progress_bar['value'] = 70
            
            # Step 10: 处理拓扑文件
            self.log("Step 10: 处理拓扑文件...")
            try:
                topox_path = self.find_topox_file(ai_script_path)
                new_topox_name = self.generate_topox_name(gerrit_path)
                
                # 复制拓扑文件
                new_topox_path = gerrit_path_obj / new_topox_name
                shutil.copy2(topox_path, new_topox_path)
                self.log(f"  {topox_path.name} -> {new_topox_name}")
            except FileNotFoundError as e:
                self.log(f"  警告: {e}")
                
            self.progress_bar['value'] = 75
            
            # Step 11: 复制conftest.py和__init__.py（仅当Gerrit路径下不存在时）
            self.log("Step 11: 复制conftest.py和__init__.py...")
            
            gerrit_conftest = gerrit_path_obj / "conftest.py"
            gerrit_init = gerrit_path_obj / "__init__.py"
            ai_conftest = ai_path_obj / "conftest.py"
            ai_init = ai_path_obj / "__init__.py"
            
            # 只有Gerrit路径下不存在且AI路径下存在时才复制
            if not gerrit_conftest.exists() and ai_conftest.exists():
                shutil.copy2(ai_conftest, gerrit_conftest)
                self.log("  已复制 conftest.py 到 Gerrit路径")
            else:
                self.log("  conftest.py: Gerrit路径下已存在或AI路径下不存在，跳过")
                
            if not gerrit_init.exists() and ai_init.exists():
                shutil.copy2(ai_init, gerrit_init)
                self.log("  已复制 __init__.py 到 Gerrit路径")
            else:
                self.log("  __init__.py: Gerrit路径下已存在或AI路径下不存在，跳过")
                
            self.progress_bar['value'] = 80
            
            # Step 12: 提交Gerrit评审
            self.log("Step 12: 提交Gerrit评审...")
            self.submit_to_gerrit(gerrit_path, review_subject)
            self.progress_bar['value'] = 100
            
            self.log("=" * 50)
            self.log("执行完成!")
            self.log(f"处理脚本数量: {processed_count}")
            
            messagebox.showinfo("完成", f"已成功提交Gerrit评审\n处理脚本数量: {processed_count}")
            
        except Exception as e:
            self.log(f"错误: {e}")
            messagebox.showerror("错误", str(e))
            self.progress_bar['value'] = 0


def main():
    root = tk.Tk()
    app = ScriptSubmitTool(root)
    root.mainloop()


if __name__ == "__main__":
    main()