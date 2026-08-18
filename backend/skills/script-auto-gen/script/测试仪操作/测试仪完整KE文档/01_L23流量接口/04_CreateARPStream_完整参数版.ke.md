---
tags: [test-automation, testmaster, complete-parameters]
keywords: [04_CreateARPStream, TestMaster, 完整参数]
priority: high
module: testmaster.CSTMPort
category: 完整参数文档
source: 测试仪源文档
---

# 04_CreateARPStream 完整参数文档

## API速查表

| 类名 | 方法名 | 功能描述 | 返回值 |
| :--- | :--- | :--- | :--- |
| `CSTMPort` | `04_CreateARPStream` | 创建一条ARP数据流 | 成功返回True,失败返回False |

## 参数完整列表

### 参数统计
- **参数总数**: 10
- **文档来源**: 04_CreateARPStream.html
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
| ArpType | int | ⚪ 可选 | arp数据流的类型,1 请求,2响应，默认为1 | 1 |
| ArpSrcMac | str | ✅ 必选 | IP数据流的源的MAC地址(格式为H.H.H) | 未指定 |
| ArpDesMac | str | ✅ 必选 | IP数据流的目的MAC地址(格式为H.H.H) | 未指定 |
| ArpSrcIP | str | ✅ 必选 | IP数据流的源的IP地址(格式为X.X.X.X) | 未指定 |
| ArpDesIP | str | ✅ 必选 | IP数据流的目的IP地址(格式为X.X.X.X) | 未指定 |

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

### 6. ArpType

**类型**: `int`

**说明**: arp数据流的类型,1 请求,2响应，默认为1

**默认值**: `1`

---

### 7. ArpSrcMac

**类型**: `str`

**说明**: IP数据流的源的MAC地址(格式为H.H.H)

**默认值**: `未指定`

---

### 8. ArpDesMac

**类型**: `str`

**说明**: IP数据流的目的MAC地址(格式为H.H.H)

**默认值**: `未指定`

---

### 9. ArpSrcIP

**类型**: `str`

**说明**: IP数据流的源的IP地址(格式为X.X.X.X)

**默认值**: `未指定`

---

### 10. ArpDesIP

**类型**: `str`

**说明**: IP数据流的目的IP地址(格式为X.X.X.X)

**默认值**: `未指定`

---

## Python示例

```python
SMB_PORT1.CreateARPStream(TxMode='L3_CONTINUOUS_MODE', ArpDesMac='ffff.ffff.ffff', ArpSrcMac='1-1-1', ArpDesIP='2.2.2.2', ArpSrcIP='1.1.1.1')
```

## 使用说明

### 参数传递方式
1. **字典方式**（推荐）:
```python
args = {
    "参数名1": 值1,
    "参数名2": 值2,
}
result = obj.04_CreateARPStream(**args)
```

2. **直接传参方式**:
```python
result = obj.04_CreateARPStream(参数名1=值1, 参数名2=值2)
```

### 注意事项
1. 请根据实际需求选择必选参数
2. 可选参数如不指定，将使用默认值
3. 参数类型必须匹配，否则可能导致错误
4. 建议使用字典方式传参，便于代码维护

## 文档信息
- **源文档**: 04_CreateARPStream.html
- **生成时间**: 2026-04-25 12:21:23
- **参数完整性**: ✅ 完整（10个参数）
- **修复说明**: 修正了TxMode的默认值格式（去除多余的冒号，从"L3_CONTINUOUS_MODE:"改为"L3_CONTINUOUS_MODE"）
