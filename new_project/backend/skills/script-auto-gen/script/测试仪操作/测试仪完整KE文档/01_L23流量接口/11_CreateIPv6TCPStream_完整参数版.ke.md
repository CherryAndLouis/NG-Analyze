---
tags: [test-automation, testmaster, complete-parameters]
keywords: [11_CreateIPv6TCPStream, TestMaster, 完整参数]
priority: high
module: testmaster.CSTMPort
category: 完整参数文档
source: 测试仪源文档
---

# 11_CreateIPv6TCPStream 完整参数文档

## API速查表

| 类名 | 方法名 | 功能描述 | 返回值 |
| :--- | :--- | :--- | :--- |
| `CSTMPort` | `11_CreateIPv6TCPStream` | 创建一条IPV6 TCP数据流 | 成功返回True,失败返回False |

## 参数完整列表

### 参数统计
- **参数总数**: 42
- **文档来源**: 11_CreateIPv6TCPStream.html
- **作者**: zhouyuanhui 24755

### 参数详情表

| 参数名 | 类型 | 必选/可选 | 说明 | 默认值 |
|  |:---|:---:|:---|:---|
| FrameLen | int or list | ✅ 必选 | 该IP数据流的帧长(不含CRC),目前只支持定长,且范围为14到9238 | 未指定 |
| Utilization | int | ⚪ 可选 | IP数据流的发送速率(单位是带宽利用率,如100%,则本值为100) | 未指定 |
| FrameRate | int | ⚪ 可选 | 流的速率（pps）,当同时设置带宽占有率和pps时,FrameRate有效 | 未指定 |
| TxMode | str | ⚪ 可选 | 数据流的发送方式, 默认为L3_CONTINUOUS_MODE | L3_CONTINUOUS_MODE |
| BurstCount | int | ⚪ 可选 | 当TxMode设置为突发方式时,该IP数据流每次突发的报文个数
当TxMode设置为连续方式时,这个值可以随意,将被忽略掉,一般设置为0 | 未指定 |
| DesMac | str | ✅ 必选 | IP数据流的目的MAC地址(格式为H.H.H) | 未指定 |
| SrcMac | str | ✅ 必选 | IP数据流的源MAC地址(格式为H.H.H) | 未指定 |
| VlanID | int | ⚪ 可选 | vlan值 | 未指定 |
| Priority | int | ⚪ 可选 | 优先级，默认值为0，当这个值不为0时必须指定vlan值 | 0 |
| VlanIdMode：str | 未指定类型 | ⚪ 可选 | Vlan 值的变化方式,默认值为’0’,不设置modifier | ’0’ |
| VlanIdCount | 未指定类型 | ⚪ 可选 | Vlan 变化数量,默认值为0 | 0 |
| VlanIdStep | 未指定类型 | ⚪ 可选 | Vlan 变化步长,默认值为0 | 0 |
| DesIP | str | ✅ 必选 | 该IP数据流的目的IP地址(格式为X.X.X.X) | 未指定 |
| SrcIP | str | ✅ 必选 | 该IP数据流的源IP地址(格式为X.X.X.X) | 未指定 |
| Tos | int | ⚪ 可选 | 服务等级 | 未指定 |
| NextHeader | int | ⚪ 可选 | 下一个报头类型,默认为59 | 59 |
| hopLimit | int | ⚪ 可选 | 跳数限制,默认为255 | 255 |
| traffClass | int | ⚪ 可选 | 流分类值,默认为0 | 0 |
| flowLable | int | ✅ 必选 | 流标签值 | 未指定 |
| PortSpeed | int | ⚪ 可选 | 端口速率，默认值100，当前该值不生效 | 100 |
| Signature | int | ⚪ 可选 | 是否打标签，默认为0，不打标签，当前该值不生效 | 0 |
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
| TCPSeq | int | ⚪ 可选 | TCP数据流的Squence号,默认为123456,可选参数,输入方式 TCPSeq = 100 | 123456 |
| TCPAck | int | ⚪ 可选 | TCP数据流的Ack号,默认为234567,可选参数,输入方式 TCPAck = 100 | 234567 |
| TCPWindow | int | ⚪ 可选 | TCP数据流的Window大小,默认为4096,可选参数 | 4096 |
| TCPOpts | int | ⚪ 可选 | TCP数据流的标志项,默认为16,可选参数 | 16 |

## 参数详细说明

### 1. FrameLen

**类型**: `int or list`

**说明**: 该IP数据流的帧长(不含CRC),目前只支持定长,且范围为14到9238

**默认值**: `未指定`

---

### 2. Utilization

**类型**: `int`

**说明**: IP数据流的发送速率(单位是带宽利用率,如100%,则本值为100)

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

### 8. VlanID

**类型**: `int`

**说明**: vlan值

**默认值**: `未指定`

---

### 9. Priority

**类型**: `int`

**说明**: 优先级，默认值为0，当这个值不为0时必须指定vlan值

**默认值**: `0`

---

### 10. VlanIdMode：str

**类型**: `未指定类型`

**说明**: Vlan 值的变化方式,默认值为’0’,不设置modifier

**默认值**: `’0’`

---

### 11. VlanIdCount: int

**类型**: `未指定类型`

**说明**: Vlan 变化数量,默认值为0

**默认值**: `0`

---

### 12. VlanIdStep: int

**类型**: `未指定类型`

**说明**: Vlan 变化步长,默认值为0

**默认值**: `0`

---

### 13. DesIP

**类型**: `str`

**说明**: 该IP数据流的目的IP地址(格式为X.X.X.X)

**默认值**: `未指定`

---

### 14. SrcIP

**类型**: `str`

**说明**: 该IP数据流的源IP地址(格式为X.X.X.X)

**默认值**: `未指定`

---

### 15. Tos

**类型**: `int`

**说明**: 服务等级

**默认值**: `未指定`

---

### 16. NextHeader

**类型**: `int`

**说明**: 下一个报头类型,默认为59

**默认值**: `59`

---

### 17. hopLimit

**类型**: `int`

**说明**: 跳数限制,默认为255

**默认值**: `255`

---

### 18. traffClass

**类型**: `int`

**说明**: 流分类值,默认为0

**默认值**: `0`

---

### 19. flowLable

**类型**: `int`

**说明**: 流标签值

**默认值**: `未指定`

---

### 20. PortSpeed

**类型**: `int`

**说明**: 端口速率，默认值100，当前该值不生效

**默认值**: `100`

---

### 21. Signature

**类型**: `int`

**说明**: 是否打标签，默认为0，不打标签，当前该值不生效

**默认值**: `0`

---

### 22. IPMode

**类型**: `str`

**说明**: 该数据流的IP地址变化方式,默认值为0，不设置modifier

**默认值**: `0`

---

### 23. IPBitsOffset1

**类型**: `int`

**说明**: 该数据流中源IP地址偏移位

**默认值**: `未指定`

---

### 24. IPBitsOffset2

**类型**: `int`

**说明**: 该数据流中目的IP地址偏移位

**默认值**: `未指定`

---

### 25. IPCount1

**类型**: `int`

**说明**: 该数据流中源IP变化的流量条数

**默认值**: `未指定`

---

### 26. IPCount2

**类型**: `int`

**说明**: 该数据流中目的IP变化的流量条数

**默认值**: `未指定`

---

### 27. StepCount1

**类型**: `str`

**说明**: 该数据流中源IP变化步长

**默认值**: `未指定`

---

### 28. StepCount2

**类型**: `str`

**说明**: 该数据流中目的IP变化步长

**默认值**: `未指定`

---

### 29. Name

**类型**: `str`

**说明**: 流的名称,如果与已有的流重复则覆盖原来的流

**默认值**: `未指定`

---

### 30. Group

**类型**: `str`

**说明**: 流的组名称,一个组可以包含多条流

**默认值**: `未指定`

---

### 31. TTL

**类型**: `int`

**说明**: 报文存活周期(缺省为64)

**默认值**: `未指定`

---

### 32. SrcPort

**类型**: `str`

**说明**: 数据流的源端口号(缺省为2000)

**默认值**: `未指定`

---

### 33. DesPort

**类型**: `str`

**说明**: 数据流的目的端口号(缺省为2000)

**默认值**: `未指定`

---

### 34. PortMode

**类型**: `str`

**说明**: 该数据流的端口号变化方式,默认值为0，不设置modifier

**默认值**: `0`

---

### 35. PortStepCount1

**类型**: `str`

**说明**: 源端口号的变化步长

**默认值**: `未指定`

---

### 36. PortStepCount2

**类型**: `str`

**说明**: 目的端口号的变化步长

**默认值**: `未指定`

---

### 37. PortCount1

**类型**: `int`

**说明**: 源端口号的变化数量

**默认值**: `未指定`

---

### 38. PortCount2

**类型**: `int`

**说明**: 目的端口号的变化数量

**默认值**: `未指定`

---

### 39. TCPSeq

**类型**: `int`

**说明**: TCP数据流的Squence号,默认为123456,可选参数,输入方式 TCPSeq = 100

**默认值**: `123456`

---

### 40. TCPAck

**类型**: `int`

**说明**: TCP数据流的Ack号,默认为234567,可选参数,输入方式 TCPAck = 100

**默认值**: `234567`

---

### 41. TCPWindow

**类型**: `int`

**说明**: TCP数据流的Window大小,默认为4096,可选参数

**默认值**: `4096`

---

### 42. TCPOpts

**类型**: `int`

**说明**: TCP数据流的标志项,默认为16,可选参数

**默认值**: `16`

---

## Python示例

```python
SMB_PORT1.CreateIPv6TCPStream(TxMode='L3_CONTINUOUS_MODE', DesMac='2-2-2', SrcMac='1-1-1', DesIP='2.2.2.2', SrcIP='1.1.1.1', DesPort="78", PortMode="PORT_INC_SRC_PORT", PortCount1=10)
```

## 使用说明

### 参数传递方式
1. **字典方式**（推荐）:
```python
args = {
    "参数名1": 值1,
    "参数名2": 值2,
}
result = obj.11_CreateIPv6TCPStream(**args)
```

2. **直接传参方式**:
```python
result = obj.11_CreateIPv6TCPStream(参数名1=值1, 参数名2=值2)
```

### 注意事项
1. 请根据实际需求选择必选参数
2. 可选参数如不指定，将使用默认值
3. 参数类型必须匹配，否则可能导致错误
4. 建议使用字典方式传参，便于代码维护

## 文档信息
- **源文档**: 11_CreateIPv6TCPStream.html
- **生成时间**: 2026-04-25 12:21:23
- **参数完整性**: ✅ 完整（42个参数）
- **修复说明**: 修正了7个参数的必选/可选标记和类型（TTL, SrcPort, DesPort, PortStepCount1, PortStepCount2, PortCount1, PortCount2 从 ✅ 必选改为 ⚪ 可选），补充了 TTL/SrcPort/DesPort 的默认值，修正了 PortStepCount1/2 的类型（str→int）
