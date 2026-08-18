---
tags: [test-automation, testmaster, complete-parameters]
keywords: [39_SetEthIIPkt, TestMaster, 完整参数]
priority: high
module: testmaster.CSTMPort
category: 完整参数文档
source: 测试仪源文档
---

# 39_SetEthIIPkt 完整参数文档

## API速查表

| 类名 | 方法名 | 功能描述 | 返回值 |
| :--- | :--- | :--- | :--- |
| `CSTMPort` | `39_SetEthIIPkt` | 创建普通的ETHERNET-II以太帧 | 成功返回True,失败返回False |

## 参数完整列表

### 参数统计
- **参数总数**: 12
- **文档来源**: 39_SetEthIIPkt.html
- **作者**: zhouyuanhui 24755

### 参数详情表

| 参数名 | 类型 | 必选/可选 | 说明 | 默认值 |
|  |:---|:---:|:---|:---|
| PacketLen | int | ✅ 必选 | 以太帧长(不含CRC) | 未指定 |
| DesMac | str | ✅ 必选 | 目的MAC(格式为H.H.H) | 未指定 |
| SrcMac | str | ✅ 必选 | 源MAC(格式为H.H.H) | 未指定 |
| DesIp | str | ✅ 必选 | 目的IP(格式为X.X.X.X) | 未指定 |
| SrcIp | str | ✅ 必选 | 源IP(格式为X.X.X.X) | 未指定 |
| TTL | int | ⚪ 可选 | IP报文存活周期(缺省为64) | 64 |
| EncapType | str | ⚪ 可选 | 封装类型， EET_II \| EET_802_2 \| EET_802_3 \| EET_SNAP，默认EET_II | EET_II |
| VlanID | str | ⚪ 可选 | vlan值，默认为0 | 0 |
| Priority | str | ⚪ 可选 | 优先级，默认值为0，当这个值不为0时必须指定vlan值 | 0 |
| Tos | str | ✅ 必选 | 服务类型 | 未指定 |
| Data | str | ✅ 必选 | 数据段 | 未指定 |
| Protocol | int | ✅ 必选 | 协议类型 | 未指定 |

## 参数详细说明

### 1. PacketLen

**类型**: `int`

**说明**: 以太帧长(不含CRC)

**默认值**: `未指定`

---

### 2. DesMac

**类型**: `str`

**说明**: 目的MAC(格式为H.H.H)

**默认值**: `未指定`

---

### 3. SrcMac

**类型**: `str`

**说明**: 源MAC(格式为H.H.H)

**默认值**: `未指定`

---

### 4. DesIp

**类型**: `str`

**说明**: 目的IP(格式为X.X.X.X)

**默认值**: `未指定`

---

### 5. SrcIp

**类型**: `str`

**说明**: 源IP(格式为X.X.X.X)

**默认值**: `未指定`

---

### 6. TTL

**类型**: `int`

**说明**: IP报文存活周期(缺省为64)

**默认值**: `未指定`

---

### 7. EncapType

**类型**: `str`

**说明**: 封装类型， EET_II | EET_802_2 | EET_802_3 | EET_SNAP，默认EET_II

**默认值**: `EET_II`

---

### 8. VlanID

**类型**: `str`

**说明**: vlan值，默认为0

**默认值**: `0`

---

### 9. Priority

**类型**: `str`

**说明**: 优先级，默认值为0，当这个值不为0时必须指定vlan值

**默认值**: `0`

---

### 10. Tos

**类型**: `str`

**说明**: 服务类型

**默认值**: `未指定`

---

### 11. Data

**类型**: `str`

**说明**: 数据段

**默认值**: `未指定`

---

### 12. Protocol

**类型**: `int`

**说明**: 协议类型

**默认值**: `未指定`

---

## Python示例

```python
args_dict = {'PacketLen':60, 'DesMac':"ffff.ffff.ffff", 'SrcMac':"0.0.1", 'DesIP':"1.1.1.2", 'SrcIP':"1.1.1.1"}
SMB_PORT1.SetEthIIPkt(**args_dict)
```

## 使用说明

### 参数传递方式
1. **字典方式**（推荐）:
```python
args = {
    "参数名1": 值1,
    "参数名2": 值2,
}
result = obj.39_SetEthIIPkt(**args)
```

2. **直接传参方式**:
```python
result = obj.39_SetEthIIPkt(参数名1=值1, 参数名2=值2)
```

### 注意事项
1. 请根据实际需求选择必选参数
2. 可选参数如不指定，将使用默认值
3. 参数类型必须匹配，否则可能导致错误
4. 建议使用字典方式传参，便于代码维护

## 文档信息
- **源文档**: 39_SetEthIIPkt.html
- **生成时间**: 2026-04-25 12:21:24
- **参数完整性**: ✅ 完整（12个参数）
- **修复说明**: 修正了TTL参数的必选/可选标记（从 ✅ 必选改为 ⚪ 可选），并补充了默认值（64）
