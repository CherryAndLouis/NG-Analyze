---
tags: [test-automation, testmaster, complete-parameters]
keywords: [45_SetDHCPConfig, TestMaster, 完整参数]
priority: high
module: testmaster.CSTMPort
category: 完整参数文档
source: 测试仪源文档
---

# 45_SetDHCPConfig 完整参数文档

## API速查表

| 类名 | 方法名 | 功能描述 | 返回值 |
| :--- | :--- | :--- | :--- |
| `CSTMPort` | `45_SetDHCPConfig` | 设置端口的DHCP Client connect发送/释放速率 | 成功返回True,失败返回False |

## 参数完整列表

### 参数统计
- **参数总数**: 1
- **文档来源**: 45_SetDHCPConfig.html
- **作者**: zhouyuanhui 24755

### 参数详情表

| 参数名 | 类型 | 必选/可选 | 说明 | 默认值 |
|  |:---|:---:|:---|:---|
| FrameRate | int | ⚪ 可选 | Discover或Release报文发送的速率，默认为100个/秒 | 100个/秒 |

## 参数详细说明

### 1. FrameRate

**类型**: `int`

**说明**: Discover或Release报文发送的速率，默认为100个/秒

**默认值**: `100个/秒`

---

## Python示例

```python
SMB_PORT1.SetDHCPConfig(FrameRate=5)
```

## 使用说明

### 参数传递方式
1. **字典方式**（推荐）:
```python
args = {
    "参数名1": 值1,
    "参数名2": 值2,
}
result = obj.45_SetDHCPConfig(**args)
```

2. **直接传参方式**:
```python
result = obj.45_SetDHCPConfig(参数名1=值1, 参数名2=值2)
```

### 注意事项
1. 请根据实际需求选择必选参数
2. 可选参数如不指定，将使用默认值
3. 参数类型必须匹配，否则可能导致错误
4. 建议使用字典方式传参，便于代码维护

## 文档信息
- **源文档**: 45_SetDHCPConfig.html
- **生成时间**: 2026-04-25 12:21:24
- **参数完整性**: ✅ 完整（1个参数）
