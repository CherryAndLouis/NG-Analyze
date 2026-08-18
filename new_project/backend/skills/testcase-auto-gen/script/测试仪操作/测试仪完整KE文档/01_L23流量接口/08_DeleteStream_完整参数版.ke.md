---
tags: [test-automation, testmaster, complete-parameters]
keywords: [08_DeleteStream, TestMaster, 完整参数]
priority: high
module: testmaster.CSTMPort
category: 完整参数文档
source: 测试仪源文档
---

# 08_DeleteStream 完整参数文档

## API速查表

| 类名 | 方法名 | 功能描述 | 返回值 |
| :--- | :--- | :--- | :--- |
| `CSTMPort` | `08_DeleteStream` | 删除指定流量 | 成功返回True,失败返回False |

## 参数完整列表

### 参数统计
- **参数总数**: 3
- **文档来源**: 08_DeleteStream.html
- **作者**: zhouyuanhui 24755

### 参数详情表

| 参数名 | 类型 | 必选/可选 | 说明 | 默认值 |
|  |:---|:---:|:---|:---|
| minIndex | int or str | ⚪ 可选 | 流的序号(>=1)或流/组名称，与streamNameList二选一 | 未指定 |
| maxIndex | int | ⚪ 可选 | 流的序号，当minIndex为数值时有效，指定删除流的范围 | 未指定 |
| streamNameList | list | ⚪ 可选 | 流名称的列表，与minIndex二选一 | 未指定 |

## 参数详细说明

### 1. minIndex

**类型**: `int or str`

**说明**: 流的序号(>=1)或流/组名称，与streamNameList二选一

**默认值**: `未指定`

---

### 2. maxIndex

**类型**: `int`

**说明**: 流的序号，当minIndex为数值时有效，指定删除流的范围

**默认值**: `未指定`

---

### 3. streamNameList

**类型**: `list`

**说明**: 流名称的列表，与minIndex二选一

**默认值**: `未指定`

---

**使用说明**：
- 按名称删除流：使用 streamNameList 参数
- 按序号删除单个流：使用 minIndex 参数
- 按序号删除多个流：使用 minIndex 和 maxIndex 参数

**注意**：minIndex 和 streamNameList 不能同时使用，必须二选一。

---

## Python示例

```python
SMB_PORT1.DeleteStream(streamNameList=["streamipv6","streamip"])
```

## 使用说明

### 参数传递方式
1. **字典方式**（推荐）:
```python
args = {
    "参数名1": 值1,
    "参数名2": 值2,
}
result = obj.08_DeleteStream(**args)
```

2. **直接传参方式**:
```python
result = obj.08_DeleteStream(参数名1=值1, 参数名2=值2)
```

### 注意事项
1. 请根据实际需求选择必选参数
2. 可选参数如不指定，将使用默认值
3. 参数类型必须匹配，否则可能导致错误
4. 建议使用字典方式传参，便于代码维护

## 文档信息
- **源文档**: 08_DeleteStream.html
- **生成时间**: 2026-04-25 12:21:23
- **参数完整性**: ✅ 完整（3个参数）
