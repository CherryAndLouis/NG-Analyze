---
tags: [test-automation, testmaster, complete-parameters]
keywords: [01_CheckStreamStats, TestMaster, 完整参数]
priority: high
module: testmaster.CSTMPort
category: 完整参数文档
source: 测试仪源文档
---

# 01_CheckStreamStats 完整参数文档

## API速查表

| 类名 | 方法名 | 功能描述 | 返回值 |
| :--- | :--- | :--- | :--- |
| `CSTMPort` | `01_CheckStreamStats` | 检查流统计信息，注意：TestCenter测试仪此接口只能检查通过Traffic类CreateStream接口创建的流量 | bool值，若返回False时，日志记录流量的tx_pps、rx_pps、tx_pkts、rx_pkts信息 |

## 参数完整列表

### 参数统计
- **参数总数**: 19
- **文档来源**: 01_CheckStreamStats.html
- **作者**: zhouyuanhui 24755

### 参数详情表

| 参数名 | 类型 | 必选/可选 | 说明 | 默认值 |
|  |:---|:---:|:---|:---|
| desc | str | ✅ 必选 | 检查项的描述信息，位置参数，字符串类型，必选 | 未指定 |
| stream | str | ✅ 必选 | 流名称，位置参数，字符串类型，必选, 示例 stream= "stream1" or stream ="stream1,stream2,stream3" 传多个... | 未指定 |
| rcv_rate rx_rate | int or str | ⚪ 可选 | 期望的接收速度(pps)，可选参数，整型。两个参数名称含义相同；示例 rcv_rate = 100 or rcv_rate = "100,200,300" 传多... | 未指定 |
| tx_rate | int or str | ⚪ 可选 | 期望的发送速度(pps)，可选参数，整型。取值格式与rcv_rate 同理 | 未指定 |
| tx_bps | int or str | ⚪ 可选 | 期望的发送速度(bps)，可选参数，整型。取值格式与rcv_rate 同理 | 未指定 |
| rcv_bps rx_bps | int or str | ⚪ 可选 | 期望的接收速度(bps)，可选参数，整型。两个参数名称含义相同，取值格式与rcv_rate 同理 | 未指定 |
| rcv_bps_l1 rx_bps_l1 | int or str | ⚪ 可选 | 期望的l1接收速度(bps)，可选参数，整型。两个参数名称含义相同，取值格式与rcv_rate 同理 | 未指定 |
| tx_bps_l1 | int or str | ⚪ 可选 | 期望的l1发送速度(bps)，可选参数，整型。取值格式与rcv_rate 同理 | 未指定 |
| rcv_pkt rx_pkt | int or str | ⚪ 可选 | 期望的接收数量，可选参数，整型。两个参数名称含义相同，取值格式与rcv_rate 同理 | 未指定 |
| tx_pkt | int or str | ⚪ 可选 | 期望的发送数量，可选参数，整型。取值格式与rcv_rate 同理 | 未指定 |
| drop_pkt | int or str | ⚪ 可选 | 期望的丢包数量，可选参数，整型。取值格式与rcv_rate 同理 | 未指定 |
| drop_rate | str | ⚪ 可选 | 期望的丢包率，可选参数，百分比写法，字符串类型，如5%。取值格式与rcv_rate 同理 | 未指定 |
| tx_error rx_error | int or str | ⚪ 可选 | 期望的错误报文数量，可选参数，整型，分别代表发送和接收的错误报文数量，取值格式与rcv_rate 同理 | 未指定 |
| rcv_uti tx_uti rx_uti | str | ⚪ 可选 | 期望的流量带宽，可选参数，必须为百分比写法，字符串类型，默认10%，取值格式与rcv_rate 同理 | 10% |
| rcv_bytes_rate rx_bytes_rate | int or str | ⚪ 可选 | 期望的接收速度，可选参数，整型。两个参数名称含义相同，取值格式与rcv_rate 同理 | 未指定 |
| tx_bytes_rate | int or str | ⚪ 可选 | 期望的发送速度，可选参数，整型。取值格式与rcv_rate 同理 | 未指定 |
| errors | int | ⚪ 可选 | 允许的偏差值，可选参数，整形，默认值为0，当采用百分比时，可指定为字符串类型，例如10%，代表偏差在正负10%以内都算正确 | 0 |
| stop_max_attempt | int | ⚪ 可选 | 最大检查次数，如果检查结果正确则提前跳出，默认为1 | 1 |
| wait_fixed | int | ⚪ 可选 | 检查两次检查的间隔时间，单位为秒， 默认为0 | 0 |

## 参数详细说明

### 1. desc

**类型**: `str`

**说明**: 检查项的描述信息，位置参数，字符串类型，必选

**默认值**: `未指定`

---

### 2. stream

**类型**: `str`

**说明**: 流名称，位置参数，字符串类型，必选, 示例 stream= “stream1” or stream =”stream1,stream2,stream3” 传多个流量名时以”，“分割

**默认值**: `未指定`

---

### 3. rcv_rate rx_rate

**类型**: `int or str`

**说明**: 期望的接收速度(pps)，可选参数，整型。两个参数名称含义相同；示例 rcv_rate = 100 or rcv_rate = "100,200,300" 传多个速率时时以"，"分割

**默认值**: `未指定`

---

### 4. tx_rate

**类型**: `int or str`

**说明**: 期望的发送速度(pps)，可选参数，整型。取值格式与rcv_rate 同理

**默认值**: `未指定`

---

### 5. tx_bps

**类型**: `int or str`

**说明**: 期望的发送速度(bps)，可选参数，整型。取值格式与rcv_rate 同理

**默认值**: `未指定`

---

### 6. rcv_bps rx_bps

**类型**: `int or str`

**说明**: 期望的接收速度(bps)，可选参数，整型。两个参数名称含义相同，取值格式与rcv_rate 同理

**默认值**: `未指定`

---

### 7. rcv_bps_l1 rx_bps_l1

**类型**: `int or str`

**说明**: 期望的l1接收速度(bps)，可选参数，整型。两个参数名称含义相同，取值格式与rcv_rate 同理

**默认值**: `未指定`

---

### 8. tx_bps_l1

**类型**: `int or str`

**说明**: 期望的l1发送速度(bps)，可选参数，整型。取值格式与rcv_rate 同理

**默认值**: `未指定`

---

### 9. rcv_pkt rx_pkt

**类型**: `int or str`

**说明**: 期望的接收数量，可选参数，整型。两个参数名称含义相同，取值格式与rcv_rate 同理

**默认值**: `未指定`

---

### 10. tx_pkt

**类型**: `int or str`

**说明**: 期望的发送数量，可选参数，整型。取值格式与rcv_rate 同理

**默认值**: `未指定`

---

### 11. drop_pkt

**类型**: `int or str`

**说明**: 期望的丢包数量，可选参数，整型。取值格式与rcv_rate 同理

**默认值**: `未指定`

---

### 12. drop_rate

**类型**: `str`

**说明**: 期望的丢包率，可选参数，百分比写法，字符串类型，如5%。取值格式与rcv_rate 同理

**默认值**: `未指定`

---

### 13. tx_error rx_error

**类型**: `int or str`

**说明**: 期望的错误报文数量，可选参数，整型，分别代表发送和接收的错误报文数量，取值格式与rcv_rate 同理

**默认值**: `未指定`

---

### 14. rcv_uti tx_uti rx_uti

**类型**: `str`

**说明**: 期望的流量带宽，可选参数，必须为百分比写法，字符串类型，默认10%，取值格式与rcv_rate 同理

**默认值**: `10%`

---

### 15. rcv_bytes_rate rx_bytes_rate

**类型**: `int or str`

**说明**: 期望的接收速度，可选参数，整型。两个参数名称含义相同，取值格式与rcv_rate 同理

**默认值**: `未指定`

---

### 16. tx_bytes_rate

**类型**: `int or str`

**说明**: 期望的发送速度，可选参数，整型。取值格式与rcv_rate 同理

**默认值**: `未指定`

---

### 17. errors

**类型**: `int`

**说明**: 允许的偏差值，可选参数，整形，默认值为0，当采用百分比时，可指定为字符串类型，例如10%，代表偏差在正负10%以内都算正确

**默认值**: `0`

---

### 18. stop_max_attempt

**类型**: `int`

**说明**: 最大检查次数，如果检查结果正确则提前跳出，默认为1

**默认值**: `1`

---

### 19. wait_fixed

**类型**: `int`

**说明**: 检查两次检查的间隔时间，单位为秒， 默认为0

**默认值**: `0`

---

## Python示例

```python
未找到Python示例
```

## 使用说明

### 参数传递方式
1. **字典方式**（推荐）:
```python
args = {
    "参数名1": 值1,
    "参数名2": 值2,
}
result = obj.01_CheckStreamStats(**args)
```

2. **直接传参方式**:
```python
result = obj.01_CheckStreamStats(参数名1=值1, 参数名2=值2)
```

### 注意事项
1. 请根据实际需求选择必选参数
2. 可选参数如不指定，将使用默认值
3. 参数类型必须匹配，否则可能导致错误
4. 建议使用字典方式传参，便于代码维护

## 文档信息
- **源文档**: 01_CheckStreamStats.html
- **生成时间**: 2026-04-25 12:21:23
- **参数完整性**: ✅ 完整（19个参数）
- **修复说明**: 修正了13个可选参数的默认值（从"可选"改为"未指定"）
