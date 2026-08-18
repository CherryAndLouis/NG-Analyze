---
tags: [test-automation, testmaster, complete-parameters]
keywords: [47_StartCapture, TestMaster, 完整参数]
priority: high
module: testmaster.CSTMPort
category: 完整参数文档
source: 测试仪源文档
---

# 47_StartCapture 完整参数文档

## API速查表

| 类名 | 方法名 | 功能描述 | 返回值 |
| :--- | :--- | :--- | :--- |
| `CSTMPort` | `47_StartCapture` | 开始捕获包(并设置报文捕获模式) | 成功返回True,失败返回False |

## 参数完整列表

### 参数统计
- **参数总数**: 2
- **文档来源**: 47_StartCapture.html
- **作者**: zhouyuanhui 24755

### 参数详情表

| 参数名 | 类型 | 必选/可选 | 说明 | 默认值 |
|  |:---|:---:|:---|:---|
| CapMode | str | ⚪ 可选 | 捕获方式，1=只捕获错误报文(暂不支持)，2=只捕获符合触发器设置的报文，0xffff=捕获所有报文(默认) | 0xffff |
| Mode | str | ⚪ 可选 | 基于端口哪个方向进行抓包，rx=收方向(默认)，tx=发方向，tx/rx=双向 | rx |

## 参数详细说明

### 1. CapMode

**类型**: `str`

**说明**: 捕获方式，1=只捕获错误报文(暂不支持)，2=只捕获符合触发器设置的报文，0xffff=捕获所有报文(默认)

**默认值**: `0xffff`

---

### 2. Mode

**类型**: `str`

**说明**: 基于端口哪个方向进行抓包，rx=收方向(默认)，tx=发方向，tx/rx=双向

**默认值**: `rx`

---

## Python示例

```python
SMB_PORT1.StartCapture()
SMB_PORT1.StartCapture(CapMode='2')
```

## 使用说明

### 参数传递方式
1. **字典方式**（推荐）:
```python
args = {
    "参数名1": 值1,
    "参数名2": 值2,
}
result = obj.47_StartCapture(**args)
```

2. **直接传参方式**:
```python
result = obj.47_StartCapture(参数名1=值1, 参数名2=值2)
```

### 注意事项
1. 请根据实际需求选择必选参数
2. 可选参数如不指定，将使用默认值
3. 参数类型必须匹配，否则可能导致错误
4. 建议使用字典方式传参，便于代码维护

## 文档信息
- **源文档**: 47_StartCapture.html
- **生成时间**: 2026-04-25 12:21:23
- **参数完整性**: ✅ 完整（2个参数）
- **修复说明**: 修正了CapMode和Mode的必选/可选标记（从 ✅ 必选改为 ⚪ 可选），并补充了默认值（CapMode=0xffff，Mode=rx），补充了参数说明
