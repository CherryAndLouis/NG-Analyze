---
tags: [test-automation, testmaster, complete-parameters]
keywords: [19_GetDHCPHostInfo, TestMaster, 完整参数]
priority: high
module: testmaster.CSTMPort
category: 完整参数文档
source: 测试仪源文档
---

# 19_GetDHCPHostInfo 完整参数文档

## API速查表

| 类名 | 方法名 | 功能描述 | 返回值 |
| :--- | :--- | :--- | :--- |
| `CSTMPort` | `19_GetDHCPHostInfo` | 获取动态分配IP地址(等dhcp协议完善后验证) | 成功返回获取的结果，失败返回False |

## 参数完整列表

### 参数统计
- **参数总数**: 4
- **文档来源**: 19_GetDHCPHostInfo.html
- **作者**: zhouyuanhui 24755

### 参数详情表

| 参数名 | 类型 | 必选/可选 | 说明 | 默认值 |
|  |:---|:---:|:---|:---|
| sId | str | ⚪ 可选 | device的ID，从1开始 | 1 |
| hostIP | str | ⚪ 可选 | 指定流获取到的动态IP地址 | 未指定 |
| dhcpState | str | ⚪ 可选 | 指定流的DHCP状态 | 未指定 |
| hostMac | str | ⚪ 可选 | 指定流的MAC地址 | 未指定 |

## 参数详细说明

### 1. sId

**类型**: `str`

**说明**: device的ID，从1开始

**默认值**: `1`

---

### 2. hostIP

**类型**: `str`

**说明**: 指定流获取到的动态IP地址

**默认值**: `未指定`

---

### 3. dhcpState

**类型**: `str`

**说明**: 指定流的DHCP状态

**默认值**: `未指定`

---

### 4. hostMac

**类型**: `str`

**说明**: 指定流的MAC地址

**默认值**: `未指定`

---

## Python示例

```python
SMB_PORT1.GetDHCPHostInfo(sId=100,"dhcpState")
```

## 使用说明

### 参数传递方式
1. **字典方式**（推荐）:
```python
args = {
    "参数名1": 值1,
    "参数名2": 值2,
}
result = obj.19_GetDHCPHostInfo(**args)
```

2. **直接传参方式**:
```python
result = obj.19_GetDHCPHostInfo(参数名1=值1, 参数名2=值2)
```

### 注意事项
1. 请根据实际需求选择必选参数
2. 可选参数如不指定，将使用默认值
3. 参数类型必须匹配，否则可能导致错误
4. 建议使用字典方式传参，便于代码维护

## 文档信息
- **源文档**: 19_GetDHCPHostInfo.html
- **生成时间**: 2026-04-25 12:21:23
- **参数完整性**: ✅ 完整（4个参数）
- **修复说明**: 修正了sId的必选/可选标记（从 ✅ 必选改为 ⚪ 可选）并补充了默认值（1），修正了hostIP、dhcpState、hostMac的必选/可选标记（从 ✅ 必选改为 ⚪ 可选）
