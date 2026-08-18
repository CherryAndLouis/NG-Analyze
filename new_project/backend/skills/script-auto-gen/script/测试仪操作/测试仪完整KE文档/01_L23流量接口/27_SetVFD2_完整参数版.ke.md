---
tags: [test-automation, testmaster, complete-parameters]
keywords: [27_SetVFD2, TestMaster, 完整参数]
priority: high
module: testmaster.CSTMPort
category: 完整参数文档
source: 测试仪源文档
---

# 27_SetVFD2 完整参数文档

## API速查表

| 类名 | 方法名 | 功能描述 | 返回值 |
| :--- | :--- | :--- | :--- |
| `CSTMPort` | `27_SetVFD2` | 设置指定网卡发包的源MAC地址(使用VFD2) | 成功返回True,失败返回False |

## 参数完整列表

### 参数统计
- **参数总数**: 4
- **文档来源**: 27_SetVFD2.html
- **作者**: zhouyuanhui 24755

### 参数详情表

| 参数名 | 类型 | 必选/可选 | 说明 | 默认值 |
|  |:---|:---:|:---|:---|
| Offset | int | ✅ 必选 | 偏移,in byte,注意不要偏移位设置到报文的CHECKSUM的字节上,int | 未指定 |
| DataList | list or str | ✅ 必选 | 需要设定的数据list或者str格式,形如[“0xFF”,”0xFF”]或”0xFF 0xFF”,长度为1、2、4字节,超过4字节自动处理为4字节 | 未指定 |
| Mode | str | ✅ 必选 | 源MAC地址的变化形式,str,可取 | 未指定 |
| Count | int | ✅ 必选 | 源地址变化的循环周期 | 未指定 |

## 参数详细说明

### 1. Offset

**类型**: `int`

**说明**: 偏移,in byte,注意不要偏移位设置到报文的CHECKSUM的字节上,int

**默认值**: `未指定`

---

### 2. DataList

**类型**: `list or str`

**说明**: 需要设定的数据list或者str格式,形如[“0xFF”,”0xFF”]或”0xFF 0xFF”,长度为1、2、4字节,超过4字节自动处理为4字节

**默认值**: `未指定`

---

### 3. Mode

**类型**: `str`

**说明**: 源MAC地址的变化形式,str,可取

**默认值**: `未指定`

---

### 4. Count

**类型**: `int`

**说明**: 源地址变化的循环周期

**默认值**: `未指定`

---

## Python示例

```python
SMB_PORT1.SetVFD2(12, ["0x00","0x10","0xec","0xff","0x00","0x12"], '2', 100)
SMB_PORT1.SetVFD2(12, "0x00 0x10 0xec 0xff 0x00 0x12", '2', 100)
```

## 使用说明

### 参数传递方式
1. **字典方式**（推荐）:
```python
args = {
    "参数名1": 值1,
    "参数名2": 值2,
}
result = obj.27_SetVFD2(**args)
```

2. **直接传参方式**:
```python
result = obj.27_SetVFD2(参数名1=值1, 参数名2=值2)
```

### 注意事项
1. 请根据实际需求选择必选参数
2. 可选参数如不指定，将使用默认值
3. 参数类型必须匹配，否则可能导致错误
4. 建议使用字典方式传参，便于代码维护

## 文档信息
- **源文档**: 27_SetVFD2.html
- **生成时间**: 2026-04-25 12:21:23
- **参数完整性**: ✅ 完整（4个参数）
