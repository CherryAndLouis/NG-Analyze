---
tags: [test-automation, testmaster, complete-parameters]
keywords: [41_SetTrig, TestMaster, 完整参数]
priority: high
module: testmaster.CSTMPort
category: 完整参数文档
source: 测试仪源文档
---

# 41_SetTrig 完整参数文档

## API速查表

| 类名 | 方法名 | 功能描述 | 返回值 |
| :--- | :--- | :--- | :--- |
| `CSTMPort` | `41_SetTrig` | 设置报文过滤条件
每个trig的只支持1、2、4个字节长度3种模式 
最多支持2种模式,可以为&&（与）和||（或）
偏移量从0开始计算   
Trig设置16进制和10进制数都可以
IPv4: 常以4字节源IP地址及6字节的源MAC地址作为trig
IPv6:常以源IPv6地址的 前6字节 && 后6字节为trig: SetTrig 22 “0x00 0x01 0x00 0x00 0x00 0x00” “&&” 32 “0x00 0x00 0x00 0x00 0x00 0x02” | 成功返回True,失败返回False |

## 参数完整列表

### 参数统计
- **参数总数**: 5
- **文档来源**: 41_SetTrig.html
- **作者**: zhouyuanhui 24755

### 参数详情表

| 参数名 | 类型 | 必选/可选 | 说明 | 默认值 |
|  |:---|:---:|:---|:---|
| offset1 | int | ✅ 必选 | 第一个过滤条件的偏移量 | 未指定 |
| pattern1 | str | ✅ 必选 | 第一个过滤条件 | 未指定 |
| TrigMode | str | ✅ 必选 | 两个过滤条件的过滤模式 | 未指定 |
| offset2 | int | ✅ 必选 | 第二个过滤条件的偏移量 | 未指定 |
| pattern2 | str | ✅ 必选 | 第二个过滤条件 | 未指定 |

## 参数详细说明

### 1. offset1

**类型**: `int`

**说明**: 第一个过滤条件的偏移量

**默认值**: `未指定`

---

### 2. pattern1

**类型**: `str`

**说明**: 第一个过滤条件

**默认值**: `未指定`

---

### 3. TrigMode

**类型**: `str`

**说明**: 两个过滤条件的过滤模式

**默认值**: `未指定`

---

### 4. offset2

**类型**: `int`

**说明**: 第二个过滤条件的偏移量

**默认值**: `未指定`

---

### 5. pattern2

**类型**: `str`

**说明**: 第二个过滤条件

**默认值**: `未指定`

---

## Python示例

```python
SMB_PORT1.SetTrig(52,"0x00 0x02 0x00","&&",55,"0x45 0x00 0xA1 0x00 0x00 0x00")
SMB_PORT1.SetTrig(52,"0x00 0x02 0x00")

SMB_PORT1.SetTrig(52,"192.168.1.1","&&",55,"0x45 0x00 0xA1 0x00 0x00 0x00")
SMB_PORT1.SetTrig(52,"ffff:ffff:ffff")
```

## 使用说明

### 参数传递方式
1. **字典方式**（推荐）:
```python
args = {
    "参数名1": 值1,
    "参数名2": 值2,
}
result = obj.41_SetTrig(**args)
```

2. **直接传参方式**:
```python
result = obj.41_SetTrig(参数名1=值1, 参数名2=值2)
```

### 注意事项
1. 请根据实际需求选择必选参数
2. 可选参数如不指定，将使用默认值
3. 参数类型必须匹配，否则可能导致错误
4. 建议使用字典方式传参，便于代码维护

## 文档信息
- **源文档**: 41_SetTrig.html
- **生成时间**: 2026-04-25 12:21:23
- **参数完整性**: ✅ 完整（5个参数）
