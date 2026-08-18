# H3C文档索引库格式说明

本文档详细说明各索引库的返回格式、字段含义和使用方法。

---

## 通用响应格式

所有索引库都返回统一的响应结构：

```json
{
  "success": true,
  "index": "cmd_ke",
  "index_name": "命令手册库",
  "query": "display arp",
  "count": 5,
  "results": [...]
}
```

### 通用字段说明

| 字段 | 类型 | 说明 |
|------|------|------|
| `success` | boolean | 搜索是否成功 |
| `index` | string | 索引库名称 |
| `index_name` | string | 索引库中文名称 |
| `query` | string | 搜索关键词 |
| `count` | integer | 返回结果数量 |
| `results` | array | 搜索结果数组 |

---

## v9_press_example - 组网配置库

### 概述

配置手册中常见组网配置示例和功能说明。

### 返回格式

```json
{
  "success": true,
  "index": "v9_press_example",
  "index_name": "组网配置库",
  "query": "arp",
  "count": 5,
  "results": [
    {
      "section_title": "配置源MAC地址固定的ARP攻击检测功能",
      "network_requirements": "某局域网内客户端通过网关与外部网络通信...",
      "config_steps": [
        {
          "device": "Device",
          "command": "system-view\narp source-mac filter",
          "comment": "开启源MAC固定ARP攻击检测功能，并选择过滤模式。"
        }
      ],
      "verification": "完成上述配置后...",
      "topology": {
        "has_topology": true,
        "description": "源MAC地址固定的ARP攻击检测功能配置组网图"
      },
      "raw_content": "#### 组网需求\n..."
    }
  ]
}
```

### 字段说明

| 字段 | 类型 | 说明 |
|------|------|------|
| `section_title` | string | 配置示例的标题 |
| `network_requirements` | string | 网络需求描述 |
| `config_steps` | array | 配置步骤数组 |
| `config_steps[].device` | string | 设备名称 |
| `config_steps[].command` | string | 配置命令 |
| `config_steps[].comment` | string | 步骤说明 |
| `verification` | string | 验证配置的方法 |
| `topology` | object | 拓扑信息 |
| `topology.has_topology` | boolean | 是否有拓扑图 |
| `topology.description` | string | 拓扑图描述 |
| `raw_content` | string | 原始内容 |

### 使用场景

- 查询组网配置示例
- 了解功能配置步骤
- 获取配置命令示例
- 理解功能设计思路

---

## press_config_des - 配置步骤库

### 概述

配置手册中业务配置步骤和功能描述。

### 返回格式

```json
{
  "success": true,
  "index": "press_config_des",
  "index_name": "配置步骤库",
  "query": "ARP固化功能",
  "count": 5,
  "results": [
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
          "default_info": "",
          "note": ""
        }
      ],
      "total_steps": 2,
      "required_steps": 2,
      "optional_steps": 0,
      "has_notes": false,
      "raw_content": "(1) 进入系统视图。\n**system-view**..."
    }
  ]
}
```

### 字段说明

| 字段 | 类型 | 说明 |
|------|------|------|
| `title` | string | 完整的配置标题（路径） |
| `category` | string | 功能分类 |
| `subcategory` | string | 功能子分类 |
| `function` | string | 具体功能名称 |
| `steps` | array | 配置步骤数组 |
| `steps[].step_number` | integer | 步骤编号 |
| `steps[].action` | string | 步骤描述 |
| `steps[].command` | string | 执行命令 |
| `steps[].is_optional` | boolean | 是否为可选步骤 |
| `steps[].has_default` | boolean | 是否有缺省值 |
| `steps[].default_info` | string | 缺省值说明 |
| `steps[].note` | string | 注意事项 |
| `total_steps` | integer | 总步骤数 |
| `required_steps` | integer | 必需步骤数 |
| `optional_steps` | integer | 可选步骤数 |
| `has_notes` | boolean | 是否包含注意事项 |
| `raw_content` | string | 原始内容 |

### 使用场景

- 查询配置流程
- 了解配置顺序
- 获取配置要点
- 理解业务功能

---

## cmd_ke - 命令手册库

### 概述

H3C设备CLI命令、参数说明和回显信息解释。

### 返回格式

```json
{
  "success": true,
  "index": "cmd_ke",
  "index_name": "命令手册库",
  "query": "display arp",
  "count": 5,
  "results": [
    {
      "section_title": "ARP配置命令",
      "module": "ARP",
      "cmd": "display arp",
      "view": "任意视图",
      "usage_notes": "使用本命令可以查看静态、动态ARP表项的具体内容...",
      "examples": "\\# 显示所有ARP表项的信息。\n\\<Sysname\\> display arp...",
      "related_commands": [
        "arp** **static",
        "reset** **arp"
      ],
      "parameters": [
        {
          "name": "all",
          "description": "显示所有ARP表项..."
        }
      ],
      "variant_analysis": {
        "has_variants": false,
        "total_variants": 1,
        "variants": [
          {
            "variant_name": "display",
            "syntax": "display ipv6 routing-table [ all-vpn-instance |\nvpn-instance *vpn-instance-name* ] [ verbose ]\ndisplay ipv6 routing-table all-routes",
            "converted_syntax": "...",
            "combination_info": {
              "has_parameters": true,
              "combination_count": 6,
              "combinations": [...],
              "parse_status": "success",
              "available_parameters": [...]
            }
          }
        ]
      },
      "raw_content": "**display arp**命令用来显示ARP表项..."
    }
  ]
}
```

### 字段说明

| 字段 | 类型 | 说明 |
|------|------|------|
| `section_title` | string | 命令所属的章节标题 |
| `module` | string | 所属模块名称 |
| `cmd` | string | 完整命令语法 |
| `view` | string | 执行视图 |
| `usage_notes` | string | 使用指导 |
| `examples` | string | 配置示例 |
| `related_commands` | array | 相关命令列表 |
| `parameters` | array | 参数列表（来自文档参数章节，包含参数名称和说明） |
| `parameters[].name` | string | 参数名称 |
| `parameters[].description` | string | 参数说明 |
| `display_info_table` | array | display命令显示信息描述表（仅display类命令） |
| `display_info_table[].field` | string | 显示字段名称 |
| `display_info_table[].description` | string | 显示字段说明 |
| `variant_analysis` | object | 命令变体分析 |
| `variant_analysis.has_variants` | boolean | 是否有多个变体 |
| `variant_analysis.total_variants` | integer | 变体总数 |
| `variant_analysis.variants` | array | 变体列表 |
| `variant_analysis.variants[].variant_name` | string | 变体名称 |
| `variant_analysis.variants[].syntax` | string | 变体语法（多行命令用换行符分隔） |
| `variant_analysis.variants[].converted_syntax` | string | 转换后的语法 |
| `variant_analysis.variants[].combination_info` | object | 组合信息（包含available_parameters详细参数） |
| `variant_analysis.variants[].combination_info.available_parameters` | array | 该变种命令解析出的可用参数详情（含类型、取值范围等） |
| `variant_analysis.variants[].combination_info.available_parameters[].name` | string | 参数名称 |
| `variant_analysis.variants[].combination_info.available_parameters[].type` | string | 参数类型（如STRING、KEYWORD、NUMBER等） |
| `variant_analysis.variants[].combination_info.available_parameters[].min` | number/null | 最小值 |
| `variant_analysis.variants[].combination_info.available_parameters[].max` | number/null | 最大值 |
| `variant_analysis.variants[].combination_info.available_parameters[].description` | string | 参数说明 |
| `raw_content` | string | 原始内容 |

### 命令变体说明

当【命令】部分包含多个独立的命令语法时，`variant_analysis.variants` 数组会包含多个变体，每个变体的 `syntax` 字段用换行符分隔不同的命令：

```json
{
  "variant_name": "变体1: display",
  "syntax": "display ipv6 routing-table [ all-vpn-instance | vpn-instance *vpn-instance-name* ] [ verbose ]\ndisplay ipv6 routing-table all-routes"
}
```

这表示有两个独立命令：
1. `display ipv6 routing-table [ all-vpn-instance | vpn-instance *vpn-instance-name* ] [ verbose ]`
2. `display ipv6 routing-table all-routes`

### 使用场景

- 查询命令完整语法
- 了解参数含义和取值范围
- 理解回显信息
- 验证命令正确性
- 生成测试验证命令
- 识别命令变体

---

## design_ke - 设计文档库

### 概述

测试点设计示例和测试设计文档。

### 返回格式

```json
{
  "success": true,
  "index": "design_ke",
  "index_name": "设计文档库",
  "query": "srv6 locator",
  "count": 10,
  "results": [
    {
      "title": "segrt locator路由发布查询KE locator 路由发布查询基础 locator发布lsdb查询详情",
      "feature_name": "locator路由发布查询",
      "author": "",
      "test_points_count": 2,
      "test_points": [
        {
          "point_number": "2.1",
          "title": "locator 路由发布查询基础",
          "description": "locator路由查询基础指查询locator路由情况...",
          "topology": {
            "devices": ["DUT1", "DUT2"],
            "ports": ["DUT1[PORT1]", "DUT2[PORT1]"],
            "links": ["DUT1.PORT1 to DUT2.PORT1"]
          },
          "script_snippets": [
            {
              "type": "python",
              "content": "#DUT1和DUT2建立3个ISIS PEER..."
            }
          ],
          "constraints": [
            {
              "section": "2.1.3",
              "constraints": [
                "上述仅为脚本片段，实际生成时需要考虑前置条件topox和conftest，脚本强依赖前置条件"
              ]
            }
          ]
        }
      ],
      "raw_content": "# locator路由发布查询功能测试分析\n..."
    }
  ]
}
```

### 字段说明

| 字段 | 类型 | 说明 |
|------|------|------|
| `title` | string | 设计文档标题 |
| `feature_name` | string | 功能名称 |
| `author` | string | KE作者 |
| `test_points_count` | integer | 测试点数量 |
| `test_points` | array | 测试点列表 |
| `test_points[].point_number` | string | 测试点编号 |
| `test_points[].title` | string | 测试点标题 |
| `test_points[].description` | string | 测试点描述 |
| `test_points[].topology` | object | 测试拓扑 |
| `test_points[].topology.devices` | array | 设备列表 |
| `test_points[].topology.ports` | array | 端口列表 |
| `test_points[].topology.links` | array | 连接关系 |
| `test_points[].script_snippets` | array | 脚本片段 |
| `test_points[].script_snippets[].type` | string | 脚本类型 |
| `test_points[].script_snippets[].content` | string | 脚本内容 |
| `test_points[].constraints` | array | 约束条件 |
| `test_points[].constraints[].section` | string | 约束章节 |
| `test_points[].constraints[].constraints` | array | 约束条件列表 |
| `raw_content` | string | 原始内容 |

### 使用场景

- 查询测试点设计方法
- 参考测试用例设计
- 了解测试覆盖范围
- 学习测试设计思路
- 获取测试脚本片段

---

## 通用特性

### 混合搜索策略

所有知识库都采用混合搜索：
- **关键字匹配**: 精确匹配搜索词
- **向量相似度**: 语义相似度匹配
- **权重分配**: 关键字 50% + 向量 50%

### 结果排序

返回结果按相关性评分降序排列：
```python
[
  {"score": 0.95, ...},  # 高相关（推荐使用）
  {"score": 0.82, ...},  # 中等相关（可参考）
  {"score": 0.65, ...}   # 低相关（需判断）
]
```

### 相关性评分建议

| 评分范围 | 建议 | 说明 |
|---------|------|------|
| 0.9-1.0 | 优先使用 | 高度相关 |
| 0.7-0.9 | 可以使用 | 中等相关 |
| 0.5-0.7 | 谨慎使用 | 低相关 |
| <0.5 | 不推荐 | 不相关 |

---

## 错误处理

### 常见错误

| 错误信息 | 原因 | 解决方案 |
|---------|------|----------|
| `索引不存在` | 知识库名称错误 | 使用正确的知识库名称 |
| `ES连接失败` | Elasticsearch服务不可用 | 检查ES服务状态 |
| `无搜索结果` | 关键词不匹配 | 尝试更换关键词 |

### 错误示例

```json
{
  "success": false,
  "index": "invalid_index",
  "error": "索引库不存在，支持的索引库: v9_press_example, cmd_ke, press_config_des, design_ke"
}
```

---

## 使用示例

### 命令行使用

```bash
# 查询命令
python scripts/search_h3c.py \
    --index cmd_ke \
    --description "display ospf peer"

# 查询配置步骤
python scripts/search_h3c.py \
    --index press_config_des \
    --description "ARP固化"

# 查询组网示例
python scripts/search_h3c.py \
    --index v9_press_example \
    --description "OSPF组网"

# 查询设计文档
python scripts/search_h3c.py \
    --index design_ke \
    --description "locator路由"
```

### Python API 使用

```python
from scripts.search_h3c import search_h3c

# 查询命令
result = search_h3c("cmd_ke", "display ospf peer")

# 查询配置步骤
result = search_h3c("press_config_des", "ARP固化")

# 查询组网示例
result = search_h3c("v9_press_example", "OSPF组网")

# 查询设计文档
result = search_h3c("design_ke", "locator路由")

# 检查结果
if result["success"]:
    for item in result["results"]:
        print(f"标题: {item.get('section_title', item.get('title'))}")
        print(f"结果数: {result['count']}")
```

---

## 相关文档

- [SKILL.md](SKILL.md) - 技能主文档
- [REFERENCE.md](REFERENCE.md) - 高级功能参考
- [PARSING.md](PARSING.md) - 内容解析方法
- [EXAMPLES.md](examples/EXAMPLES.md) - 使用示例
- [SETUP.md](../../SETUP.md) - 项目设置指南