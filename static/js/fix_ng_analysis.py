#!/usr/bin/env python3
import re

# 读取文件
with open(r'D:\AI_Script\AIAnasys\qoder_new\qoder\static\js\ng_analysis.js', 'r', encoding='utf-8') as f:
    content = f.read()

# 读取替换内容
with open(r'D:\AI_Script\AIAnasys\qoder_new\qoder\static\js\ng_analysis_replacement.txt', 'r', encoding='utf-8') as f:
    replacement = f.read()

# 找到包含 aiReason 的部分并替换
# 匹配从 "const aiReason" 开始到 "}).join('');" 结束的部分
pattern = r"const aiReason = item\.ai_reason[^\}]+\}\)\.join\(''\);\s*"
match = re.search(pattern, content, re.DOTALL)

if match:
    old_text = match.group(0)
    content = content.replace(old_text, replacement)
    
    with open(r'D:\AI_Script\AIAnasys\qoder_new\qoder\static\js\ng_analysis.js', 'w', encoding='utf-8') as f:
        f.write(content)
    print('Replacement done!')
else:
    print('Pattern not found')
    # 打印相关内容帮助调试
    idx = content.find('const aiReason')
    if idx >= 0:
        print('Found at index:', idx)
        print('Context:', content[idx:idx+500])