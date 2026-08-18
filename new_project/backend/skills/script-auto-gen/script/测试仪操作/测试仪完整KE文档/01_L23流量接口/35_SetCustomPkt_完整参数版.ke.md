---
tags: [test-automation, testmaster, complete-parameters]
keywords: [35_SetCustomPkt, TestMaster, 完整参数]
priority: high
module: testmaster.CSTMPort
category: 完整参数文档
source: 测试仪源文档
---

# 35_SetCustomPkt 完整参数文档

## API速查表

| 类名 | 方法名 | 功能描述 | 返回值 |
| :--- | :--- | :--- | :--- |
| `CSTMPort` | `35_SetCustomPkt` | 创建自定义报文，通常使用自定义模板制定报文内容，然后构造码流 | 成功返回True,失败返回False |

## 参数完整列表

### 参数统计
- **参数总数**: 3
- **文档来源**: 35_SetCustomPkt.html
- **作者**: zhouyuanhui 24755

### 参数详情表

| 参数名 | 类型 | 必选/可选 | 说明 | 默认值 |
|  |:---|:---:|:---|:---|
| pktValue | str | ⚪ 可选 | 报文内容,形如"FF FF FF 00 00 00 …"的16进制字节串 | 0 |
| pktLen | int | ⚪ 可选 | 报文长度 | -1 |
| is_stop | bool | ⚪ 可选 | 是否停止当前流量，True表示停止当前流量后再设置自定义报文 | True |

## 参数详细说明

### 1. pktValue

**类型**: `str`

**说明**: 报文内容,形如"FF FF FF 00 00 00 …"的16进制字节串

**默认值**: `0`

---

### 2. pktLen

**类型**: `int`

**说明**: 报文长度

**默认值**: `-1`

---

### 3. is_stop

**类型**: `bool`

**说明**: 是否停止当前流量，True表示停止当前流量后再设置自定义报文

**默认值**: `True`

---

## Python示例

```python
SMB_PORT1.SetCustomPkt("FF FF FF FF FF FF 00 00  00 00 00 01 08 00 45 00 00 22 00 01 00 00 40 00  74 D6 01 01 01 01 02 02 02 02 FF FF FF FF FF FF  00 00 00 00 00 01 90 00")
```

## 使用说明

### 参数传递方式
1. **字典方式**（推荐）:
```python
args = {
    "参数名1": 值1,
    "参数名2": 值2,
}
result = obj.35_SetCustomPkt(**args)
```

2. **直接传参方式**:
```python
result = obj.35_SetCustomPkt(参数名1=值1, 参数名2=值2)
```

### 注意事项
1. 请根据实际需求选择必选参数
2. 可选参数如不指定，将使用默认值
3. 参数类型必须匹配，否则可能导致错误
4. 建议使用字典方式传参，便于代码维护

## 文档信息
- **源文档**: 35_SetCustomPkt.html
- **生成时间**: 2026-04-25 12:21:24
- **参数完整性**: ✅ 完整（3个参数）
- **修复说明**: 修正了参数总数（从2个改为3个）
