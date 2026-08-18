---
tags: [test-automation, testmaster, complete-parameters]
keywords: [21_GetPortInfo, TestMaster, 完整参数]
priority: high
module: testmaster.CSTMPort
category: 完整参数文档
source: 测试仪源文档
---

# 21_GetPortInfo 完整参数文档

## API速查表

| 类名 | 方法名 | 功能描述 | 返回值 |
| :--- | :--- | :--- | :--- |
| `CSTMPort` | `21_GetPortInfo` | 获取端口计数 | 未找到返回值说明 |

## 参数完整列表

### 参数统计
- **参数总数**: 12
- **文档来源**: 21_GetPortInfo.html
- **作者**: zhouyuanhui 24755

### 参数详情表

| 参数名 | 类型 | 必选/可选 | 说明 | 默认值 |
|  |:---|:---:|:---|:---|
| *args | str | ⚪ 可选 | 端口统计项名称，可传入0-12个参数 | 未指定 |
| RcvPkt | str | ⚪ 可选 | 接收报文总数 | 未指定 |
| TmtPkt | str | ⚪ 可选 | 发送的报文总数 | 未指定 |
| RcvTrig | str | ⚪ 可选 | 接收过滤报文总数 | 未指定 |
| RcvTrigRate | str | ⚪ 可选 | 接收过滤报文速率 | 未指定 |
| RcvTrigByte | str | ⚪ 可选 | 接收过滤报文Byte总数 | 未指定 |
| RcvByte | str | ⚪ 可选 | 接收Byte总数 | 未指定 |
| RcvByteRate | str | ⚪ 可选 | 接收Byte报文速率 | 未指定 |
| RcvPktRate | str | ⚪ 可选 | 接收报文速率 | 未指定 |
| TmtPktRate | str | ⚪ 可选 | 发送报文速率 | 未指定 |
| TxSigPKt | str | ⚪ 可选 | 发送带sig标记的报文 | 未指定 |
| RxSigPKt | str | ⚪ 可选 | 接收带sig标记的报文 | 未指定 |
| 返回值 | list | ⚪ 可选 | 列表格式,该列表的值为入参对应的统计值，失败返回False | 未指定 |

## 参数详细说明

### 1. *args

**类型**: `str`

**说明**: 端口统计项名称，可传入0-12个参数。支持传入任意数量的统计项名称。

**默认值**: `未指定`

**示例**:
```python
# 获取单个统计项
RcvPktRate = SMB_PORT1.GetPortInfo("RcvPktRate")[0]

# 获取多个统计项
RcvPktRate,TmtPktRate = SMB_PORT1.GetPortInfo("RcvPktRate", "TmtPktRate")
```

---

### 2. RcvPkt

**类型**: `str`

**说明**: 接收报文总数

**默认值**: `未指定`

---

### 3. TmtPkt

**类型**: `str`

**说明**: 发送的报文总数

**默认值**: `未指定`

---

### 4. RcvTrig

**类型**: `str`

**说明**: 接收过滤报文总数

**默认值**: `未指定`

---

### 5. RcvTrigRate

**类型**: `str`

**说明**: 接收过滤报文速率

**默认值**: `未指定`

---

### 6. RcvTrigByte

**类型**: `str`

**说明**: 接收过滤报文Byte总数

**默认值**: `未指定`

---

### 7. RcvByte

**类型**: `str`

**说明**: 接收Byte总数

**默认值**: `未指定`

---

### 8. RcvByteRate

**类型**: `str`

**说明**: 接收Byte报文速率

**默认值**: `未指定`

---

### 9. RcvPktRate

**类型**: `str`

**说明**: 接收报文速率

**默认值**: `未指定`

---

### 10. TmtPktRate

**类型**: `str`

**说明**: 发送报文速率

**默认值**: `未指定`

---

### 11. TxSigPKt

**类型**: `str`

**说明**: 发送带sig标记的报文

**默认值**: `未指定`

---

### 12. RxSigPKt

**类型**: `str`

**说明**: 接收带sig标记的报文

**默认值**: `未指定`

---

### 13. 返回值

**类型**: `list`

**说明**: 列表格式,该列表的值为入参对应的统计值，失败返回False

**默认值**: `未指定`

---

## Python示例

```python
TmtPktRate,TmtPkt = SMB_PORT1.GetPortInfo("TmtPktRate","TmtPkt")
```

## 使用说明

### 参数传递方式
1. **字典方式**（推荐）:
```python
args = {
    "参数名1": 值1,
    "参数名2": 值2,
}
result = obj.21_GetPortInfo(**args)
```

2. **直接传参方式**:
```python
result = obj.21_GetPortInfo(参数名1=值1, 参数名2=值2)
```

### 注意事项
1. 请根据实际需求选择必选参数
2. 可选参数如不指定，将使用默认值
3. 参数类型必须匹配，否则可能导致错误
4. 建议使用字典方式传参，便于代码维护

## 文档信息
- **源文档**: 21_GetPortInfo.html
- **生成时间**: 2026-04-25 12:21:24
- **参数完整性**: ✅ 完整（12个参数）
