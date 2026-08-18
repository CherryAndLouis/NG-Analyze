---
tags: [test-automation, testmaster, complete-parameters]
keywords: [36_SetIGMPv2Group, TestMaster, 完整参数]
priority: high
module: testmaster.CSTMPort
category: 完整参数文档
source: 测试仪源文档
---

# 36_SetIGMPv2Group 完整参数文档

## API速查表

| 类名 | 方法名 | 功能描述 | 返回值 |
| :--- | :--- | :--- | :--- |
| `CSTMPort` | `36_SetIGMPv2Group` | 设置端口的IGMPv2组信息 | 成功返回True,失败返回False |

## 参数完整列表

### 参数统计
- **参数总数**: 12
- **文档来源**: 36_SetIGMPv2Group.html
- **作者**: zhouyuanhui 24755

### 参数详情表

| 参数名 | 类型 | 必选/可选 | 说明 | 默认值 |
|  |:---|:---:|:---|:---|
| SrcMac | str | ⚪ 可选 | 源MAC地址，不指定的情况下使用端口MAC地址 | 使用端口MAC地址 |
| SrcIP | str | ⚪ 可选 | 源IP地址，不指定的情况下使用端口IP地址 | 使用端口IP地址 |
| Group | str | ✅ 必选 | 组地址 | 未指定 |
| VlanID | str | ⚪ 可选 | IGMP报文的VLAN Tag头ID，如果不指定默认为不带Tag头 | 不带Tag头 |
| Priority | str | ⚪ 可选 | IGMP报文的VLAN Tag头优先级 | 未指定 |
| Mode | str | ✅ 必选 | 组设置模式，可以为JOIN(加入）和LEAVE(离开） | 未指定 |
| Count | int | ⚪ 可选 | 组地址数目，用于设置多个组的情况 | 未指定 |
| Step | int | ⚪ 可选 | 组地址递增的步长，用于设置多个组的情况 | 未指定 |
| Send_Stream_Mode | int | ⚪ 可选 | 发流模式
0　continuous持续流
1    bursts突发流(默认)
2    连续bursts
3    多次bursts | 1 |
| FrameRate | int | ⚪ 可选 | 报文发送速率，默认值为0，单位为pps，当该值为0时，设置发送速率为端口的10% | 0 |
| Name | str | ⚪ 可选 | 流的名称 | 未指定 |
| is_stop | bool | ✅ 必选 | 是否停止和删除端口下其他流量 | 未指定 |

## 参数详细说明

### 1. SrcMac

**类型**: `str`

**说明**: 源MAC地址，不指定的情况下使用端口MAC地址

**默认值**: `未指定`

---

### 2. SrcIP

**类型**: `str`

**说明**: 源IP地址，不指定的情况下使用端口IP地址

**默认值**: `未指定`

---

### 3. Group

**类型**: `str`

**说明**: 组地址

**默认值**: `未指定`

---

### 4. VlanID

**类型**: `str`

**说明**: IGMP报文的VLAN Tag头ID，如果不指定默认为不带Tag头

**默认值**: `不带Tag头`

---

### 5. Priority

**类型**: `str`

**说明**: IGMP报文的VLAN Tag头优先级

**默认值**: `未指定`

---

### 6. Mode

**类型**: `str`

**说明**: 组设置模式，可以为JOIN(加入）和LEAVE(离开）

**默认值**: `未指定`

---

### 7. Count

**类型**: `int`

**说明**: 组地址数目，用于设置多个组的情况

**默认值**: `未指定`

---

### 8. Step

**类型**: `int`

**说明**: 组地址递增的步长，用于设置多个组的情况

**默认值**: `未指定`

---

### 9. Send_Stream_Mode

**类型**: `int`

**说明**: 发流模式
0　continuous持续流
1    bursts突发流(默认)
2    连续bursts
3    多次bursts

**默认值**: `1`

---

### 10. FrameRate

**类型**: `int`

**说明**: 报文发送速率，默认值为0，单位为pps，当该值为0时，设置发送速率为端口的10%

**默认值**: `0`

---

### 11. Name

**类型**: `str`

**说明**: 流的名称

**默认值**: `未指定`

---

### 12. is_stop

**类型**: `bool`

**说明**: 是否停止和删除端口下其他流量

**默认值**: `未指定`

---

## Python示例

```python
SMB_PORT1.SetIGMPv2Group(Group='225.0.0.1',VlanID='100',Mode='JOIN', Count=100, Step=2)
```

## 使用说明

### 参数传递方式
1. **字典方式**（推荐）:
```python
args = {
    "参数名1": 值1,
    "参数名2": 值2,
}
result = obj.36_SetIGMPv2Group(**args)
```

2. **直接传参方式**:
```python
result = obj.36_SetIGMPv2Group(参数名1=值1, 参数名2=值2)
```

### 注意事项
1. 请根据实际需求选择必选参数
2. 可选参数如不指定，将使用默认值
3. 参数类型必须匹配，否则可能导致错误
4. 建议使用字典方式传参，便于代码维护

## 文档信息
- **源文档**: 36_SetIGMPv2Group.html
- **生成时间**: 2026-04-25 12:21:23
- **参数完整性**: ✅ 完整（12个参数）
- **修复说明**: 修正了SrcMac和SrcIP参数的必选/可选标记（从 ✅ 必选改为 ⚪ 可选）并补充了默认值说明（使用端口MAC/IP地址），修正了Send_Stream_Mode的默认值（从")"改为1），修正了FrameRate和is_stop的类型（从"未指定类型"改为int/bool），修正了参数详细说明中的参数名格式（去除"FrameRate: int"和"is_stop: bool"中的类型后缀），修正了Priority、Count、Step、Name参数的必选/可选标记（从 ✅ 必选改为 ⚪ 可选，因为Count/Step仅用于多组场景，Priority仅在指定VlanID时需要，Name为流名称始终可选）
