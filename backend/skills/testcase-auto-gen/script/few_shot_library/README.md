# Few-shot示例库

## 概述

本示例库包含15个高质量的测试用例示例，覆盖H3C网络设备的主要功能领域。每个示例都基于test_json_all中的真实模块，遵循简洁实用的设计原则。

## 目录结构

```
few_shot_library/
├── README.md                           # 本文档
├── 路由协议/
│   └── example_01_isis_default_route.json
├── Segment_Routing/
├── VXLAN_EVPN/
├── 接入控制/
├── 链路聚合/
│   └── example_01_link_agg_static.json
├── NAT/
├── 访问控制/
├── 会话管理/
├── IP安全/
├── IP服务/
│   └── example_01_dhcp_server.json
├── 接口管理/
├── QoS/
├── 转发/
├── 链路协议/
└── 安全基础设施/
```

## 使用方法

### 1. 查找示例

根据模块功能描述，使用智能分类器找到对应的领域：

```python
from domain_classifier import DomainClassifier

classifier = DomainClassifier('domain_features.yaml')
top_domains = classifier.classify(
    module_description="配置BGP邻居",
    module_commands=["bgp 100", "peer 10.1.1.2 as-number 200"]
)

# top_domains = [('路由协议', 0.95), ('Segment_Routing', 0.30), ...]
best_domain = top_domains[0][0]
```

### 2. 加载示例

加载该领域的Few-shot示例：

```python
import json

example_file = f"few_shot_library/{best_domain}/example_01_xxx.json"
with open(example_file, 'r', encoding='utf-8') as f:
    example = json.load(f)

# example包含：
# - domain: 领域名称
# - test_case_template: 测试用例模板
#   - steps: 5步结构
#   - verification_dimensions: 验证维度
#   - parameter_iteration: 参数遍历
#   - combined_operations: 组合操作
#   - base_config_principles: 最小化配置原则
```

### 3. 应用示例

在生成测试用例时，参考示例中的：

- **5步结构**：步骤1-5的标准格式
- **验证点设计**：control_plane、data_plane、management_plane三个维度
- **参数遍历**：最小值、最大值、边界值
- **组合操作**：接口震荡、进程重启、路由震荡
- **base_config原则**：只包含必需配置，避免冗余

## 示例设计原则

### 1. 简洁实用

- 只保留核心信息，去掉冗余描述
- 每个验证点给出具体命令和预期输出
- 避免过度详细的说明文字

### 2. 基于真实资料

- 所有示例来自test_json_all中的真实模块
- 命令和输出格式符合H3C设备实际
- 测试场景真实可行

### 3. 5步结构统一

所有示例遵循相同的5步结构：

```
步骤1：功能下发 + 多维度验证
步骤2：参数修改（最大值/最小值/边界值）+ 多维度验证
步骤3：配置删除 + 验证功能消失
步骤4：配置恢复 + 验证功能恢复
步骤5：组合操作（接口震荡/reset/进程重启）+ 验证功能稳定性
```

### 4. base_config最小化

每个示例都明确说明base_config的最小化原则：

```yaml
base_config_principles:
  - 只包含该功能必需的配置项
  - 避免包含其他协议/功能

  示例:
    BGP测试: 只包含 bgp process + neighbor配置
          不包含: IS-IS、OSPF、路由策略(除非测试路由策略)
```

## 扩展指南

### 添加新示例

如果要为新模块添加Few-shot示例：

1. 确定模块所属领域（参考domain_features.yaml）
2. 从test_json_all中找到对应的JSON文件
3. 参考现有示例的格式创建新示例
4. 保存到对应领域的目录中

### 示例模板

```json
{
  "domain": "领域名称",
  "source_module": "来源模块路径",
  "example_name": "示例名称",
  "description": "示例功能描述",
  "reference": "参考文档路径",

  "test_case_template": {
    "id": "TC_XXX_001",
    "L6_name": ["L6规格名称"],
    "description": "测试用例描述",
    "from_input": "来自输入的需求",

    "test_background": {
      "topology": {...},
      "interface_connectivity": [...],
      "base_config": {
        // 只包含该功能必需的配置
      }
    },

    "steps": [
      {
        "action": "步骤1【功能下发】: 具体命令",
        "expected": "【步骤1验证】具体验证命令和预期输出"
      },
      // ... 步骤2-5
    ],

    "verification_dimensions": {...},
    "parameter_iteration": {...},
    "combined_operations": [...],
    "base_config_principles": [...]
  }
}
```

## 注意事项

1. **不要修改现有示例**：所有示例都经过验证，不要随意修改
2. **遵循格式**：新添加的示例必须遵循相同的JSON结构
3. **准确性优先**：确保命令、参数、输出都符合H3C设备实际
4. **保持简洁**：避免添加不必要的说明和注释
5. **功能验证为主**：验证的是功能行为，不是配置检查

## 版本历史

- v1.0 (2025-04-12): 初始版本，包含15个示例
