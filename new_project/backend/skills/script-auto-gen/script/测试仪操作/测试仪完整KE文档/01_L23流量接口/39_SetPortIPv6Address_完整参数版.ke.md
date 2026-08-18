---
tags: [test-automation, testmaster, complete-parameters]
keywords: [39_SetPortIPv6Address, TestMaster, 完整参数]
priority: high
module: testmaster.CSTMPort
category: 完整参数文档
source: 测试仪源文档
---

# 39_SetPortIPv6Address 完整参数文档

## API速查表

| 类名 | 方法名 | 功能描述 | 返回值 |
| :--- | :--- | :--- | :--- |
| `CSTMPort` | `39_SetPortIPv6Address` | 指定端口的MAC地址和IPv6地址,使得端口可以自动响应NA生成ND表项 | 成功返回True,失败返回False |

## 参数完整列表

### 参数统计
- **参数总数**: 5
- **文档来源**: 39_SetPortIPv6Address.html
- **作者**: zhouyuanhui 24755

### 参数详情表

| 参数名 | 类型 | 必选/可选 | 说明 | 默认值 |
|  |:---|:---:|:---|:---|
| MacAddress | str | ✅ 必选 | 端口MAC地址 | 未指定 |
| Ipv6Address | str | ✅ 必选 | 端口的IPv6地址 | 未指定 |
| PrefixLen | int | ✅ 必选 | 前缀长度 | 未指定 |
| GateWay | str | ✅ 必选 | 网关地址 | 未指定 |
| ReplyAllArp | int | ⚪ 可选 | 是否响应所有ARP请求,默认为0 | 0 |

## 参数详细说明

### 1. MacAddress

**类型**: `str`

**说明**: 端口MAC地址

**默认值**: `未指定`

---

### 2. Ipv6Address

**类型**: `str`

**说明**: 端口的IPv6地址

**默认值**: `未指定`

---

### 3. PrefixLen

**类型**: `int`

**说明**: 前缀长度

**默认值**: `未指定`

---

### 4. GateWay

**类型**: `str`

**说明**: 网关地址

**默认值**: `未指定`

---

### 5. ReplyAllArp

**类型**: `int`

**说明**: 是否响应所有ARP请求,默认为0

**默认值**: `0`

---

## Python示例

```python
SMB_PORT1.SetPortIPv6Address(MacAddress="0000-0000-0001",Ipv6Address="2001::1",PrefixLen=64,GateWay="2001::2")
```

## 使用说明

### 参数传递方式
1. **字典方式**（推荐）:
```python
args = {
    "参数名1": 值1,
    "参数名2": 值2,
}
result = obj.39_SetPortIPv6Address(**args)
```

2. **直接传参方式**:
```python
result = obj.39_SetPortIPv6Address(参数名1=值1, 参数名2=值2)
```

### 注意事项
1. 请根据实际需求选择必选参数
2. 可选参数如不指定，将使用默认值
3. 参数类型必须匹配，否则可能导致错误
4. 建议使用字典方式传参，便于代码维护

## 文档信息
- **源文档**: 39_SetPortIPv6Address.html
- **生成时间**: 2026-04-25 12:21:23
- **参数完整性**: ✅ 完整（5个参数）
