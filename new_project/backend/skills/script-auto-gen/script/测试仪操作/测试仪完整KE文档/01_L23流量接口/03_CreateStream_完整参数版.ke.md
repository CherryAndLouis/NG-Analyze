---
tags: [test-automation, testmaster, complete-parameters]
keywords: [03_CreateStream, TestMaster, 完整参数]
priority: high
module: testmaster.CSTMPort
category: 完整参数文档
source: 测试仪源文档
---

# 03_CreateStream 完整参数文档

## API速查表

| 类名 | 方法名 | 功能描述 | 返回值 |
| :--- | :--- | :--- | :--- |
| `CSTMPort` | `03_CreateStream` | 创建一条数据流（二三层流量使用本接口） | 成功返回True,失败返回False |

## 参数完整列表

### 参数统计
- **参数总数**: 83
- **文档来源**: 03_CreateStream.html
- **作者**: zhouyuanhui 24755

### 参数详情表

| 参数名 | 类型 | 必选/可选 | 说明 | 默认值 |
|  |:---|:---:|:---|:---|
| FrameLen | int or list | ✅ 必选 | 报文长度，列表元素为int类型 | 未指定 |
| Utilization | str | ⚪ 可选 | IP数据流的发送速率(单位是带宽利用率,如100%,则本值为100) | 未指定 |
| TxMode | str | ⚪ 可选 | 数据流的发送方式, 默认为L3_CONTINUOUS_MODE | L3_CONTINUOUS_MODE |
| BurstCount | int | ⚪ 可选 | 报文突发次数，TxMode为1时生效 | 未指定 |
| DesMac | str | ✅ 必选 | 目的mac | 未指定 |
| SrcMac | str | ✅ 必选 | 源mac | 未指定 |
| FrameRate | int | ⚪ 可选 | 报文发送速率，默认值为0，单位为pps，当该值为0时，设置发送速率为端口的10% | 0 |
| VlanID | int | ⚪ 可选 | vlan值 | 未指定 |
| Priority | int | ⚪ 可选 | 优先级，默认值为0，当这个值不为0时必须指定vlan值 | 0 |
| VlanIdMode | str | ⚪ 可选 | Vlan 值的变化方式,默认值为’0’,不设置modifier | ’0’ |
| VlanIdCount | int | ⚪ 可选 | Vlan 变化数量,默认值为0 | 0 |
| VlanIdStep | int | ⚪ 可选 | Vlan 变化步长,默认值为0 | 0 |
| DesIP | str | ✅ 必选 | 目的IP | 未指定 |
| SrcIP | str | ✅ 必选 | 源IP | 未指定 |
| Tos | int | ⚪ 可选 | 服务等级 | 未指定 |
| PortSpeed | int | ⚪ 可选 | 端口速率，默认值100，当前该值不生效 | 100 |
| Signature | int | ⚪ 可选 | 是否打标签，默认为0，不打标签，当前该值不生效 | 0 |
| IPMode | str | ⚪ 可选 | 该数据流的IP地址变化方式,默认值为0，不设置modifier | 0 |
| IPMask | str | ⚪ 可选 | 该数据流的IP地址变化中的掩码，默认”255.255.255.255”,ipv6地址默认为’::FFFF:FFFF’ | ”255.255.255.255” |
| IPBitsOffset1 | int | ⚪ 可选 | 该数据流中源IP地址偏移位 | 未指定 |
| IPBitsOffset2 | int | ⚪ 可选 | 该数据流中目的IP地址偏移位 | 未指定 |
| IPCount1 | int | ⚪ 可选 | 该数据流中源IP变化的流量条数 | 未指定 |
| IPCount2 | int | ⚪ 可选 | 该数据流中目的IP变化的流量条数 | 未指定 |
| StepCount1 | str | ⚪ 可选 | 该数据流中源IP变化步长 | 未指定 |
| StepCount2 | str | ⚪ 可选 | 该数据流中目的IP变化步长 | 未指定 |
| 1、只有IPCount1/StepCount1存在脚本中时，用于控制只有源ip、源mac的变化的流量： | 未指定类型 | ✅ 必选 | IPCount1：      IP_INC_SRC_MAC/IP_INC_SRC_IP_AND_SRC_MAC/IP_DEC_SRC_IP_AND_SRC_MA... | 未指定 |
| 2、只有IPCount2/StepCount2存在脚本中时，用于控制只有目的ip、目的mac的变化的流量： | 未指定类型 | ✅ 必选 | IPCount2：      IP_INC_DST_MAC/IP_INC_DST_IP_AND_DST_MAC/IP_DEC_DST_IP_AND_DST_MA... | 未指定 |
| 3、IPCount1、StepCount1和IPCount2、StepCount2在脚本中同时存在时，控制源、目的ip/mac都存在变化的流量： | 未指定类型 | ✅ 必选 | IPCount1/IPCount2： IP_INC_SRC_IP_AND_DST_MAC/IP_INC_DST_IP_AND_SRC_MAC/IP_DEC_SR... | 未指定 |
| Name | str | ⚪ 可选 | 流的名称,如果与已有的流重复则覆盖原来的流 | 未指定 |
| Group | str | ⚪ 可选 | 流的组名称,一个组可以包含多条流 | 未指定 |
| TTL | int | ⚪ 可选 | 报文存活周期(缺省为64) | 64 |
| Packet | str | ⚪ 可选 | 自定义报文，默认为空,Packet取值不为空时，ModifierList参数生效 | 空 |
| Id | int | ✅ 必选 | 索引, 取值为: 1,2,3,4….,无个数限制 | 未指定 |
| Mode | str | ✅ 必选 | 可变域的变化模式 | 未指定 |
| Range | int | ✅ 必选 | 可变域的最长字节长度,长度为1、2、4字节,超过4字节自动处理为4字节 | 未指定 |
| Offset | int | ✅ 必选 | 可变域的字节偏移量(0开始) | 未指定 |
| Data | str | ✅ 必选 | 可变域的内容, 格式为十六进制的字符串,长度与Range相关,例如: "00 00 00 01" ,传入string格式 | 未指定 |
| DataCount | int | ✅ 必选 | 可变域变化个数 | 未指定 |
| Step | int | ⚪ 可选 | 可变域变化步长,默认为1 | 1 |
| 写法举例：  ModifierList=[[1,"increment",1,15,"01",255]] 或 ModifierList=[(1,"increment",1,15,"01",255)] | 未指定类型 | ✅ 必选 | #id为1,变化模式为increment,1为变化字节长度,偏移量为15变化的是VlanID,{01}为起始变化VlanID,255代表变化个数为255 | 未指定 |
| SrcPort | str | ⚪ 可选 | 数据流的源端口号(缺省为2000) | 2000 |
| DesPort | str | ⚪ 可选 | 数据流的目的端口号(缺省为2000) | 2000 |
| PortMode | str | ⚪ 可选 | 该数据流的端口号变化方式,默认值为0，不设置modifier | 0 |
| PortStepCount1 | int | ⚪ 可选 | 源端口号的变化步长 | 未指定 |
| PortStepCount2 | int | ⚪ 可选 | 目的端口号的变化步长 | 未指定 |
| PortCount1 | int | ⚪ 可选 | 源端口号的变化数量 | 未指定 |
| PortCount2 | int | ⚪ 可选 | 目的端口号的变化数量 | 未指定 |
| TCPSeq | int | ⚪ 可选 | TCP数据流的Squence号,默认为123456,可选参数,输入方式 TCPSeq = 100 | 123456 |
| TCPAck | int | ⚪ 可选 | TCP数据流的Ack号,默认为234567,可选参数,输入方式 TCPAck = 100 | 234567 |
| TcpMode | str | ✅ 必选 | TCP的modifier，未实现 | 未指定 |
| TCPFlags | int | ✅ 必选 | TCP标志 | 未指定 |
| TCPWindow | int | ⚪ 可选 | TCP数据流的Window大小,默认为4096,可选参数 | 4096 |
| TCPOpts | int | ⚪ 可选 | TCP数据流的标志项,默认为16,可选参数 | 16 |
| IcmpType | int | ⚪ 可选 | ICMP数据流的type号,默认为8,可选参数 | 8 |
| IcmpCode | int | ⚪ 可选 | ICMP数据流的Code号,默认为0,可选参数 | 0 |
| IcmpOP | int | ⚪ 可选 | ICMP数据流的操作类型,默认为0,可选参数, 未实现 | 0 |
| IcmpID | int | ⚪ 可选 | ICMP数据流的标志项,默认为0,可选参数 | 0 |
| ArpType | int | ⚪ 可选 | arp数据流的类型,1 请求,2响应，默认为1 | 1 |
| ArpSrcMac | str | ✅ 必选 | IP数据流的源的MAC地址(格式为H.H.H) | 未指定 |
| ArpDesMac | str | ✅ 必选 | IP数据流的目的MAC地址(格式为H.H.H) | 未指定 |
| ArpSrcIP | str | ✅ 必选 | IP数据流的源的IP地址(格式为X.X.X.X) | 未指定 |
| ArpDesIP | str | ✅ 必选 | IP数据流的目的IP地址(格式为X.X.X.X) | 未指定 |
| IPv6ExtHdrSegmentRoutingnh | str | ⚪ 可选 | IPv6ExtHdrSegmentRouting协议的nh字段，默认为”59” | ”59” |
| IPv6ExtHdrSegmentRoutinglen | int | ⚪ 可选 | IPv6ExtHdrSegmentRouting协议的len字段，默认为0 | 0 |
| IPv6ExtHdrSegmentRoutingtype | str | ⚪ 可选 | IPv6ExtHdrSegmentRouting协议的type字段，默认为”4” | ”4” |
| IPv6ExtHdrSegmentRoutingsegleft | int | ⚪ 可选 | IPv6ExtHdrSegmentRouting协议的segleft字段，默认为0 | 0 |
| IPv6ExtHdrSegmentRoutinglastentry | int | ⚪ 可选 | IPv6ExtHdrSegmentRouting协议的lastentry字段，默认为0 | 0 |
| IPv6ExtHdrSegmentRoutingunused1 | str | ⚪ 可选 | IPv6ExtHdrSegmentRouting协议的unused1字段，默认为”0” | ”0” |
| IPv6ExtHdrSegmentRoutingprotected | str | ⚪ 可选 | IPv6ExtHdrSegmentRouting协议的protected字段，默认为”0” | ”0” |
| IPv6ExtHdrSegmentRoutingoam | str | ⚪ 可选 | IPv6ExtHdrSegmentRouting协议的oam字段，默认为”0” | ”0” |
| IPv6ExtHdrSegmentRoutingalert | str | ⚪ 可选 | IPv6ExtHdrSegmentRouting协议的alert字段，默认为”0” | ”0” |
| IPv6ExtHdrSegmentRoutinghmac | str | ⚪ 可选 | IPv6ExtHdrSegmentRouting协议的hmac字段，默认为”0” | ”0” |
| IPv6ExtHdrSegmentRoutingunused2 | str | ⚪ 可选 | IPv6ExtHdrSegmentRouting协议的unused2字段，默认为”0” | ”0” |
| IPv6ExtHdrSegmentRoutingtag | str | ⚪ 可选 | IPv6ExtHdrSegmentRouting协议的tag字段，默认为”0” | ”0” |
| IPv6ExtHdrSegmentRoutingaddresses | list | ⚪ 可选 | IPv6ExtHdrSegmentRouting协议的addresses字段，默认为[“::1”] | [“::1”] |
| IPv6ExtHdrSegmentRoutingtlvobjects | list | ⚪ 可选 | IPv6ExtHdrSegmentRouting协议的tlvobjects字段，默认为[] | [] |
| NextHeader | int | ⚪ 可选 | 下一个报头类型,默认为59，43(IPv6ExtHdrSegmentRouting) | 59 |
| hopLimit | int | ⚪ 可选 | 跳数限制,默认为255 | 255 |
| traffClass | int | ⚪ 可选 | 流分类值,默认为0 | 0 |
| flowLable | int | ✅ 必选 | 流标签值 | 未指定 |
| Data | str | ✅ 必选 | 数据段 | 未指定 |
| TYPE | int | ✅ 必选 | 下一报文头的协议类型:34525(IPv6),2054(ARP), | 未指定 |
| Protocol | int | ✅ 必选 | 当前报文头类型:17(UDP),6(TCP),43(IPv6ExtHdrSegmentRouting) | 未指定 |

## 参数详细说明

### 1. FrameLen

**类型**: `int or list`

**说明**: 报文长度，列表元素为int类型

**默认值**: `未指定`

---

### 2. Utilization

**类型**: `str`

**说明**: IP数据流的发送速率(单位是带宽利用率,如100%,则本值为100)

**默认值**: `未指定`

---

### 3. TxMode

**类型**: `str`

**说明**: 数据流的发送方式, 默认为L3_CONTINUOUS_MODE:

**默认值**: `L3_CONTINUOUS_MODE:`

---

### 4. BurstCount

**类型**: `int`

**说明**: 报文突发次数，TxMode为1时生效

**默认值**: `未指定`

---

### 5. DesMac

**类型**: `str`

**说明**: 目的mac

**默认值**: `未指定`

---

### 6. SrcMac

**类型**: `str`

**说明**: 源mac

**默认值**: `未指定`

---

### 7. FrameRate

**类型**: `int`

**说明**: 报文发送速率，默认值为0，单位为pps，当该值为0时，设置发送速率为端口的10%

**默认值**: `0`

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

**说明**: 目的IP

**默认值**: `未指定`

---

### 14. SrcIP

**类型**: `str`

**说明**: 源IP

**默认值**: `未指定`

---

### 15. Tos

**类型**: `int`

**说明**: 服务等级

**默认值**: `未指定`

---

### 16. PortSpeed

**类型**: `int`

**说明**: 端口速率，默认值100，当前该值不生效

**默认值**: `100`

---

### 17. Signature

**类型**: `int`

**说明**: 是否打标签，默认为0，不打标签，当前该值不生效

**默认值**: `0`

---

### 18. IPMode

**类型**: `str`

**说明**: 该数据流的IP地址变化方式,默认值为0，不设置modifier

**默认值**: `0`

---

### 19. IPMask

**类型**: `str`

**说明**: 该数据流的IP地址变化中的掩码，默认”255.255.255.255”,ipv6地址默认为’::FFFF:FFFF’

**默认值**: `”255.255.255.255”`

---

### 20. IPBitsOffset1

**类型**: `int`

**说明**: 该数据流中源IP地址偏移位

**默认值**: `未指定`

---

### 21. IPBitsOffset2

**类型**: `int`

**说明**: 该数据流中目的IP地址偏移位

**默认值**: `未指定`

---

### 22. IPCount1

**类型**: `int`

**说明**: 该数据流中源IP变化的流量条数

**默认值**: `未指定`

---

### 23. IPCount2

**类型**: `int`

**说明**: 该数据流中目的IP变化的流量条数

**默认值**: `未指定`

---

### 24. StepCount1

**类型**: `str`

**说明**: 该数据流中源IP变化步长

**默认值**: `未指定`

---

### 25. StepCount2

**类型**: `str`

**说明**: 该数据流中目的IP变化步长

**默认值**: `未指定`

---

### 26. 1、只有IPCount1/StepCount1存在脚本中时，用于控制只有源ip、源mac的变化的流量：

**类型**: `未指定类型`

**说明**: IPCount1：      IP_INC_SRC_MAC/IP_INC_SRC_IP_AND_SRC_MAC/IP_DEC_SRC_IP_AND_SRC_MAC

**默认值**: `未指定`

---

### 27. 2、只有IPCount2/StepCount2存在脚本中时，用于控制只有目的ip、目的mac的变化的流量：

**类型**: `未指定类型`

**说明**: IPCount2：      IP_INC_DST_MAC/IP_INC_DST_IP_AND_DST_MAC/IP_DEC_DST_IP_AND_DST_MAC

**默认值**: `未指定`

---

### 28. 3、IPCount1、StepCount1和IPCount2、StepCount2在脚本中同时存在时，控制源、目的ip/mac都存在变化的流量：

**类型**: `未指定类型`

**说明**: IPCount1/IPCount2： IP_INC_SRC_IP_AND_DST_MAC/IP_INC_DST_IP_AND_SRC_MAC/IP_DEC_SRC_IP_AND_DST_MAC/IP_DEC_DST_IP_AND_SRC_MAC/IP_INC_SRC_MAC_AND_DST_MAC/IP_DEC_SRC_MAC_AND_DST_MAC)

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

### 32. Packet

**类型**: `str`

**说明**: 自定义报文，默认为空,Packet取值不为空时，ModifierList参数生效

**默认值**: `空`

---

### 33. Id

**类型**: `int`

**说明**: 索引, 取值为: 1,2,3,4….,无个数限制

**默认值**: `未指定`

---

### 34. Mode

**类型**: `str`

**说明**: 可变域的变化模式

**默认值**: `未指定`

---

### 35. Range

**类型**: `int`

**说明**: 可变域的最长字节长度,长度为1、2、4字节,超过4字节自动处理为4字节

**默认值**: `未指定`

---

### 36. Offset

**类型**: `int`

**说明**: 可变域的字节偏移量(0开始)

**默认值**: `未指定`

---

### 37. Data

**类型**: `str`

**说明**: 可变域的内容, 格式为十六进制的字符串,长度与Range相关,例如: “00 00 00 01” ,传入string格式

**默认值**: `未指定`

---

### 38. DataCount

**类型**: `int`

**说明**: 可变域变化个数

**默认值**: `未指定`

---

### 39. Step

**类型**: `int`

**说明**: 可变域变化步长,默认为1

**默认值**: `1`

---

### 40. 写法举例：  ModifierList=[[1,”increment”,1,15,”01”,255]] 或 ModifierList=[(1,”increment”,1,15,”01”,255)]

**类型**: `未指定类型`

**说明**: #id为1,变化模式为increment,1为变化字节长度,偏移量为15变化的是VlanID,{01}为起始变化VlanID,255代表变化个数为255

**默认值**: `未指定`

---

### 41. SrcPort

**类型**: `str`

**说明**: 数据流的源端口号(缺省为2000)

**默认值**: `未指定`

---

### 42. DesPort

**类型**: `str`

**说明**: 数据流的目的端口号(缺省为2000)

**默认值**: `未指定`

---

### 43. PortMode

**类型**: `str`

**说明**: 该数据流的端口号变化方式,默认值为0，不设置modifier

**默认值**: `0`

---

### 44. PortStepCount1

**类型**: `str`

**说明**: 源端口号的变化步长

**默认值**: `未指定`

---

### 45. PortStepCount2

**类型**: `str`

**说明**: 目的端口号的变化步长

**默认值**: `未指定`

---

### 46. PortCount1

**类型**: `int`

**说明**: 源端口号的变化数量

**默认值**: `未指定`

---

### 47. PortCount2

**类型**: `int`

**说明**: 目的端口号的变化数量

**默认值**: `未指定`

---

### 48. TCPSeq

**类型**: `int`

**说明**: TCP数据流的Squence号,默认为123456,可选参数,输入方式 TCPSeq = 100

**默认值**: `123456`

---

### 49. TCPAck

**类型**: `int`

**说明**: TCP数据流的Ack号,默认为234567,可选参数,输入方式 TCPAck = 100

**默认值**: `234567`

---

### 50. TcpMode

**类型**: `str`

**说明**: TCP的modifier，未实现

**默认值**: `未指定`

---

### 51. TCPFlags

**类型**: `int`

**说明**: TCP标志

**默认值**: `未指定`

---

### 52. TCPWindow

**类型**: `int`

**说明**: TCP数据流的Window大小,默认为4096,可选参数

**默认值**: `4096`

---

### 53. TCPOpts

**类型**: `int`

**说明**: TCP数据流的标志项,默认为16,可选参数

**默认值**: `16`

---

### 54. IcmpType

**类型**: `int`

**说明**: ICMP数据流的type号,默认为8,可选参数

**默认值**: `8`

---

### 55. IcmpCode

**类型**: `int`

**说明**: ICMP数据流的Code号,默认为0,可选参数

**默认值**: `0`

---

### 56. IcmpOP

**类型**: `int`

**说明**: ICMP数据流的操作类型,默认为0,可选参数, 未实现

**默认值**: `0`

---

### 57. IcmpID

**类型**: `int`

**说明**: ICMP数据流的标志项,默认为0,可选参数

**默认值**: `0`

---

### 58. ArpType

**类型**: `int`

**说明**: arp数据流的类型,1 请求,2响应，默认为1

**默认值**: `1`

---

### 59. ArpSrcMac

**类型**: `str`

**说明**: IP数据流的源的MAC地址(格式为H.H.H)

**默认值**: `未指定`

---

### 60. ArpDesMac

**类型**: `str`

**说明**: IP数据流的目的MAC地址(格式为H.H.H)

**默认值**: `未指定`

---

### 61. ArpSrcIP

**类型**: `str`

**说明**: IP数据流的源的IP地址(格式为X.X.X.X)

**默认值**: `未指定`

---

### 62. ArpDesIP

**类型**: `str`

**说明**: IP数据流的目的IP地址(格式为X.X.X.X)

**默认值**: `未指定`

---

### 63. IPv6ExtHdrSegmentRoutingnh

**类型**: `str`

**说明**: IPv6ExtHdrSegmentRouting协议的nh字段，默认为”59”

**默认值**: `”59”`

---

### 64. IPv6ExtHdrSegmentRoutinglen

**类型**: `int`

**说明**: IPv6ExtHdrSegmentRouting协议的len字段，默认为0

**默认值**: `0`

---

### 65. IPv6ExtHdrSegmentRoutingtype

**类型**: `str`

**说明**: IPv6ExtHdrSegmentRouting协议的type字段，默认为”4”

**默认值**: `”4”`

---

### 66. IPv6ExtHdrSegmentRoutingsegleft

**类型**: `int`

**说明**: IPv6ExtHdrSegmentRouting协议的segleft字段，默认为0

**默认值**: `0`

---

### 67. IPv6ExtHdrSegmentRoutinglastentry

**类型**: `int`

**说明**: IPv6ExtHdrSegmentRouting协议的lastentry字段，默认为0

**默认值**: `0`

---

### 68. IPv6ExtHdrSegmentRoutingunused1

**类型**: `str`

**说明**: IPv6ExtHdrSegmentRouting协议的unused1字段，默认为”0”

**默认值**: `”0”`

---

### 69. IPv6ExtHdrSegmentRoutingprotected

**类型**: `str`

**说明**: IPv6ExtHdrSegmentRouting协议的protected字段，默认为”0”

**默认值**: `”0”`

---

### 70. IPv6ExtHdrSegmentRoutingoam

**类型**: `str`

**说明**: IPv6ExtHdrSegmentRouting协议的oam字段，默认为”0”

**默认值**: `”0”`

---

### 71. IPv6ExtHdrSegmentRoutingalert

**类型**: `str`

**说明**: IPv6ExtHdrSegmentRouting协议的alert字段，默认为”0”

**默认值**: `”0”`

---

### 72. IPv6ExtHdrSegmentRoutinghmac

**类型**: `str`

**说明**: IPv6ExtHdrSegmentRouting协议的hmac字段，默认为”0”

**默认值**: `”0”`

---

### 73. IPv6ExtHdrSegmentRoutingunused2

**类型**: `str`

**说明**: IPv6ExtHdrSegmentRouting协议的unused2字段，默认为”0”

**默认值**: `”0”`

---

### 74. IPv6ExtHdrSegmentRoutingtag

**类型**: `str`

**说明**: IPv6ExtHdrSegmentRouting协议的tag字段，默认为”0”

**默认值**: `”0”`

---

### 75. IPv6ExtHdrSegmentRoutingaddresses

**类型**: `list`

**说明**: IPv6ExtHdrSegmentRouting协议的addresses字段，默认为[“::1”]

**默认值**: `[“::1”]`

---

### 76. IPv6ExtHdrSegmentRoutingtlvobjects

**类型**: `list`

**说明**: IPv6ExtHdrSegmentRouting协议的tlvobjects字段，默认为[]

**默认值**: `[]`

---

### 77. NextHeader

**类型**: `int`

**说明**: 下一个报头类型,默认为59，43(IPv6ExtHdrSegmentRouting)

**默认值**: `59`

---

### 78. hopLimit

**类型**: `int`

**说明**: 跳数限制,默认为255

**默认值**: `255`

---

### 79. traffClass

**类型**: `int`

**说明**: 流分类值,默认为0

**默认值**: `0`

---

### 80. flowLable

**类型**: `int`

**说明**: 流标签值

**默认值**: `未指定`

---

### 81. Data

**类型**: `str`

**说明**: 数据段

**默认值**: `未指定`

---

### 82. TYPE

**类型**: `int`

**说明**: 下一报文头的协议类型:34525(IPv6),2054(ARP),

**默认值**: `未指定`

---

### 83. Protocol

**类型**: `int`

**说明**: 当前报文头类型:17(UDP),6(TCP),43(IPv6ExtHdrSegmentRouting)

**默认值**: `未指定`

---

## Python示例

```python
args = {"FrameLen":128, "FrameRate": 100, "TxMode":'L3_CONTINUOUS_MODE', "DesMac":"9429.2F01.0000", "SrcMac":"0000.0000.0001", "DesIP":"10.0.0.1", "SrcIP":"10.0.0.2", "PortSpeed":100}
SMB_PORT1.CreateStream(**args)
```

## 使用说明

### 参数传递方式
1. **字典方式**（推荐）:
```python
args = {
    "参数名1": 值1,
    "参数名2": 值2,
}
result = obj.03_CreateStream(**args)
```

2. **直接传参方式**:
```python
result = obj.03_CreateStream(参数名1=值1, 参数名2=值2)
```

### 注意事项
1. 请根据实际需求选择必选参数
2. 可选参数如不指定，将使用默认值
3. 参数类型必须匹配，否则可能导致错误
4. 建议使用字典方式传参，便于代码维护

## 文档信息
- **源文档**: 03_CreateStream.html
- **生成时间**: 2026-04-25 12:21:23
- **参数完整性**: ✅ 完整（83个参数）
- **修复说明**: 修正了8个端口相关参数的必选/可选标记和类型（TTL, SrcPort, DesPort, PortStepCount1, PortStepCount2, PortCount1, PortCount2 从 ✅ 必选改为 ⚪ 可选），补充了 TTL/SrcPort/DesPort 的默认值（64/2000/2000），修正了 PortStepCount1/2 的类型（str→int）
