---
tags: [test-automation, testmaster, complete-parameters]
keywords: [46_GetDHCPAddress, TestMaster, 完整参数]
priority: high
module: testmaster.CSTMPort
category: 完整参数文档
source: 测试仪源文档
---

# 46_GetDHCPAddress 完整参数文档

## API速查表

| 类名 | 方法名 | 功能描述 | 返回值 |
| :--- | :--- | :--- | :--- |
| `CSTMPort` | `46_GetDHCPAddress` | 请求动态分配IP地址 | 成功返回True,失败返回False |

## 参数完整列表

### 参数统计
- **参数总数**: 4
- **文档来源**: 46_GetDHCPAddress.html
- **作者**: zhouyuanhui 24755

### 参数详情表

| 参数名 | 类型 | 必选/可选 | 说明 | 默认值 |
|  |:---|:---:|:---|:---|
| Count | int | ✅ 必选 | 请求动态分配地址的流的个数 | 未指定 |
| SrcMac | str | ✅ 必选 | 源mac | 未指定 |
| GateWay | str | ✅ 必选 | 网关 | 未指定 |
| sId | str | ✅ 必选 | 为了和SMB兼容，添加sId参数, 此参数没用 | 未指定 |

## 参数详细说明

### 1. Count

**类型**: `int`

**说明**: 请求动态分配地址的流的个数

**默认值**: `未指定`

---

### 2. SrcMac

**类型**: `str`

**说明**: 源mac

**默认值**: `未指定`

---

### 3. GateWay

**类型**: `str`

**说明**: 网关

**默认值**: `未指定`

---

### 4. sId

**类型**: `str`

**说明**: 为了和SMB兼容，添加sId参数, 此参数没用

**默认值**: `未指定`

---

## Python示例

```python
args = {"SrcMac":"0000-0000-0001", "GateWay":"192.85.0.1", "Count":1}
SMB_PORT1.GetDHCPAddress(**args)
```

## 使用说明

### 参数传递方式
1. **字典方式**（推荐）:
```python
args = {
    "参数名1": 值1,
    "参数名2": 值2,
}
result = obj.46_GetDHCPAddress(**args)
```

2. **直接传参方式**:
```python
result = obj.46_GetDHCPAddress(参数名1=值1, 参数名2=值2)
```

### 注意事项
1. 请根据实际需求选择必选参数
2. 可选参数如不指定，将使用默认值
3. 参数类型必须匹配，否则可能导致错误
4. 建议使用字典方式传参，便于代码维护

## 文档信息
- **源文档**: 46_GetDHCPAddress.html
- **生成时间**: 2026-04-25 12:21:23
- **参数完整性**: ✅ 完整（4个参数）
