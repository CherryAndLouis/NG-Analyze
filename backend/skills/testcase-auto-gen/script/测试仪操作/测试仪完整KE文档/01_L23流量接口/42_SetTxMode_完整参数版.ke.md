---
tags: [test-automation, testmaster, complete-parameters]
keywords: [42_SetTxMode, TestMaster, 完整参数]
priority: high
module: testmaster.CSTMPort
category: 完整参数文档
source: 测试仪源文档
---

# 42_SetTxMode 完整参数文档

## API速查表

| 类名 | 方法名 | 功能描述 | 返回值 |
| :--- | :--- | :--- | :--- |
| `CSTMPort` | `42_SetTxMode` | 设置数据流发送模式 | 成功返回True,失败返回False |

## 参数完整列表

### 参数统计
- **参数总数**: 6
- **文档来源**: 42_SetTxMode.html
- **作者**: zhouyuanhui 24755

### 参数详情表

| 参数名 | 类型 | 必选/可选 | 说明 | 默认值 |
|  |:---|:---:|:---|:---|
| TxMode | str | ⚪ 可选 | 数据流的发送方式, 默认为L3_CONTINUOUS_MODE | L3_CONTINUOUS_MODE |
| BurstCount | int | ⚪ 可选 | 报文突发次数,默认值为0 | 0 |
| InterBurstGap | int | ⚪ 可选 | 突发间隔,默认值为0 | 0 |
| InterBurstGapScale | int | ⚪ 可选 | 突发间隔单位:0–bytes,1–ns,2–us,3–ms,默认值为0 | 0 |
| MultiBurstCount | int | ⚪ 可选 | 多次突发次数,默认值为0 | 0 |
| SchedulingMode | str | ⚪ 可选 | 调度模式，port\|rate，默认portbased模式 | portbased模式 |

## 参数详细说明

### 1. TxMode

**类型**: `str`

**说明**: 数据流的发送方式, 默认为L3_CONTINUOUS_MODE

**默认值**: `L3_CONTINUOUS_MODE`

---

### 2. BurstCount

**类型**: `int`

**说明**: 报文突发次数,默认值为0

**默认值**: `0`

---

### 3. InterBurstGap

**类型**: `int`

**说明**: 突发间隔,默认值为0

**默认值**: `0`

---

### 4. InterBurstGapScale

**类型**: `int`

**说明**: 突发间隔单位:0–bytes,1–ns,2–us,3–ms,默认值为0

**默认值**: `0`

---

### 5. MultiBurstCount

**类型**: `int`

**说明**: 多次突发次数,默认值为0

**默认值**: `0`

---

### 6. SchedulingMode

**类型**: `str`

**说明**: 调度模式，port|rate，默认portbased模式

**默认值**: `portbased模式`

---

## Python示例

```python
SMB_PORT1.SetTxMode(TxMode='L3_CONTINUOUS_MODE')
```

## 使用说明

### 参数传递方式
1. **字典方式**（推荐）:
```python
args = {
    "参数名1": 值1,
    "参数名2": 值2,
}
result = obj.42_SetTxMode(**args)
```

2. **直接传参方式**:
```python
result = obj.42_SetTxMode(参数名1=值1, 参数名2=值2)
```

### 注意事项
1. 请根据实际需求选择必选参数
2. 可选参数如不指定，将使用默认值
3. 参数类型必须匹配，否则可能导致错误
4. 建议使用字典方式传参，便于代码维护

## 文档信息
- **源文档**: 42_SetTxMode.html
- **生成时间**: 2026-04-25 12:21:24
- **参数完整性**: ✅ 完整（6个参数）
- **修复说明**: 修正了TxMode的默认值描述（去除多余的冒号）
