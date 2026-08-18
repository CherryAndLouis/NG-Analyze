---
tags: [test-automation, testmaster, complete-parameters]
keywords: [03_ConfigStreamFrame, TestMaster, 完整参数]
priority: high
module: testmaster.CSTMPort
category: 完整参数文档
source: 测试仪源文档
---

# 03_ConfigStreamFrame 完整参数文档

## API速查表

| 类名 | 方法名 | 功能描述 | 返回值 |
| :--- | :--- | :--- | :--- |
| `CSTMPort` | `03_ConfigStreamFrame` | 修改流frame
!当配合UploadPacket接口使用时，只支持上传一个报文，且只支持修改这一条流量的streamname | 未找到返回值说明 |

## 参数完整列表

### 参数统计
- **参数总数**: 6
- **文档来源**: 03_ConfigStreamFrame.html
- **作者**: zhouyuanhui 24755

### 参数详情表

| 参数名 | 类型 | 必选/可选 | 说明 | 默认值 |
|  |:---|:---:|:---|:---|
| streamname | str | ✅ 必选 | 流名称，必选参数 | 未指定 |
| frame | str | ✅ 必选 | 流frame模式,必选参数，可取"fixed/increment/decrement/random/auto/imix" | 未指定 |
| framelen | int | ⚪ 可选 | 流长度，当frame为fixed，必选 | 64 |
| imixdes | str | ⚪ 可选 | imix描述：1 - "Default", 2 - "TestMaster", 3 - "4-point", 4 - "TCPv4", 5 - "IPSEC",... | 未指定 |
| framelenmin | int | ⚪ 可选 | 流长度最小取值 | 64 |
| framelenmax | int | ⚪ 可选 | 流长度最大取值 | 1518 |

## 参数详细说明

### 1. streamname

**类型**: `str`

**说明**: 流名称，必选参数

**默认值**: `未指定`

---

### 2. frame

**类型**: `str`

**说明**: 流frame模式,必选参数，可取"fixed/increment/decrement/random/auto/imix"

**默认值**: `未指定`

---

### 3. framelen

**类型**: `int`

**说明**: 流长度，当frame为fixed，必选

**默认值**: `64`

---

### 4. imixdes

**类型**: `str`

**说明**: imix描述：1 - "Default", 2 - "TestMaster", 3 - "4-point", 4 - "TCPv4", 5 - "IPSEC", 6 - "JMIX_Downstream", 7 - "JMIX_Upstream"

**默认值**: `未指定`

---

### 5. framelenmin

**类型**: `int`

**说明**: 流长度最小取值

**默认值**: `64`

---

### 6. framelenmax

**类型**: `int`

**说明**: 流长度最大取值

**默认值**: `1518`

---

## Python示例

```python
未找到Python示例
```

## 使用说明

### 参数传递方式
1. **字典方式**（推荐）:
```python
args = {
    "参数名1": 值1,
    "参数名2": 值2,
}
result = obj.03_ConfigStreamFrame(**args)
```

2. **直接传参方式**:
```python
result = obj.03_ConfigStreamFrame(参数名1=值1, 参数名2=值2)
```

### 注意事项
1. 请根据实际需求选择必选参数
2. 可选参数如不指定，将使用默认值
3. 参数类型必须匹配，否则可能导致错误
4. 建议使用字典方式传参，便于代码维护

## 文档信息
- **源文档**: 03_ConfigStreamFrame.html
- **生成时间**: 2026-04-25 12:21:23
- **参数完整性**: ✅ 完整（6个参数）
- **修复说明**: 删除了伪参数"python示例："，修正了参数总数（从7改为6），修正了所有参数的类型（从"未指定类型"改为str/int），修正了framelen、framelenmin、framelenmax的必选/可选标记（从 ✅ 必选改为 ⚪ 可选）并补充了默认值（64、64、1518），修正了参数名格式（去除冒号）
