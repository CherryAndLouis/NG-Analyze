---
tags: [test-automation, testmaster, complete-parameters]
keywords: [08_CreateICMPV6NDStream, TestMaster, 完整参数]
priority: high
module: testmaster.CSTMPort
category: 完整参数文档
source: 测试仪源文档
---

# 08_CreateICMPV6NDStream 完整参数文档

## API速查表

| 类名 | 方法名 | 功能描述 | 返回值 |
| :--- | :--- | :--- | :--- |
| `CSTMPort` | `08_CreateICMPV6NDStream` | 创建一条ICMPV6ND数据流 | 未找到返回值说明 |

## 参数完整列表

### 参数统计
- **参数总数**: 17
- **文档来源**: 08_CreateICMPV6NDStream.html
- **作者**: zhouyuanhui 24755

### 参数详情表

| 参数名 | 类型 | 必选/可选 | 说明 | 默认值 |
|  |:---|:---:|:---|:---|
| FrameLen | int or list | ✅ 必选 | 该IP数据流的帧长(不含CRC),目前只支持定长,且范围为14到9238 | 未指定 |
| Utilization | int | ⚪ 可选 | 该IP数据流的发送速率(单位是带宽利用率,如100%,则本值为100) | 未指定 |
| FrameRate | int | ⚪ 可选 | 流的速率（pps）,当同时设置带宽占有率和pps时,FrameRate有效 | 未指定 |
| TxMode | str | ⚪ 可选 | 数据流的发送方式, 默认为L3_CONTINUOUS_MODE | L3_CONTINUOUS_MODE |
| BurstCount | int | ⚪ 可选 | 当TxMode设置为突发方式时,该IP数据流每次突发的报文个数
当TxMode设置为连续方式时,这个值可以随意,将被忽略掉,一般设置为0 | 未指定 |
| DesMac | str | ✅ 必选 | IP数据流的目的MAC地址(格式为H.H.H) | 未指定 |
| SrcMac | str | ✅ 必选 | IP数据流的源MAC地址(格式为H.H.H) | 未指定 |
| DesIP | str | ✅ 必选 | 该IP数据流的目的IPv6地址 | 未指定 |
| SrcIP | str | ✅ 必选 | 该IP数据流的源IPv6地址 | 未指定 |
| Icmpv6NDType | str | ⚪ 可选 | ICMPv6 ND报文类型，取值为：RouterSolicitation/RouterAdvertisement/NeighborSolicitation/NeighborAdvertisement | NeighborSolicitation |
| TargetAddr | str | ⚪ 可选 | Target Address（目标地址） | 2000::1 |
| SrcLinkLayerAddr | str | ⚪ 可选 | 链路源MAC地址，格式为H.H.H | 未指定 |
| SrcLinkLayerAddrMode | str | ⚪ 可选 | 链路源MAC地址变化模式：INCR(递增) 或 DECR(递减) | INCR |
| SrcLinkLayerAddrCnt | int | ⚪ 可选 | 链路源MAC地址变化个数 | 1 |
| SrcLinkLayerAddrStep | str | ⚪ 可选 | 链路源MAC地址变化步长，格式为H.H.H | 00:00:00:00:00:01 |
| Name | str | ⚪ 可选 | 流的名称,如果与已有的流重复则覆盖原来的流 | 未指定 |
| Group | str | ⚪ 可选 | 流的组名称,一个组可以包含多条流 | 未指定 |

## 参数详细说明

### 1. FrameLen

**类型**: `int or list`

**说明**: 该IP数据流的帧长(不含CRC),目前只支持定长,且范围为14到9238

**默认值**: `未指定`

---

### 2. Utilization

**类型**: `int`

**说明**: 该IP数据流的发送速率(单位是带宽利用率,如100%,则本值为100)

**默认值**: `未指定`

---

### 3. FrameRate

**类型**: `int`

**说明**: 流的速率（pps）,当同时设置带宽占有率和pps时,FrameRate有效

**默认值**: `未指定`

---

### 4. TxMode

**类型**: `str`

**说明**: 数据流的发送方式, 默认为L3_CONTINUOUS_MODE

**默认值**: `L3_CONTINUOUS_MODE`

---

### 5. BurstCount

**类型**: `int`

**说明**: 当TxMode设置为突发方式时,该IP数据流每次突发的报文个数
当TxMode设置为连续方式时,这个值可以随意,将被忽略掉,一般设置为0

**默认值**: `未指定`

---

### 6. DesMac

**类型**: `str`

**说明**: IP数据流的目的MAC地址(格式为H.H.H)

**默认值**: `未指定`

---

### 7. SrcMac

**类型**: `str`

**说明**: IP数据流的源MAC地址(格式为H.H.H)

**默认值**: `未指定`

---

### 8. DesIP

**类型**: `str`

**说明**: 该IP数据流的目的IPv6地址

**默认值**: `未指定`

---

### 9. SrcIP

**类型**: `str`

**说明**: 该IP数据流的源IPv6地址

**默认值**: `未指定`

---

### 10. Icmpv6NDType

**类型**: `str`

**说明**: ICMPv6 ND报文类型，取值为：RouterSolicitation/RouterAdvertisement/NeighborSolicitation/NeighborAdvertisement

**默认值**: `NeighborSolicitation`

---

### 11. TargetAddr

**类型**: `str`

**说明**: Target Address（目标地址）

**默认值**: `2000::1`

---

### 12. SrcLinkLayerAddr

**类型**: `str`

**说明**: 链路源MAC地址，格式为H.H.H

**默认值**: `未指定`

---

### 13. SrcLinkLayerAddrMode

**类型**: `str`

**说明**: 链路源MAC地址变化模式：INCR(递增) 或 DECR(递减)

**默认值**: `INCR`

---

### 14. SrcLinkLayerAddrCnt

**类型**: `int`

**说明**: 链路源MAC地址变化个数

**默认值**: `1`

---

### 15. SrcLinkLayerAddrStep

**类型**: `str`

**说明**: 链路源MAC地址变化步长，格式为H.H.H

**默认值**: `00:00:00:00:00:01`

---

### 16. Name

**类型**: `str`

**说明**: 流的名称,如果与已有的流重复则覆盖原来的流

**默认值**: `未指定`

---

### 17. Group

**类型**: `str`

**说明**: 流的组名称,一个组可以包含多条流

**默认值**: `未指定`

---

## Python示例

```python
SMB_PORT1.CreateICMPV6NDStream(TxMode='L3_CONTINUOUS_MODE', DesMac='0-1-1', SrcMac='1-1-1', DesIP='2000::2', SrcIP='2000::1')
```

## 使用说明

### 参数传递方式
1. **字典方式**（推荐）:
```python
args = {
    "参数名1": 值1,
    "参数名2": 值2,
}
result = obj.08_CreateICMPV6NDStream(**args)
```

2. **直接传参方式**:
```python
result = obj.08_CreateICMPV6NDStream(参数名1=值1, 参数名2=值2)
```

### 注意事项
1. 请根据实际需求选择必选参数
2. 可选参数如不指定，将使用默认值
3. 参数类型必须匹配，否则可能导致错误
4. 建议使用字典方式传参，便于代码维护

## 文档信息
- **源文档**: 08_CreateICMPV6NDStream.html
- **生成时间**: 2026-04-25 12:21:23
- **参数完整性**: ✅ 完整（17个参数）
- **修复说明**: 添加了12个缺失的参数（DesMac, SrcMac, DesIP, SrcIP, Icmpv6NDType, TargetAddr, SrcLinkLayerAddr, SrcLinkLayerAddrMode, SrcLinkLayerAddrCnt, SrcLinkLayerAddrStep, Name, Group），并修正了TxMode的默认值描述（去除多余的冒号）
