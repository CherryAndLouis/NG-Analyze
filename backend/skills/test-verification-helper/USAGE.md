# 测试验证辅助Skill - 使用示例

## 快速开始

### 方式1：Python代码调用

```python
from test_verification_helper import get_verification_guidance

# 获取路由领域"验证路由消失"的指导
guidance = get_verification_guidance("routing", "验证路由消失")

# 将guidance插入到测试用例生成的prompt中
prompt = f"""
请编写测试步骤的预期结果。

{guidance}

现在，请基于上述指导，编写"在DUT1删除缺省路由发布配置后，验证DUT2路由表中缺省路由消失"的预期结果。
"""
```

### 方式2：在prompt中直接引用

```python
from test_verification_helper import get_verification_info

# 获取验证信息
info = get_verification_info(domain="routing", verification_type="disappearance")

# 提取关键信息
commands = info['commands']  # ['display ip routing-table [ip-address]']
examples = info['examples']  # Few-Shot示例列表

# 构建prompt
prompt = f"""
编写验证步骤时，请参考以下信息：

推荐命令：
{chr(10).join(f'- {cmd}' for cmd in commands)}

参考示例：
{chr(10).join(f'{i+1}. {ex["scenario"]}: {ex["expected"]}' for i, ex in enumerate(examples))}
"""
```

## 支持的领域

| 领域 | 说明 | 验证类型 |
|------|------|---------|
| `routing` | 路由协议（OSPF/IS-IS/BGP） | existence, disappearance, state, attribute |
| `l2_switch` | 二层交换（VLAN/MAC/STP） | existence, disappearance, state, attribute |
| `security` | 安全（ACL/包过滤） | existence, disappearance, state, attribute |
| `mpls` | MPLS（TE Policy/隧道） | existence, disappearance, state, attribute |

## 验证类型说明

- **existence**: 验证对象存在/创建成功
- **disappearance**: 验证对象消失/删除成功
- **state**: 验证状态属性（如邻居状态、隧道状态）
- **attribute**: 验证数值属性（如优先级、Tag值）

## 典型使用场景

### 场景1：生成路由消失的验证步骤

```python
guidance = get_verification_guidance("routing", "DUT2路由表中缺省路由消失")

# guidance内容：
"""
## 验证指导（routing领域 - disappearance）

### 推荐验证命令
- display ip routing-table [ip-address]
- display ipv6 routing-table [ipv6-address]

### 输出格式说明
路由表输出，不包含指定的路由条目

### 字段说明
- **Destination**: 目标网络

### 验证示例

#### 示例1: 验证IPv4缺省路由撤销
**动作**: 在DUT2上查看路由表。命令：display ip routing-table 0.0.0.0
**预期**: 输出中不包含0.0.0.0/0（表示缺省路由已撤销）
**注意**: 不要检查Summary count: 0，因为可能有其他IS-IS路由存在, 只检查不包含目标路由即可
"""
```

### 场景2：生成VLAN创建的验证步骤

```python
guidance = get_verification_guidance("l2_switch", "验证VLAN 10创建成功")

# 返回VLAN相关的命令和示例
```

### 场景3：生成邻居状态验证

```python
guidance = get_verification_guidance("routing", "验证IS-IS邻居状态为Up")

# 返回IS-IS邻居验证的命令（display isis peer）和字段格式（State: Up）
```

## 注意事项

1. **命令格式必须准确**
   - 所有命令都基于cmd_ke数据库验证
   - 字段名称大小写必须匹配（如State: Up不是state: up）

2. **验证逻辑要简化**
   - 路由消失：只检查not_expect，不要检查Summary count
   - 配置验证：只检查关键配置，不检查默认参数

3. **使用Few-Shot示例**
   - 每个领域包含2-3个高质量示例
   - 示例基于cmd_ke验证和最佳实践

## 更新知识库

### 添加新领域

编辑 `verification_knowledge.json`：

```json
{
  "新领域名称": {
    "existence": {
      "commands": ["命令1", "命令2"],
      "output_format": "输出格式说明",
      "field_names": {"字段": "说明"},
      "examples": [
        {
          "scenario": "场景描述",
          "action": "操作步骤",
          "expected": "预期结果",
          "warnings": ["注意事项"]
        }
      ],
      "common_errors": []
    }
  }
}
```

### 验证知识库

```bash
cd /home/h16540/.claude/skills/test-verification-helper/script
python3 validate_knowledge.py
```

## 技术支持

如有问题，请联系：
- 查看SKILL.md了解功能概述
- 运行validate_knowledge.py检查知识库完整性
- 查看verification_knowledge.json了解支持的所有领域和命令
