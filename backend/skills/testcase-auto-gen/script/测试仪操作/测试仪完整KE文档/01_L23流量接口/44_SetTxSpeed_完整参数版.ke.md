---
tags: [test-automation, testmaster, complete-parameters]
keywords: [44_SetTxSpeed, TestMaster, 完整参数]
priority: high
module: testmaster.CSTMPort
category: 完整参数文档
source: 测试仪源文档
---

# 44_SetTxSpeed 完整参数文档

## API速查表

| 类名 | 方法名 | 功能描述 | 返回值 |
| :--- | :--- | :--- | :--- |
| `CSTMPort` | `44_SetTxSpeed` | 设置数据流报文速率 | 成功返回True,失败返回False |

## 参数完整列表

### 参数统计
- **参数总数**: 3
- **文档来源**: 44_SetTxSpeed.html
- **作者**: zhouyuanhui 24755

### 参数详情表

| 参数名 | 类型 | 必选/可选 | 说明 | 默认值 |
|  |:---|:---:|:---|:---|
| Utilization | str | ✅ 必选 | 报文速率 | 未指定 |
| Mode | str | ✅ 必选 | 报文速率单位支持PktPerSec,Uti | 未指定 |
| SchedulingMode | str | ⚪ 可选 | 调度模式，port\|rate，默认portbased模式 | portbased模式 |

## 参数详细说明

### 1. Utilization

**类型**: `str`

**说明**: 报文速率

**默认值**: `未指定`

---

### 2. Mode

**类型**: `str`

**说明**: 报文速率单位支持PktPerSec,Uti

**默认值**: `未指定`

---

### 3. SchedulingMode

**类型**: `str`

**说明**: 调度模式，port|rate，默认portbased模式

**默认值**: `portbased模式`

---

## Python示例

```python
SMB_PORT1.SetTxSpeed(Utilization='50')
```

## 使用说明

### 参数传递方式
1. **字典方式**（推荐）:
```python
args = {
    "参数名1": 值1,
    "参数名2": 值2,
}
result = obj.44_SetTxSpeed(**args)
```

2. **直接传参方式**:
```python
result = obj.44_SetTxSpeed(参数名1=值1, 参数名2=值2)
```

### 注意事项
1. 请根据实际需求选择必选参数
2. 可选参数如不指定，将使用默认值
3. 参数类型必须匹配，否则可能导致错误
4. 建议使用字典方式传参，便于代码维护

## 文档信息
- **源文档**: 44_SetTxSpeed.html
- **生成时间**: 2026-04-25 12:21:23
- **参数完整性**: ✅ 完整（3个参数）
