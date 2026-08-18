---
tags: [test-automation, testmaster, complete-parameters]
keywords: [28_ReturnCapturePkt, TestMaster, 完整参数]
priority: high
module: testmaster.CSTMPort
category: 完整参数文档
source: 测试仪源文档
---

# 28_ReturnCapturePkt 完整参数文档

## API速查表

| 类名 | 方法名 | 功能描述 | 返回值 |
| :--- | :--- | :--- | :--- |
| `CSTMPort` | `28_ReturnCapturePkt` | 返回指定的捕获报文 | 成功返回索引值对应的报文,失败返回False |

## 参数完整列表

### 参数统计
- **参数总数**: 1
- **文档来源**: 28_ReturnCapturePkt.html
- **作者**: zhouyuanhui 24755

### 参数详情表

| 参数名 | 类型 | 必选/可选 | 说明 | 默认值 |
|  |:---|:---:|:---|:---|
| PktIndex | int | ✅ 必选 | 捕获报文的索引号(从0开始) | 未指定 |

## 参数详细说明

### 1. PktIndex

**类型**: `int`

**说明**: 捕获报文的索引号(从0开始)

**默认值**: `未指定`

---

## Python示例

```python
SMB_PORT1.ReturnCapturePkt(PktIndex=1)
```

## 使用说明

### 参数传递方式
1. **字典方式**（推荐）:
```python
args = {
    "参数名1": 值1,
    "参数名2": 值2,
}
result = obj.28_ReturnCapturePkt(**args)
```

2. **直接传参方式**:
```python
result = obj.28_ReturnCapturePkt(参数名1=值1, 参数名2=值2)
```

### 注意事项
1. 请根据实际需求选择必选参数
2. 可选参数如不指定，将使用默认值
3. 参数类型必须匹配，否则可能导致错误
4. 建议使用字典方式传参，便于代码维护

## 文档信息
- **源文档**: 28_ReturnCapturePkt.html
- **生成时间**: 2026-04-25 12:21:23
- **参数完整性**: ✅ 完整（1个参数）
