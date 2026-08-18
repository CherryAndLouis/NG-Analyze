---
name: search-h3c-press
description: 搜索H3C Press文档，包括命令手册、配置指南和组网设计示例。支持4个知识库的混合搜索：cmd_ke（命令参考）、press_config_des（配置步骤）、v9_press_example（组网示例）和design_ke（测试设计）。返回结构化结果，包含提取的命令语法、参数、使用指导和配置示例。
type: 文档搜索
best_for: 测试用例生成, 命令参考, 配置查询, 组网背景, 常用测试设计经验
scenarios:
  - "基于Press文档引用生成测试用例"
  - "查找命令语法和参数说明"
  - "查询特定功能的配置步骤"
  - "搜索组网配置示例"
  - "根据已有文档验证测试命令"
references:
  - REFERENCE.md: "高级功能和集成指南"
  - INDEX_FORMATS.md: "索引字段详细说明"
  - PARSING.md: "内容解析和提取方法"
  - examples/README.md: "使用示例和教程"
---

# H3C Press 文档搜索

## 概述

通过 Elasticsearch 混合搜索（关键字 + 向量）访问 4 个 H3C 专业知识库，返回结构化结果用于测试用例生成、配置设计和命令参考。

## 知识库

| 索引库 | 描述 | 大小 |
|-------|-------------|------|
| `cmd_ke` | 命令参考手册 | 50K+ |
| `press_config_des` | 配置步骤库 | 30K+ |
| `v9_press_example` | 组网配置库 | 10K+ |
| `design_ke` | 测试设计库 | 5K+ |

## 快速开始

### Python API

```python
from skills.search_h3c_press import search_h3c_documentation

# 搜索命令
result = search_h3c_documentation(
    query="display ospf peer",
    index_type="cmd_ke",
    max_results=5
)

print(f"找到 {result['count']} 个结果")
```

### 命令行

```bash
# 搜索命令
python -m skills.search_h3c_press.scripts.search_h3c \
    --index cmd_ke \
    --description "display ospf peer"

# 自动选择索引
python -m skills.search_h3c_press.scripts.search_h3c \
    --index auto \
    --description "OSPF配置"
```

### 示例和教程

查看完整使用示例：
- [examples/README.md](examples/README.md) - 入门指南和教程

快速演示：
```bash
# 运行快速演示
cd examples && ./quick_demo.sh
```

## 搜索结果格式

### cmd_ke（命令参考）

**特点：** 已自动解析命令结构、参数、视图、使用指导和举例！

```json
{
  "section_title": "ARP自动扫描、固化配置命令",
  "module": "ARP自动扫描、固化",
  "cmd": "arp scan",
  "view": "三层以太网接口视图 三层以太网子接口视图...",
  "usage_notes": "扫描操作可能比较耗时...",
  "examples": "# 对接口GigabitEthernet1/0/1下的主IP地址网段内的邻居进行扫描...",
  "related_commands": [],
  "parameters": [
    {
      "name": "start-ip-address",
      "description": "ARP扫描区间的起始IP地址"
    }
  ],
  "variant_analysis": {
    "has_variants": false,
    "total_variants": 1,
    "combinations": ["arp scan", "arp scan X.X.X.X to X.X.X.X"]
  },
  "raw_content": "**arp scan**命令用来开启ARP自动扫描功能..."
}
```

**关键字段：**
- `section_title`: 原始章节标题（未处理的原始名称）
- `module`: 从 section_title 提取的模块名（去除"配置命令"后缀）
- `cmd`: 命令语法
- `view`: 可用的视图（已提取）
- `usage_notes`: 使用指导（已提取）
- `examples`: 配置举例（已提取）
- `related_commands`: 相关命令列表（已提取）
- `parameters`: 解析后的参数列表
- `display_info_table`: display命令显示信息描述表（仅display类命令）
  - **说明**：对于 display 类命令，提取命令显示信息描述表中的字段说明
  - **格式**：数组，每个元素包含字段名和描述
  - **示例**：
    ```json
    "display_info_table": [
      {
        "field": "IP address",
        "description": "ARP表项的IP地址"
      },
      {
        "field": "MAC address",
        "description": "ARP表项的MAC地址"
      },
      {
        "field": "VLAN/VSI name",
        "description": "ARP表项所属的公网VLAN ID或VSI名称"
      }
    ]
    ```
  - **用途**：用于解析 display 命令的输出结果，生成验证步骤
- `variant_analysis`: 命令变体分析
  - `combinations`: 可能的命令组合
  - `parse_status`: 解析状态
  - `available_parameters`: 可用参数详情
- `raw_content`: 原始完整内容

### press_config_des（配置步骤）

**特点：** 已自动解析为结构化步骤，可直接用于测试用例生成！

```json
{
  "title": "ARP攻击防御/配置ARP自动扫描、固化功能/配置ARP固化功能",
  "category": "ARP攻击防御",
  "subcategory": "配置ARP自动扫描、固化功能",
  "function": "配置ARP固化功能",
  "steps": [
    {
      "step_number": 1,
      "action": "进入系统视图。",
      "command": "system-view",
      "is_optional": false,
      "has_default": false,
      "note": ""
    },
    {
      "step_number": 2,
      "action": "将设备上的动态ARP表项转化成静态ARP表项。",
      "command": "arp fixup",
      "is_optional": false
    }
  ],
  "total_steps": 2,
  "required_steps": 2,
  "optional_steps": 0,
  "raw_content": "(1) 进入系统视图。\n**system-view**\n..."
}
```

**关键字段：**
- `steps`: **已解析的结构化步骤**（可直接用于测试步骤）
  - `step_number`: 步骤编号
  - `action`: 操作描述（可用作测试步骤的 action 字段）
  - `command`: 具体命令（可用作测试步骤的 command 字段）
  - `is_optional`: 是否可选步骤
  - `has_default`: 是否有默认值
  - `note`: 注意事项（可添加到测试步骤的 verify 字段）
- `total_steps`: 总步骤数
- `required_steps`: 必需步骤数
- `raw_content`: 原始内容（用于详细说明）

### v9_press_example（组网配置）

**特点：** 已自动提取网络需求、配置步骤和验证方法！

```json
{
  "section_title": "配置源MAC地址固定的ARP攻击检测功能",
  "network_requirements": "某局域网内客户端通过网关与外部网络通信，网络环境如[图1-2]{.underline}所示。\n网络管理员希望能够防止因恶意用户对网关Device发送大量ARP报文，造成设备Device瘫痪...",
  "config_steps": [
    {
      "device": "Device",
      "command": "system-view",
      "comment": "开启源MAC固定ARP攻击检测功能，并选择过滤模式。"
    },
    {
      "device": "Device",
      "command": "arp source-mac filter",
      "comment": ""
    },
    {
      "device": "Device",
      "command": "arp source-mac threshold 30",
      "comment": "配置源MAC固定ARP报文攻击检测阈值为30个。"
    }
  ],
  "verification": "",
  "topology": {
    "has_topology": true,
    "description": "源MAC地址固定的ARP攻击检测功能配置组网图",
    "devices": [],
    "image_path": "/home/g23702/project/press/20-安全/18-ARP攻击防御/ARP攻击防御配置/media/image2.emf"
  },
  "raw_content": "#### 组网需求\n某局域网内客户端通过网关与外部网络通信..."
}
```

**关键字段：**
- `section_title`: 原始章节标题
- `network_requirements`: 组网需求描述
- `config_steps`: 配置步骤列表（已解析 device+command+comment）
- `verification`: 验证方法
- `topology`: 拓扑信息（含描述、设备和图片路径）
- `raw_content`: 原始完整内容（图片路径已自动转换为 Linux 路径）

**config_steps 字段说明：**
- `device`: 执行命令的设备名称
- `command`: 完整的命令字符串（包括所有参数）
- `comment`: 命令前的注释说明（如果有）

**topology 字段说明：**
- `has_topology`: 是否有拓扑图
- `description`: 拓扑图描述
- `devices`: 设备列表（预留字段）
- `image_path`: 拓扑图片的完整路径（已转换为 Linux 路径）

### design_ke（测试设计库）

**特点：** 已自动提取功能信息、测试点、拓扑和脚本片段！

```json
{
  "title": "SRv6业务测试设计文档",
  "feature_name": "SRv6",
  "author": "KE团队",
  "test_points_count": 3,
  "test_points": [
    {
      "point_number": "1.1",
      "title": "基础SRv6功能测试",
      "description": "验证基础的SRv6转发功能是否正常",
      "topology": {
        "devices": ["DeviceA", "DeviceB"],
        "ports": ["GigabitEthernet1/0/1", "GigabitEthernet2/0/1"],
        "links": ["DeviceA.GigabitEthernet1/0/1 to DeviceB.GigabitEthernet2/0/1"]
      },
      "script_snippets": [
        {
          "type": "python",
          "content": "# 配置SRv6基础功能\nsystem-view\nsegment-routing ipv6 locator Loc1 100:1::/64"
        }
      ],
      "constraints": [
        {
          "section": "1.1",
          "constraints": ["确保设备支持SRv6功能", "测试网络环境正常"]
        }
      ]
    }
  ],
  "constraints": [
    "确保设备支持SRv6功能",
    "测试网络环境正常",
    "避免在业务高峰期执行测试"
  ],
  "raw_content": "## SRv6业务测试设计文档\n\n### 1.1 基础SRv6功能测试\n\n#### 描述\n验证基础的SRv6转发功能是否正常..."
}
```

**关键字段：**
- `title`: 原始标题
- `feature_name`: 功能名称（从特性中自动提取）
- `author`: KE作者信息
- `test_points_count`: 测试点数量（统计值）
- `test_points`: 测试点列表（已解析）
  - `point_number`: 测试点编号（如 "1.1"）
  - `title`: 测试点标题
  - `description`: 测试点描述
  - `topology`: 测试网络拓扑信息
  - `script_snippets`: 脚本片段列表
  - `constraints`: 该测试点的约束条件
- `constraints`: 所有测试点的约束条件列表
- `raw_content`: 原始完整内容

**test_points 字段说明：**
- `topology`: 包含设备、端口和连接信息
- `script_snippets`: Python脚本片段，包含配置命令
- `constraints`: 每个测试点的特定约束条件

**constraints 字段说明：**
- 全局约束条件和各测试点的特定约束条件合并后的列表

## 使用指南

### 选择合适的索引库

| 需求 | 索引库 | 使用场景
|------|--------|
| `cmd_ke` | 命令参考手册 | 命令语法、参数说明、使用指导 |                                                                                 
| `press_config_des` | 配置步骤库 | 业务配置步骤、功能描述 |                                                                           
| `v9_press_example` | 组网配置库 | 配置示例、网络设计案例 |                                                                     
| `design_ke` | 测试设计经验库 | 测试点设计示例、最佳实践 |

### 使用具体的关键词

**好的查询：**
- ✅ "display ospf peer" - 具体命令
- ✅ "OSPF邻居配置" - 具体功能
- ✅ "ARP Keepalive使能" - 技术术语

**效果较差的查询：**
- ❌ "配置" - 太模糊
- ❌ "路由" - 太宽泛

## 测试用例集成

### 直接使用配置步骤生成测试步骤

```python
# 从 press_config_des 获取的配置步骤可直接转换
result = search_h3c_documentation("ARP固化", index_type="press_config_des")

config_steps = result["results"][0]["steps"]

# 转换为测试用例步骤
test_steps = []
for step in config_steps:
    test_steps.append({
        "step": step["step_number"],
        "action": step["action"],
        "command": step["command"],
        "verify": f"检查{step['action'][:-1]}"  # 去掉句号
    })
```

## 命令行选项

```bash
python -m skills.search_h3c_press.scripts.search_h3c \
    --index <INDEX> \              # 索引库 (auto/cmd_ke/press_config_des/v9_press_example/design_ke)
    --description <QUERY> \        # 搜索关键词
    [--format json] \             # 输出格式（默认：json）
    [--output <FILE>]              # 输出文件（JSON格式）
```

## 故障排除

### 未找到结果
1. 尝试不同的索引库
2. 使用更标准的的技术术语,符合RFC文档、技术白皮书中使用的术语
3. 检查拼写错误

### 相关度不高
1. 使用命令名称或功能名称
2. 包含技术关键词（RFC、协议名等）
3. 在不同索引库中尝试

## 下一步

- **详细字段说明：** [INDEX_FORMATS.md](INDEX_FORMATS.md)
- **高级功能：** [REFERENCE.md](REFERENCE.md)（批量搜索、缓存、集成示例）
- **内容解析：** [PARSING.md](PARSING.md)
- **示例代码：** `scripts/examples/`

## 相关工具

### EMF 图片转 PNG（可选）

如果需要查看 press 文档中的拓扑图片，需要将 EMF/WMF 格式转换为 PNG：

```bash
# 预览模式
python ../scripts/utils/fix_image_paths.py --preview --press-root /home/h16540/project/press

# 执行转换
python ../scripts/utils/fix_image_paths.py --convert --press-root /home/h16540/project/press

```

**注意**：此步骤为可选，不影响搜索功能的核心使用。
