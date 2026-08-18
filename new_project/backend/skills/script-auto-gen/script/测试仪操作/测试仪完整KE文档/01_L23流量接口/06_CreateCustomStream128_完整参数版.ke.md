---
tags: [test-automation, testmaster, complete-parameters]
keywords: [06_CreateCustomStream128, TestMaster, 完整参数]
priority: high
module: testmaster.CSTMPort
category: 完整参数文档
source: 测试仪源文档
---

# 06_CreateCustomStream128 完整参数文档

## API速查表

| 类名 | 方法名 | 功能描述 | 返回值 |
| :--- | :--- | :--- | :--- |
| `CSTMPort` | `06_CreateCustomStream128` | 创建一条自定义数据流 | 成功返回True,失败返回False |

## 参数完整列表

### 参数统计
- **参数总数**: 15
- **文档来源**: 06_CreateCustomStream128.html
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
| ProHeader | str | ✅ 必选 | 该自定义数据流的协议头(str结构,每个元素为一个字节,小于等于64个字节) | 未指定 |
| PortSpeed | int | ⚪ 可选 | 端口速率，默认值100，当前该值不生效 | 100 |
| Id | int | ✅ 必选 | 索引, 取值为: 1,2,3,4….,无个数限制 | 未指定 |
| Mode | str | ✅ 必选 | 可变域的变化模式 | 未指定 |
| Range | int | ✅ 必选 | 可变域的最长字节长度,长度为1、2、4字节,超过4字节自动处理为4字节 | 未指定 |
| Offset | int | ✅ 必选 | 可变域的字节偏移量(0开始) | 未指定 |
| Data | str | ✅ 必选 | 可变域的内容, 格式为十六进制的字符串,长度与Range相关,例如: “00 00 00 01” ,传入string格式 | 未指定 |
| DataCount | int | ✅ 必选 | 可变域变化个数 | 未指定 |
| Step | int | ⚪ 可选 | 可变域变化步长,默认为1 | 1 |
| 写法举例：  ModifierList=[[1,”2”,1,15,”01”,255]]或ModifierList=[(1,”HVFD_INCR”,1,15,”01”,255)] | 未指定类型 | ✅ 必选 | #id为1,变化模式为increment,1为变化字节长度,偏移量为15变化的是VlanID,{01}为起始变化VlanID,255代表变化个数为255 | 未指定 |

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

**说明**: 数据流的发送方式, 默认为L3_CONTINUOUS_MODE:

**默认值**: `L3_CONTINUOUS_MODE:`

---

### 5. BurstCount

**类型**: `int`

**说明**: 当TxMode设置为突发方式时,该IP数据流每次突发的报文个数
当TxMode设置为连续方式时,这个值可以随意,将被忽略掉,一般设置为0

**默认值**: `未指定`

---

### 6. ProHeader

**类型**: `str`

**说明**: 该自定义数据流的协议头(str结构,每个元素为一个字节,小于等于64个字节)

**默认值**: `未指定`

---

### 7. PortSpeed

**类型**: `int`

**说明**: 端口速率，默认值100，当前该值不生效

**默认值**: `100`

---

### 8. Id

**类型**: `int`

**说明**: 索引, 取值为: 1,2,3,4….,无个数限制

**默认值**: `未指定`

---

### 9. Mode

**类型**: `str`

**说明**: 可变域的变化模式

**默认值**: `未指定`

---

### 10. Range

**类型**: `int`

**说明**: 可变域的最长字节长度,长度为1、2、4字节,超过4字节自动处理为4字节

**默认值**: `未指定`

---

### 11. Offset

**类型**: `int`

**说明**: 可变域的字节偏移量(0开始)

**默认值**: `未指定`

---

### 12. Data

**类型**: `str`

**说明**: 可变域的内容, 格式为十六进制的字符串,长度与Range相关,例如: “00 00 00 01” ,传入string格式

**默认值**: `未指定`

---

### 13. DataCount

**类型**: `int`

**说明**: 可变域变化个数

**默认值**: `未指定`

---

### 14. Step

**类型**: `int`

**说明**: 可变域变化步长,默认为1

**默认值**: `1`

---

### 15. 写法举例：  ModifierList=[[1,”2”,1,15,”01”,255]]或ModifierList=[(1,”HVFD_INCR”,1,15,”01”,255)]

**类型**: `未指定类型`

**说明**: #id为1,变化模式为increment,1为变化字节长度,偏移量为15变化的是VlanID,{01}为起始变化VlanID,255代表变化个数为255

**默认值**: `未指定`

---

## Python示例

```python
SMB_PORT1.CreateCustomStream128(FrameRate=1,TxMode='L3_SINGLE_BURST_MODE',BurstCount=1, ProHeader="FF FF FF FF FF FF 00 00  00 00 00 01 08 00 45 00 00 22 00 01 00 00 40 00 74 D6 01 01 01 01 02 02 02 02 FF FF FF FF FF FF  00 00 00 00 00 01 90 00")
```

## 使用说明

### 参数传递方式
1. **字典方式**（推荐）:
```python
args = {
    "参数名1": 值1,
    "参数名2": 值2,
}
result = obj.06_CreateCustomStream128(**args)
```

2. **直接传参方式**:
```python
result = obj.06_CreateCustomStream128(参数名1=值1, 参数名2=值2)
```

### 注意事项
1. 请根据实际需求选择必选参数
2. 可选参数如不指定，将使用默认值
3. 参数类型必须匹配，否则可能导致错误
4. 建议使用字典方式传参，便于代码维护

## 文档信息
- **源文档**: 06_CreateCustomStream128.html
- **生成时间**: 2026-04-25 12:21:23
- **参数完整性**: ✅ 完整（15个参数）
