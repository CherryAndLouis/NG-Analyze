---
tags: [test-automation, testmaster, complete-parameters]
keywords: [16_DeleteStream, TestMaster, 完整参数]
priority: high
module: testmaster.CSTMPort
category: 完整参数文档
source: 测试仪源文档
---

# 16_DeleteStream 完整参数文档

## API速查表

| 类名 | 方法名 | 功能描述 | 返回值 |
| :--- | :--- | :--- | :--- |
| `CSTMPort` | `16_DeleteStream` | 删除指定流量 | 成功返回True,失败返回False |

## 参数完整列表

### 参数统计
- **参数总数**: 3
- **文档来源**: 16_DeleteStream.html
- **作者**: zhouyuanhui 24755

### 参数详情表

| 参数名 | 类型 | 必选/可选 | 说明 | 默认值 |
|  |:---|:---:|:---|:---|
| minIndex | int | ⚪ 可选 | 流的序号,可以为大于等于1的数字,也可以为创建流时的流或组的名称 | 未指定 |
| maxIndex | int | ⚪ 可选 | 流的序号,当minIndex为数值时有效,指定删除流的范围 | 未指定 |
| streamNameList | list | ⚪ 可选 | 流名称的列表 | 未指定 |

## 参数详细说明

### 1. minIndex

**类型**: `int`

**说明**: 流的序号,可以为大于等于1的数字,也可以为创建流时的流或组的名称

**默认值**: `未指定`

---

### 2. maxIndex

**类型**: `int`

**说明**: 流的序号,当minIndex为数值时有效,指定删除流的范围

**默认值**: `未指定`

---

### 3. streamNameList

**类型**: `list`

**说明**: 流名称的列表

**默认值**: `未指定`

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
result = obj.16_DeleteStream(**args)
```

2. **直接传参方式**:
```python
result = obj.16_DeleteStream(参数名1=值1, 参数名2=值2)
```

### 注意事项
1. 请根据实际需求选择必选参数
2. 可选参数如不指定，将使用默认值
3. 参数类型必须匹配，否则可能导致错误
4. 建议使用字典方式传参，便于代码维护

## 文档信息
- **源文档**: 16_DeleteStream.html
- **生成时间**: 2026-04-25 12:21:24
- **参数完整性**: ✅ 完整（3个参数）
- **修复说明**: 修正了所有参数的必选/可选标记（minIndex、maxIndex、streamNameList 从 ✅ 必选改为 ⚪ 可选），因为函数支持多种调用方式（按名称删除、按索引删除、按范围删除），使用时根据场景选择参数即可
