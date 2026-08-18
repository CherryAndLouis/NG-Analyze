# 高级解析和提取

本文档介绍从 H3C Press 文档搜索结果中提取结构化信息的高级解析技术。

## 概述

搜索技能已经内置了结构化内容提取，返回的结果中包含了丰富的结构化信息，通常不需要额外的解析。

### 已包含的结构化信息

搜索结果中已经包含了以下结构化信息：

- **cmd_ke**: 命令变体分析、参数信息、使用指导、示例、相关命令
- **press_config_des**: 配置步骤、可选标记、缺省信息、注意事项
- **v9_press_example**: 组网需求、配置步骤、拓扑信息、验证方法
- **design_ke**: 测试点、拓扑信息、脚本片段、约束条件

---

## 直接使用结构化数据

### cmd_ke - 使用命令变体分析

```python
import json
from scripts.search_h3c import search_h3c

result = search_h3c("cmd_ke", "display ipv6 routing-table")

if result["success"]:
    for item in result["results"]:
        # 直接使用变体分析
        variant_analysis = item.get("variant_analysis", {})
        
        if variant_analysis.get("has_variants"):
            # 多个命令变体
            variants = variant_analysis.get("variants", [])
            for i, variant in enumerate(variants, 1):
                syntax = variant["syntax"]
                # 语法可能包含换行符，分割成多个命令
                commands = syntax.split('\n')
                for cmd in commands:
                    print(f"命令 {i}: {cmd}")
        else:
            # 单个命令
            cmd = item.get("cmd", "")
            print(f"命令: {cmd}")
```

### press_config_des - 使用配置步骤

```python
result = search_h3c("press_config_des", "ARP固化")

if result["success"]:
    for item in result["results"]:
        # 直接使用结构化步骤
        steps = item.get("steps", [])
        function = item.get("function", "")
        
        print(f"功能: {function}")
        print(f"总步骤数: {item.get('total_steps', 0)}")
        print(f"必需步骤数: {item.get('required_steps', 0)}")
        print(f"可选步骤数: {item.get('optional_steps', 0)}")
        
        for step in steps:
            step_num = step["step_number"]
            action = step["action"]
            command = step["command"]
            is_optional = step["is_optional"]
            
            status = "可选" if is_optional else "必需"
            print(f"  步骤{step_num} [{status}]: {action}")
            print(f"    命令: {command}")
```

### v9_press_example - 使用配置步骤和拓扑

```python
result = search_h3c("v9_press_example", "ARP")

if result["success"]:
    for item in result["results"]:
        # 使用网络需求
        network_reqs = item.get("network_requirements", "")
        print(f"网络需求: {network_reqs}")
        
        # 使用配置步骤
        config_steps = item.get("config_steps", [])
        for step in config_steps:
            device = step["device"]
            command = step["command"]
            comment = step["comment"]
            print(f"  [{device}] {comment}")
            print(f"    命令: {command}")
        
        # 使用拓扑信息
        topology = item.get("topology", {})
        if topology.get("has_topology"):
            print(f"拓扑: {topology.get('description', '')}")
            devices = topology.get("devices", [])
            if devices:
                print(f"  设备: {', '.join(devices)}")
```

### design_ke - 使用测试点和脚本

```python
result = search_h3c("design_ke", "locator路由")

if result["success"]:
    for item in result["results"]:
        # 使用测试点
        test_points = item.get("test_points", [])
        feature_name = item.get("feature_name", "")
        
        print(f"功能: {feature_name}")
        print(f"测试点数量: {item.get('test_points_count', 0)}")
        
        for tp in test_points:
            point_num = tp["point_number"]
            title = tp["title"]
            description = tp["description"]
            
            print(f"  测试点 {point_num}: {title}")
            print(f"    描述: {description}")
            
            # 使用拓扑信息
            topology = tp.get("topology", {})
            devices = topology.get("devices", [])
            links = topology.get("links", [])
            
            if devices:
                print(f"    设备: {', '.join(devices)}")
            if links:
                print(f"    连接: {', '.join(links)}")
            
            # 使用脚本片段
            snippets = tp.get("script_snippets", [])
            for snippet in snippets:
                content = snippet["content"]
                print(f"    脚本: {content[:100]}...")
```

---

## 高级提取技术

### 提取 display 验证命令

从配置示例中提取 display 命令用于验证：

```python
import re

def extract_display_commands(content: str) -> list:
    """从内容中提取 display 验证命令"""
    # 匹配 display 开头的命令
    pattern = r'(?:^|[\n\s])(display\s+[^\n]+?)(?:\s*$|[\n])'
    matches = re.findall(pattern, content, re.MULTILINE)
    
    # 去重并过滤
    seen = set()
    commands = []
    for cmd in matches:
        cmd = cmd.strip()
        if cmd and cmd not in seen:
            seen.add(cmd)
            commands.append(cmd)
    
    return commands

# 使用示例
result = search_h3c("cmd_ke", "display arp")
if result["success"]:
    for item in result["results"]:
        examples = item.get("examples", "")
        display_cmds = extract_display_commands(examples)
        print("验证命令:")
        for cmd in display_cmds:
            print(f"  {cmd}")
```

### 生成测试用例

从配置步骤生成标准测试用例：

```python
def generate_test_case(config_result: dict) -> dict:
    """从 press_config_des 结果生成测试用例"""
    
    test_case = {
        "test_case_name": config_result.get("function", ""),
        "description": config_result.get("title", ""),
        "category": config_result.get("category", ""),
        "steps": []
    }
    
    # 转换步骤格式
    for step in config_result.get("steps", []):
        test_step = {
            "step_number": step["step_number"],
            "action": step["action"],
            "command": step["command"],
            "expected": "配置成功"  # 可以从其他信息推断
        }
        
        # 添加可选标记
        if step.get("is_optional"):
            test_step["is_optional"] = True
        
        test_case["steps"].append(test_step)
    
    return test_case

# 使用示例
result = search_h3c("press_config_des", "ARP固化")
if result["success"]:
    for item in result["results"]:
        test_case = generate_test_case(item)
        print(json.dumps(test_case, indent=2, ensure_ascii=False))
```

### 提取网络拓扑

从组网示例中提取拓扑信息：

```python
def extract_topology(topology: dict) -> dict:
    """提取并标准化拓扑信息"""
    
    if not topology.get("has_topology"):
        return None
    
    result = {
        "description": topology.get("description", ""),
        "devices": topology.get("devices", []),
        "ports": [],
        "links": []
    }
    
    # 从脚本片段中提取设备信息
    # 这可以进一步扩展以解析更复杂的拓扑
    return result

# 使用示例
result = search_h3c("v9_press_example", "OSPF")
if result["success"]:
    for item in result["results"]:
        topology = item.get("topology", {})
        extracted = extract_topology(topology)
        if extracted:
            print("拓扑信息:")
            print(f"  描述: {extracted['description']}")
            print(f"  设备: {', '.join(extracted['devices'])}")
```

---

## 命令变体处理

### 分割多行命令

处理包含换行符的命令语法：

```python
def split_command_variants(syntax: str) -> list:
    """将多行命令语法分割成独立命令"""
    
    if not syntax:
        return []
    
    # 按换行符分割
    lines = syntax.split('\n')
    
    # 清理并过滤空行
    commands = []
    for line in lines:
        line = line.strip()
        if line:
            commands.append(line)
    
    return commands

# 使用示例
result = search_h3c("cmd_ke", "display ipv6 routing-table")
if result["success"]:
    for item in result["results"]:
        variant_analysis = item.get("variant_analysis", {})
        variants = variant_analysis.get("variants", [])
        
        for variant in variants:
            syntax = variant.get("syntax", "")
            commands = split_command_variants(syntax)
            
            print(f"变体: {variant.get('variant_name')}")
            for i, cmd in enumerate(commands, 1):
                print(f"  命令 {i}: {cmd}")
```

### 分析命令组合

使用内置的组合信息：

```python
def analyze_command_combinations(item: dict) -> dict:
    """分析命令的所有可能组合"""
    
    variant_analysis = item.get("variant_analysis", {})
    variants = variant_analysis.get("variants", [])
    
    if not variants:
        return {}
    
    first_variant = variants[0]
    combo_info = first_variant.get("combination_info", {})
    
    return {
        "has_parameters": combo_info.get("has_parameters", False),
        "total_combinations": combo_info.get("combination_count", 0),
        "available_parameters": combo_info.get("available_parameters", []),
        "combinations": combo_info.get("combinations", [])[:10]  # 前10个组合
    }

# 使用示例
result = search_h3c("cmd_ke", "ospf")
if result["success"]:
    for item in result["results"]:
        analysis = analyze_command_combinations(item)
        
        if analysis.get("has_parameters"):
            print(f"参数组合分析:")
            print(f"  总组合数: {analysis['total_combinations']}")
            print(f"  可用参数: {len(analysis['available_parameters'])} 个")
            print(f"  示例组合:")
            for combo in analysis['combinations'][:5]:
                print(f"    - {combo}")
```

---

## 实用工具函数

### 提取所有命令

从结果中提取所有相关命令：

```python
def extract_all_commands(result: dict) -> list:
    """从搜索结果中提取所有命令"""
    
    commands = []
    index = result.get("index", "")
    
    for item in result.get("results", []):
        if index == "cmd_ke":
            cmd = item.get("cmd", "")
            if cmd:
                commands.append(cmd)
        elif index == "press_config_des":
            for step in item.get("steps", []):
                cmd = step.get("command", "")
                if cmd:
                    commands.append(cmd)
        elif index == "v9_press_example":
            for step in item.get("config_steps", []):
                cmd = step.get("command", "")
                if cmd:
                    # 多行命令，分割后添加
                    for line in cmd.split('\n'):
                        line = line.strip()
                        if line:
                            commands.append(line)
    
    return list(set(commands))  # 去重

# 使用示例
result = search_h3c("press_config_des", "ARP固化")
if result["success"]:
    all_commands = extract_all_commands(result)
    print("所有相关命令:")
    for cmd in all_commands:
        print(f"  {cmd}")
```

### 生成配置脚本

从组网示例生成完整配置脚本：

```python
def generate_config_script(example_result: dict) -> str:
    """从组网示例生成配置脚本"""
    
    script_lines = []
    
    # 添加标题
    title = example_result.get("section_title", "")
    if title:
        script_lines.append(f"# {title}")
        script_lines.append("")
    
    # 添加网络需求
    network_reqs = example_result.get("network_requirements", "")
    if network_reqs:
        script_lines.append("# 网络需求")
        script_lines.append(f"# {network_reqs}")
        script_lines.append("")
    
    # 添加配置步骤
    config_steps = example_result.get("config_steps", [])
    for step in config_steps:
        device = step["device"]
        comment = step["comment"]
        commands = step["command"].split('\n')
        
        script_lines.append(f"# {comment}")
        for cmd in commands:
            cmd = cmd.strip()
            if cmd and not cmd.startswith('#'):
                script_lines.append(f"{device}#{cmd}")
        script_lines.append("")
    
    return '\n'.join(script_lines)

# 使用示例
result = search_h3c("v9_press_example", "OSPF")
if result["success"]:
    for item in result["results"]:
        script = generate_config_script(item)
        print(script)
```

---

## 性能考虑

### 批量处理

高效处理多个搜索结果：

```python
def batch_search_and_process(queries: list, index: str) -> list:
    """批量搜索并处理结果"""
    
    results = []
    for query in queries:
        result = search_h3c(index, query)
        if result["success"]:
            results.extend(result["results"])
    
    return results

# 使用示例
queries = ["ARP固化", "OSPF配置", "VLAN配置"]
all_results = batch_search_and_process(queries, "press_config_des")

print(f"共找到 {len(all_results)} 个结果")
for item in all_results:
    print(f"  - {item.get('function', item.get('title', ''))}")
```

### 缓存结果

缓存搜索结果以提高性能：

```python
from functools import lru_cache

@lru_cache(maxsize=128)
def cached_search(index: str, query: str) -> dict:
    """带缓存的搜索"""
    return search_h3c(index, query)

# 使用相同
result = cached_search("cmd_ke", "display arp")
```

---

## 错误处理

### 安全提取

带错误处理的安全提取：

```python
def safe_extract(data: dict, *keys, default=None):
    """安全提取嵌套字典数据"""
    
    result = data
    for key in keys:
        if isinstance(result, dict):
            result = result.get(key)
            if result is None:
                return default
        else:
            return default
    
    return result if result is not None else default

# 使用示例
result = search_h3c("cmd_ke", "display arp")
if result["success"]:
    for item in result["results"]:
        # 安全提取嵌套字段
        variant_name = safe_extract(item, "variant_analysis", "variants", 0, "variant_name", default="未知")
        print(f"变体: {variant_name}")
```

### 验证数据

验证结果数据完整性：

```python
def validate_result(result: dict, required_fields: list) -> bool:
    """验证结果包含必需字段"""
    
    if not result.get("success"):
        return False
    
    for item in result.get("results", []):
        for field in required_fields:
            if field not in item:
                print(f"缺少必需字段: {field}")
                return False
    
    return True

# 使用示例
result = search_h3c("cmd_ke", "display arp")
is_valid = validate_result(result, ["cmd", "view", "module"])
if is_valid:
    print("结果验证通过")
```

---

## 相关文档

- [INDEX_FORMATS.md](INDEX_FORMATS.md) - 索引字段详细说明
- [SKILL.md](SKILL.md) - 技能主文档
- [REFERENCE.md](REFERENCE.md) - 高级功能参考
- [EXAMPLES.md](examples/EXAMPLES.md) - 使用示例