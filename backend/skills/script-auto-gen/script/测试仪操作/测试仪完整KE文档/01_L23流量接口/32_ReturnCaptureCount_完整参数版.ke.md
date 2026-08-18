---
tags: [test-automation, testmaster, complete-parameters]
keywords: [32_ReturnCaptureCount, TestMaster, 完整参数]
priority: high
module: testmaster.CSTMPort
category: 完整参数文档
source: 测试仪源文档
---

# 32_ReturnCaptureCount 完整参数文档

## API速查表

| 类名 | 方法名 | 功能描述 | 返回值 |
| :--- | :--- | :--- | :--- |
| `CSTMPort` | `32_ReturnCaptureCount` | 返回捕获到的报文个数 | 返回捕获到的报文个数，失败返回False |

## 参数完整列表

### 参数统计
- **参数总数**: 0
- **文档来源**: 32_ReturnCaptureCount.html
- **作者**: zhouyuanhui 24755

### 参数详情表

| 参数名 | 类型 | 必选/可选 | 说明 | 默认值 |
|  |:---|:---:|:---|:---|

## 参数详细说明

## Python示例

```python
SMB_PORT1.ReturnCaptureCount()
```

## 使用说明

### 参数传递方式
1. **字典方式**（推荐）:
```python
args = {
    "参数名1": 值1,
    "参数名2": 值2,
}
result = obj.32_ReturnCaptureCount(**args)
```

2. **直接传参方式**:
```python
result = obj.32_ReturnCaptureCount(参数名1=值1, 参数名2=值2)
```

### 注意事项
1. 请根据实际需求选择必选参数
2. 可选参数如不指定，将使用默认值
3. 参数类型必须匹配，否则可能导致错误
4. 建议使用字典方式传参，便于代码维护

## 文档信息
- **源文档**: 32_ReturnCaptureCount.html
- **生成时间**: 2026-04-25 12:16:51
- **参数完整性**: ✅ 完整（0个参数）
