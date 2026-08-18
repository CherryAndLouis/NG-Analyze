---
tags: [test-automation, testmaster, complete-parameters]
keywords: [37_SetPausePkt, TestMaster, 完整参数]
priority: high
module: testmaster.CSTMPort
category: 完整参数文档
source: 测试仪源文档
---

# 37_SetPausePkt 完整参数文档

## API速查表

| 类名 | 方法名 | 功能描述 | 返回值 |
| :--- | :--- | :--- | :--- |
| `CSTMPort` | `37_SetPausePkt` | 创建PAUSE报文 | 成功返回True,失败返回False |

## 参数完整列表

### 参数统计
- **参数总数**: 3
- **文档来源**: 37_SetPausePkt.html
- **作者**: zhouyuanhui 24755

### 参数详情表

| 参数名 | 类型 | 必选/可选 | 说明 | 默认值 |
|  |:---|:---:|:---|:---|
| PacketLen | int | ✅ 必选 | PAUSE帧长(不含CRC) | 未指定 |
| Address | str | ⚪ 可选 | 流控帧的Address值(格式为H.H.H)(可选，缺省是0180.c200.0001) | 0180.c200.0001 |
| SlotTimes | int | ⚪ 可选 | 流控帧的SlotTimes值(可选，缺省是1000) | 1000 |

## 参数详细说明

### 1. PacketLen

**类型**: `int`

**说明**: PAUSE帧长(不含CRC)

**默认值**: `未指定`

---

### 2. Address

**类型**: `str`

**说明**: 流控帧的Address值(格式为H.H.H)(可选，缺省是0180.c200.0001)

**默认值**: `0180.c200.0001`

---

### 3. SlotTimes

**类型**: `int`

**说明**: 流控帧的SlotTimes值(可选，缺省是1000)

**默认值**: `1000`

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
result = obj.37_SetPausePkt(**args)
```

2. **直接传参方式**:
```python
result = obj.37_SetPausePkt(参数名1=值1, 参数名2=值2)
```

### 注意事项
1. 请根据实际需求选择必选参数
2. 可选参数如不指定，将使用默认值
3. 参数类型必须匹配，否则可能导致错误
4. 建议使用字典方式传参，便于代码维护

## 文档信息
- **源文档**: 37_SetPausePkt.html
- **生成时间**: 2026-04-25 12:21:23
- **参数完整性**: ✅ 完整（3个参数）
- **修复说明**: 修正了所有参数的类型（PacketLen从"未指定类型"改为int，Address从"未指定类型"改为str，SlotTimes从"未指定类型"改为int），修正了Address和SlotTimes的默认值（从"可选"改为实际默认值"0180.c200.0001"和"1000"）
