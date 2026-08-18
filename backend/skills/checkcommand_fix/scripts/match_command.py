#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
根据实际命令匹配命令原型和所在章节


AI_FingerPrint_UUID: 20260525-yZ58hPCB
"""

import json
import os
import re
import sys
import concurrent.futures
from tqdm import tqdm
import pickle
import time

# 全局缓存变量
_command_cache = None
_cache_timestamp = 0
_cache_file = 'command_cache.pkl'
_cache_validity = 999999999999999999999999999999999999999  # 缓存有效期（秒）

def load_command_cache():
    """
    加载命令缓存
    
    Returns:
        dict: 命令缓存字典，包含所有命令信息
    """
    global _command_cache, _cache_timestamp
    
    # 检查缓存文件是否存在且未过期
    cache_path = os.path.join(os.path.dirname(__file__), _cache_file)
    if os.path.exists(cache_path):
        file_mtime = os.path.getmtime(cache_path)
        current_time = time.time()
        
        if current_time - file_mtime < _cache_validity:
            try:
                with open(cache_path, 'rb') as f:
                    _command_cache = pickle.load(f)
                _cache_timestamp = file_mtime
                print("加载命令缓存成功！")
                return _command_cache
            except Exception as e:
                print(f"加载缓存失败: {str(e)}")
    
    return None

def save_command_cache(cache_data):
    """
    保存命令缓存
    
    Args:
        cache_data: 要保存的缓存数据
    """
    try:
        cache_path = os.path.join(os.path.dirname(__file__), _cache_file)
        with open(cache_path, 'wb') as f:
            pickle.dump(cache_data, f)
        print("命令缓存保存成功！")
    except Exception as e:
        print(f"保存缓存失败: {str(e)}")

def build_command_cache():
    """
    构建命令缓存
    
    Returns:
        dict: 构建的命令缓存，包含两个部分：
              - 'all_commands': 所有命令的列表
              - 'by_first_word': 按第一个关键字索引的命令字典
    """
    print("开始构建命令缓存...")
    
    # 存储所有命令信息
    all_commands = []
    # 按第一个关键字索引命令
    by_first_word = {}
    
    # 遍历 merged_json_files 目录下的所有 JSON 文件
    json_dir = os.path.join(os.path.dirname(__file__), 'merged_json_files')
    json_files = [f for f in os.listdir(json_dir) if f.endswith('.json') and f != 'all_merged_data.json']
    
    total_files = len(json_files)
    print(f"共处理 {total_files} 个文件...")
    
    # 准备文件列表
    file_tasks = []
    for file_name in json_files:
        file_path = os.path.join(json_dir, file_name)
        file_tasks.append(file_path)
    
    # 使用线程池并行处理文件
    cpu_count = os.cpu_count() if os.cpu_count() else 4
    max_workers = min(20, cpu_count * 4)  # 设置合理的线程数
    print(f"使用 {max_workers} 个线程并行处理...")
    
    def process_file_for_cache(file_path):
        """处理单个文件并提取命令信息"""
        file_commands = []
        file_name = os.path.basename(file_path)
        
        try:
            # 读取 JSON 文件
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # 遍历 merged_content 中的每个命令条目
            merged_content = data.get('merged_content', [])
            for item in merged_content:
                title1 = item.get('title1', '')
                title2 = item.get('title2', '')
                heading = item.get('heading', '')
                generated_regexes = item.get('generated_regexes', [])
                
                # 遍历生成的正则表达式
                for regex_info in generated_regexes:
                    command_proto = regex_info.get('command_proto', '')
                    regex_pattern = regex_info.get('regex', '')
                    
                    if not regex_pattern:
                        continue
                    
                    # 提取命令原型的第一个关键字
                    first_word = ''
                    if command_proto:
                        # 分割命令，获取第一个单词
                        parts = command_proto.split()
                        if parts:
                            # 去除可能的括号等符号，只保留第一个单词
                            first_word_candidate = parts[0].strip('[]{}()<>')
                            # 确保第一个单词是有效的
                            if first_word_candidate:
                                first_word = first_word_candidate
                    
                    # 存储命令信息
                    cmd_info = {
                        'file_path': file_path,
                        'file_name': file_name,
                        'title1': title1,
                        'title2': title2,
                        'heading': heading,
                        'command_proto': command_proto,
                        'regex_pattern': regex_pattern,
                        'first_word': first_word,
                        'md_content': item.get('md_content', ''),
                        'content': item.get('content', '')
                    }
                    file_commands.append(cmd_info)
        except Exception as e:
            # 静默处理错误
            pass
        
        return file_commands
    
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
        # 提交所有任务
        future_to_file = {executor.submit(process_file_for_cache, file_path): file_path for file_path in file_tasks}
        
        # 使用 tqdm 显示进度
        with tqdm(total=total_files, desc="构建缓存", unit="file") as pbar:
            for future in concurrent.futures.as_completed(future_to_file):
                # 获取任务结果
                file_commands = future.result()
                if file_commands:
                    all_commands.extend(file_commands)
                pbar.update(1)
    
    # 构建按第一个关键字索引的字典
    for cmd_info in all_commands:
        first_word = cmd_info.get('first_word', '')
        if first_word:
            if first_word not in by_first_word:
                by_first_word[first_word] = []
            by_first_word[first_word].append(cmd_info)
    
    # 构建缓存数据结构
    cache_data = {
        'all_commands': all_commands,
        'by_first_word': by_first_word
    }
    
    print(f"命令缓存构建完成，共包含 {len(all_commands)} 条命令信息")
    print(f"按第一个关键字索引，共包含 {len(by_first_word)} 个不同的关键字")
    save_command_cache(cache_data)
    return cache_data

def get_command_cache():
    """
    获取命令缓存，如果不存在则构建
    
    Returns:
        dict: 命令缓存
    """
    global _command_cache
    
    # 尝试加载缓存
    if _command_cache is None:
        _command_cache = load_command_cache()
    
    # 如果缓存不存在或过期，构建新缓存
    if _command_cache is None:
        _command_cache = build_command_cache()
    
    return _command_cache

def find_command_info(actual_command):
    """
    根据实际命令查找对应的命令原型和所在章节
    
    Args:
        actual_command: 实际下发的命令字符串
        
    Returns:
        list: 匹配的命令信息列表，每个元素包含文件路径、章节信息、命令原型等
    """
    # 预处理实际命令：去除首尾空格，标准化空格
    actual_command = re.sub(r'\s+', ' ', actual_command.strip())
    
    # 存储匹配结果
    match_results = []
    
    # 获取命令缓存
    command_cache = get_command_cache()
    
    # 提取实际命令的第一个关键字
    actual_first_word = ''
    if actual_command:
        parts = actual_command.split()
        if parts:
            actual_first_word = parts[0]
    
    # 确定要匹配的命令列表
    commands_to_match = []
    if actual_first_word:
        # 使用按第一个关键字索引的缓存
        by_first_word = command_cache.get('by_first_word', {})
        if actual_first_word in by_first_word:
            commands_to_match = by_first_word[actual_first_word]
            print(f"找到第一个关键字 '{actual_first_word}'，共 {len(commands_to_match)} 条相关命令")
        else:
            # 如果第一个关键字不在索引中，使用所有命令
            commands_to_match = command_cache.get('all_commands', [])
            print(f"第一个关键字 '{actual_first_word}' 不在索引中，使用所有命令进行匹配")
    else:
        # 如果实际命令为空，使用所有命令
        commands_to_match = command_cache.get('all_commands', [])
        print("实际命令为空，使用所有命令进行匹配")
    
    total_commands = len(commands_to_match)
    print(f"开始搜索匹配的命令原型，共检查 {total_commands} 条命令...")
    
    # 遍历要匹配的命令
    for cmd_info in tqdm(commands_to_match, desc="匹配命令", unit="cmd"):
        regex_pattern = cmd_info.get('regex_pattern', '')
        
        if not regex_pattern:
            continue
        
        try:
            # 尝试匹配实际命令
            match = re.match(regex_pattern, actual_command)
            if match:
                # 计算匹配精度（匹配长度占命令总长度的比例）
                match_length = len(match.group(0))
                precision = match_length / len(actual_command)
                
                # 记录匹配结果
                match_results.append({
                    'file_path': cmd_info.get('file_path', ''),
                    'file_name': cmd_info.get('file_name', ''),
                    'title1': cmd_info.get('title1', ''),
                    'title2': cmd_info.get('title2', ''),
                    'heading': cmd_info.get('heading', ''),
                    'command_proto': cmd_info.get('command_proto', ''),
                    'actual_command': actual_command,
                    'precision': precision,
                    'md_content': cmd_info.get('md_content', ''),
                    'content': cmd_info.get('content', '')
                })
        except re.error:
            # 正则表达式错误，跳过
            continue
    
    # 按匹配精度排序，精度高的排在前面
    match_results.sort(key=lambda x: x['precision'], reverse=True)
    
    return match_results

def main():
    if len(sys.argv) != 2:
        print("用法: python match_command.py \"实际下发的命令\"")
        print("示例: python match_command.py \"display interface GigabitEthernet 1/0/1\"")
        return
    
    actual_command = sys.argv[1]
    results = find_command_info(actual_command)
    
    if not results:
        print("未找到匹配的命令原型")
        return
    
    print(f"\n找到 {len(results)} 个匹配的命令原型:")
    print("=" * 80)
    
    # 显示前5个最匹配的结果
    for i, result in enumerate(results[:5], 1):
        print(f"\n匹配 #{i} (精度: {result['precision']:.2f}):")
        print(f"  所在文件: {result['file_name']}")
        print(f"  章节: {result['title1']} > {result['title2']}")
        print(f"  命令标题: {result['heading']}")
        print(f"  命令原型: {result['command_proto']}")
        print(f"  实际命令: {result['actual_command']}")
        # 显示内容信息
        if result.get('md_content'):
            print(f"  MD内容: {result['md_content'][:100]}...")  # 只显示前100个字符
        elif result.get('content'):
            print(f"  内容: {result['content'][:100]}...")  # 只显示前100个字符
    
    if len(results) > 5:
        print(f"\n... 还有 {len(results) - 5} 个匹配结果未显示")

if __name__ == "__main__":
    main()