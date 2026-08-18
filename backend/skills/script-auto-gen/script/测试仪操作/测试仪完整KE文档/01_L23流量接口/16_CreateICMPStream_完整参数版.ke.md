---
tags: [test-automation, testmaster, complete-parameters]
keywords: [16_CreateICMPStream, TestMaster, 完整参数]
priority: high
module: testmaster.CSTMPort
category: 完整参数文档
source: 测试仪源文档
---

# 16_CreateICMPStream 完整参数文档

## API速查表

| 类名 | 方法名 | 功能描述 | 返回值 |
| :--- | :--- | :--- | :--- |
| `CSTMPort` | `16_CreateICMPStream` | 创建一条ICMP数据流 | 成功返回True,失败返回False |

## 参数完整列表

### 参数统计
- **参数总数**: 31
- **文档来源**: 16_CreateICMPStream.html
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
| DesMac | str | ✅ 必选 | 该IP数据流的目的MAC地址(格式为H.H.H) | 未指定 |
| SrcMAC | str | ✅ 必选 | 该IP数据流的源MAC地址(格式为H.H.H) | 未指定 |
| DesIP | str | ✅ 必选 | 该IP数据流的目的IP地址(格式为X.X.X.X) | 未指定 |
| SrcIP | str | ✅ 必选 | 该IP数据流的源IP地址(格式为X.X.X.X) | 未指定 |
| PortSpeed | int | ⚪ 可选 | 端口速率，默认值100，当前该值不生效 | 100 |
| IPMode | str | ⚪ 可选 | 该数据流的IP地址变化方式,默认值为0，不设置modifier | 0 |
| IPBitsOffset1 | int | ⚪ 可选 | 该数据流中源IP地址偏移位 | 未指定 |
| IPBitsOffset2 | int | ⚪ 可选 | 该数据流中目的IP地址偏移位 | 未指定 |
| IPCount1 | int | ⚪ 可选 | 该数据流中源IP变化的流量条数 | 未指定 |
| IPCount2 | int | ⚪ 可选 | 该数据流中目的IP变化的流量条数 | 未指定 |
| StepCount1 | str | ⚪ 可选 | 该数据流中源IP变化步长 | 未指定 |
| StepCount2 | str | ⚪ 可选 | 该数据流中目的IP变化步长 | 未指定 |
| Name | str | ⚪ 可选 | 流的名称,如果与已有的流重复则覆盖原来的流 | 未指定 |
| Group | str | ⚪ 可选 | 流的组名称,一个组可以包含多条流 | 未指定 |
| TTL | int | ⚪ 可选 | 报文存活周期(缺省为64) | 64 |
| SrcPort | str | ⚪ 可选 | 数据流的源端口号(缺省为2000) | 2000 |
| DesPort | str | ⚪ 可选 | 数据流的目的端口号(缺省为2000) | 2000 |
| PortMode | str | ⚪ 可选 | 该数据流的端口号变化方式,默认值为0，不设置modifier | 0 |
| PortStepCount1 | int | ⚪ 可选 | 源端口号的变化步长 | 未指定 |
| PortStepCount2 | int | ⚪ 可选 | 目的端口号的变化步长 | 未指定 |
| PortCount1 | int | ⚪ 可选 | 源端口号的变化数量 | 未指定 |
| PortCount2 | int | ⚪ 可选 | 目的端口号的变化数量 | 未指定 |
| IcmpType | int | ⚪ 可选 | ICMP数据流的type号,默认为8,可选参数 | 8 |
| IcmpCode | int | ⚪ 可选 | ICMP数据流的Code号,默认为0,可选参数 | 0 |
| IcmpOP | int | ⚪ 可选 | ICMP数据流的操作类型,默认为0,可选参数, 未实现 | 0 |
| IcmpID | int | ⚪ 可选 | ICMP数据流的标志项,默认为0,可选参数 | 0 |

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

**说明**: 数据流的发送方式, 默认为L3_CONTINUOUS_MODE:

**默认值**: `L3_CONTINUOUS_MODE:`

---

### 5. BurstCount

**类型**: `int`

**说明**: 当TxMode设置为突发方式时,该IP数据流每次突发的报文个数
当TxMode设置为连续方式时,这个值可以随意,将被忽略掉,一般设置为0

**默认值**: `未指定`

---

### 6. DesMac

**类型**: `str`

**说明**: 该IP数据流的目的MAC地址(格式为H.H.H)

**默认值**: `未指定`

---

### 7. SrcMAC

**类型**: `str`

**说明**: 该IP数据流的源MAC地址(格式为H.H.H)

**默认值**: `未指定`

---

### 8. DesIP

**类型**: `str`

**说明**: 该IP数据流的目的IP地址(格式为X.X.X.X)

**默认值**: `未指定`

---

### 9. SrcIP

**类型**: `str`

**说明**: 该IP数据流的源IP地址(格式为X.X.X.X)

**默认值**: `未指定`

---

### 10. PortSpeed

**类型**: `int`

**说明**: 端口速率，默认值100，当前该值不生效

**默认值**: `100`

---

### 11. IPMode

**类型**: `str`

**说明**: 该数据流的IP地址变化方式,默认值为0，不设置modifier

**默认值**: `0`

---

### 12. IPBitsOffset1

**类型**: `int`

**说明**: 该数据流中源IP地址偏移位

**默认值**: `未指定`

---

### 13. IPBitsOffset2

**类型**: `int`

**说明**: 该数据流中目的IP地址偏移位

**默认值**: `未指定`

---

### 14. IPCount1

**类型**: `int`

**说明**: 该数据流中源IP变化的流量条数

**默认值**: `未指定`

---

### 15. IPCount2

**类型**: `int`

**说明**: 该数据流中目的IP变化的流量条数

**默认值**: `未指定`

---

### 16. StepCount1

**类型**: `str`

**说明**: 该数据流中源IP变化步长

**默认值**: `未指定`

---

### 17. StepCount2

**类型**: `str`

**说明**: 该数据流中目的IP变化步长

**默认值**: `未指定`

---

### 18. Name

**类型**: `str`

**说明**: 流的名称,如果与已有的流重复则覆盖原来的流

**默认值**: `未指定`

---

### 19. Group

**类型**: `str`

**说明**: 流的组名称,一个组可以包含多条流

**默认值**: `未指定`

---

### 20. TTL

**类型**: `int`

**说明**: 报文存活周期(缺省为64)

**默认值**: `未指定`

---

### 21. SrcPort

**类型**: `str`

**说明**: 数据流的源端口号(缺省为2000)

**默认值**: `未指定`

---

### 22. DesPort

**类型**: `str`

**说明**: 数据流的目的端口号(缺省为2000)

**默认值**: `未指定`

---

### 23. PortMode

**类型**: `str`

**说明**: 该数据流的端口号变化方式,默认值为0，不设置modifier

**默认值**: `0`

---

### 24. PortStepCount1

**类型**: `str`

**说明**: 源端口号的变化步长

**默认值**: `未指定`

---

### 25. PortStepCount2

**类型**: `str`

**说明**: 目的端口号的变化步长

**默认值**: `未指定`

---

### 26. PortCount1

**类型**: `int`

**说明**: 源端口号的变化数量

**默认值**: `未指定`

---

### 27. PortCount2

**类型**: `int`

**说明**: 目的端口号的变化数量

**默认值**: `未指定`

---

### 28. IcmpType

**类型**: `int`

**说明**: ICMP数据流的type号,默认为8,可选参数

**默认值**: `8`

---

### 29. IcmpCode

**类型**: `int`

**说明**: ICMP数据流的Code号,默认为0,可选参数

**默认值**: `0`

---

### 30. IcmpOP

**类型**: `int`

**说明**: ICMP数据流的操作类型,默认为0,可选参数, 未实现

**默认值**: `0`

---

### 31. IcmpID

**类型**: `int`

**说明**: ICMP数据流的标志项,默认为0,可选参数

**默认值**: `0`

---

## Python示例

```python
SMB_PORT1.CreateICMPStream(TxMode="L3_CONTINUOUS_MODE", DesMac="2-2-2", SrcMAC="1-1-1", DesIP="2.2.2.2", SrcIP="1.1.1.1")
```

## 使用说明

### 参数传递方式
1. **字典方式**（推荐）:
```python
args = {
    "参数名1": 值1,
    "参数名2": 值2,
}
result = obj.16_CreateICMPStream(**args)
```

2. **直接传参方式**:
```python
result = obj.16_CreateICMPStream(参数名1=值1, 参数名2=值2)
```

### 注意事项
1. 请根据实际需求选择必选参数
2. 可选参数如不指定，将使用默认值
3. 参数类型必须匹配，否则可能导致错误
4. 建议使用字典方式传参，便于代码维护

## 文档信息
- **源文档**: 16_CreateICMPStream.html
- **生成时间**: 2026-04-25 12:21:23
- **参数完整性**: ✅ 完整（31个参数）
- **修复说明**: 修正了TxMode的默认值描述（去除多余的冒号），修正了7个端口相关参数的必选/可选标记和类型（TTL, SrcPort, DesPort, PortStepCount1, PortStepCount2, PortCount1, PortCount2 从 ✅ 必选改为 ⚪ 可选），补充了 TTL/SrcPort/DesPort 的默认值（64/2000/2000），修正了 PortStepCount1/2 的类型（str→int）
