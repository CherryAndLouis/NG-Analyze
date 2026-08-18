# test-verification-helper

**测试验证辅助Skill** - 为测试用例生成提供准确的验证命令、输出格式和示例。

## 功能说明

本Skill用于在生成测试用例时，根据**网络领域**和**验证类型**，返回：
- ✅ 正确的H3C设备验证命令（基于cmd_ke验证）
- ✅ 设备输出格式说明（字段名称、大小写）
- ✅ 高质量Few-Shot示例
- ✅ 常见错误及修正建议

## 使用场景

当需要编写测试步骤的**预期结果（expected）**时，调用本Skill获取验证指导。

## 调用方式

### 方式1：通过Python函数调用（推荐）

```python
from test_verification_helper import get_verification_info

# 获取路由领域的"消失性验证"信息
info = get_verification_info(
    domain="routing",
    verification_type="disappearance"
)

# 返回结果包含：
# - commands: 验证命令列表
# - output_format: 输出格式说明
# - examples: Few-Shot示例
# - warnings: 注意事项
```

### 方式2：通过Skill Tool调用

在Claude Code中使用Skill tool调用：
```
Use skill: test-verification-helper
Arguments: domain=routing, verification_type=disappearance
```

## 支持的领域和验证类型

### 领域（domain）
- `routing` - 路由协议（OSPF、IS-IS、BGP等）
- `l2_switch` - 二层交换（VLAN、MAC地址、STP）
- `security` - 安全（ACL、包过滤、防火墙）
- `mpls` - MPLS（TE Policy、隧道）
- `wan` - 广域网（PPP、HDLC）
- `ip_service` - IP服务（DHCP、NAT）

### 验证类型（verification_type）
- `existence` - 验证对象存在/创建成功
- `disappearance` - 验证对象消失/删除成功
- `state` - 验证状态属性
- `attribute` - 验证数值属性

## 数据来源

所有验证命令和输出格式均基于：
- ✅ H3C设备cmd_ke数据库验证
- ✅ 真实设备输出格式
- ✅ 历史测试用例最佳实践

## 维护说明

### 更新知识库
编辑 `script/verification_knowledge.json` 文件。

### 添加新领域
在JSON中添加新的领域section，包含该领域的：
- 验证命令
- 输出字段
- Few-Shot示例
- 常见错误

### 验证正确性
运行 `script/validate_knowledge.py` 检查JSON格式和完整性。

## 版本历史

- v1.0 (2026-04-03) - 初始版本
  - 支持4个核心领域：routing、l2_switch、security、mpls
  - 包含12个Few-Shot示例
  - 基于cmd_ke验证所有命令
