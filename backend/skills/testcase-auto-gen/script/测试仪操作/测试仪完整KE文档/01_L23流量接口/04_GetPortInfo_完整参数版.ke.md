---
tags: [test-automation, testmaster, complete-parameters]
keywords: [04_GetPortInfo, TestMaster, 完整参数]
priority: high
module: testmaster.CSTMPort
category: 完整参数文档
source: 测试仪源文档
---

# 04_GetPortInfo 完整参数文档

## API速查表

| 类名 | 方法名 | 功能描述 | 返回值 |
| :--- | :--- | :--- | :--- |
| `CSTMPort` | `04_GetPortInfo` | 获取端口计数 | 未找到返回值说明 |

## 参数完整列表

### 参数统计
- **参数总数**: 11
- **文档来源**: 04_GetPortInfo.html
- **作者**: zhouyuanhui 24755

### 参数详情表

| 参数名 | 类型 | 必选/可选 | 说明 | 默认值 |
|  |:---|:---:|:---|:---|
| RcvPkt | str | ✅ 必选 | 接收报文总数 | 未指定 |
| TmtPkt | str | ✅ 必选 | 发送的报文总数 | 未指定 |
| RcvTrig | str | ✅ 必选 | 接收过滤报文总数 | 未指定 |
| RcvTrigRate | str | ✅ 必选 | 接收过滤报文速率 | 未指定 |
| RcvTrigByte | str | ✅ 必选 | 接收过滤报文Byte总数 | 未指定 |
| RcvByte | str | ✅ 必选 | 接收Byte总数 | 未指定 |
| RcvByteRate | str | ✅ 必选 | 接收Byte报文速率 | 未指定 |
| RcvPktRate | str | ✅ 必选 | 接收报文速率 | 未指定 |
| TmtPktRate | str | ✅ 必选 | 发送报文速率 | 未指定 |
| TxSigPKt | str | ✅ 必选 | 发送带sig标记的报文 | 未指定 |
| RxSigPKt | str | ✅ 必选 | 接收带sig标记的报文 | 未指定 |

## 参数详细说明

### 1. RcvPkt

**类型**: `str`

**说明**: 接收报文总数

**默认值**: `未指定`

---

### 2. TmtPkt

**类型**: `str`

**说明**: 发送的报文总数

**默认值**: `未指定`

---

### 3. RcvTrig

**类型**: `str`

**说明**: 接收过滤报文总数

**默认值**: `未指定`

---

### 4. RcvTrigRate

**类型**: `str`

**说明**: 接收过滤报文速率

**默认值**: `未指定`

---

### 5. RcvTrigByte

**类型**: `str`

**说明**: 接收过滤报文Byte总数

**默认值**: `未指定`

---

### 6. RcvByte

**类型**: `str`

**说明**: 接收Byte总数

**默认值**: `未指定`

---

### 7. RcvByteRate

**类型**: `str`

**说明**: 接收Byte报文速率

**默认值**: `未指定`

---

### 8. RcvPktRate

**类型**: `str`

**说明**: 接收报文速率

**默认值**: `未指定`

---

### 9. TmtPktRate

**类型**: `str`

**说明**: 发送报文速率

**默认值**: `未指定`

---

### 10. TxSigPKt

**类型**: `str`

**说明**: 发送带sig标记的报文

**默认值**: `未指定`

---

### 11. RxSigPKt

**类型**: `str`

**说明**: 接收带sig标记的报文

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
result = obj.04_GetPortInfo(**args)
```

2. **直接传参方式**:
```python
result = obj.04_GetPortInfo(参数名1=值1, 参数名2=值2)
```

### 注意事项
1. 请根据实际需求选择必选参数
2. 可选参数如不指定，将使用默认值
3. 参数类型必须匹配，否则可能导致错误
4. 建议使用字典方式传参，便于代码维护

## 文档信息
- **源文档**: 04_GetPortInfo.html
- **生成时间**: 2026-04-25 12:21:24
- **参数完整性**: ✅ 完整（11个参数）
- **修复说明**: 删除了伪参数"成功返回result"（这是出参不是入参），修正了TxSigPKt和RxSigPKt的参数名格式（去除类型后缀":str"）和类型（从"未指定类型"改为str），修正了参数总数（从12改为11）
