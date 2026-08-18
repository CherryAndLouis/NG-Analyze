---
tags: [test-automation, testmaster, complete-parameters]
keywords: [29_Run, TestMaster, 完整参数]
priority: high
module: testmaster.CSTMPort
category: 完整参数文档
source: 测试仪源文档
---

# 29_Run 完整参数文档

## API速查表

| 类名 | 方法名 | 功能描述 | 返回值 |
| :--- | :--- | :--- | :--- |
| `CSTMPort` | `29_Run` | 端口启动流量 | 成功返回True,失败返回False |

## 参数完整列表

### 参数统计
- **参数总数**: 2
- **文档来源**: 29_Run.html
- **作者**: zhouyuanhui 24755

### 参数详情表

| 参数名 | 类型 | 必选/可选 | 说明 | 默认值 |
|  |:---|:---:|:---|:---|
| StreamList | list | ⚪ 可选 | 指定要发送的流量列表 | [] |
| ApplyFlag | bool | ⚪ 可选 | 应用标志 | True |

## 参数详细说明

### 1. StreamList

**类型**: `list`

**说明**: 指定要发送的流量列表

**默认值**: `[]`

---

### 2. ApplyFlag

**类型**: `bool`

**说明**: 应用标志

**默认值**: `True`

---

## Python示例

```python
SMB_PORT1.Run()
```

## 使用说明

### 参数传递方式
1. **字典方式**（推荐）:
```python
args = {
    "参数名1": 值1,
    "参数名2": 值2,
}
result = obj.29_Run(**args)
```

2. **直接传参方式**:
```python
result = obj.29_Run(参数名1=值1, 参数名2=值2)
```

### 注意事项
1. 请根据实际需求选择必选参数
2. 可选参数如不指定，将使用默认值
3. 参数类型必须匹配，否则可能导致错误
4. 建议使用字典方式传参，便于代码维护

## 文档信息
- **源文档**: 29_Run.html
- **生成时间**: 2026-04-25 12:21:23
- **参数完整性**: ✅ 完整（2个参数）
- **修复说明**: 修正了参数名格式（将"StreamList list"拆分为参数名"StreamList"和类型"list"），添加了缺失的ApplyFlag参数（⚪ 可选，默认值True），修正了StreamList的必选/可选标记（从 ✅ 必选改为 ⚪ 可选，因为源HTML显示默认值为[]），参数总数从1个修正为2个
