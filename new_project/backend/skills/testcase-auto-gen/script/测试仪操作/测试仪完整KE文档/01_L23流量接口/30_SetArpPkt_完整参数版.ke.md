---
tags: [test-automation, testmaster, complete-parameters]
keywords: [30_SetArpPkt, TestMaster, 完整参数]
priority: high
module: testmaster.CSTMPort
category: 完整参数文档
source: 测试仪源文档
---

# 30_SetArpPkt 完整参数文档

## API速查表

| 类名 | 方法名 | 功能描述 | 返回值 |
| :--- | :--- | :--- | :--- |
| `CSTMPort` | `30_SetArpPkt` | 创建arp报文，ArpType等于1表示ARP请求报文，2表示ARP应答报文，3表示RARP请求报文，4表示RARP应答报文 | 成功返回True,失败返回False |

## 参数完整列表

### 参数统计
- **参数总数**: 11
- **文档来源**: 30_SetArpPkt.html
- **作者**: zhouyuanhui 24755

### 参数详情表

| 参数名 | 类型 | 必选/可选 | 说明 | 默认值 |
|  |:---|:---:|:---|:---|
| PacketLen | int | ✅ 必选 | 报文长度(不含CRC) | 未指定 |
| ArpType | int | ✅ 必选 | ARP/RARP报文的类型 | 未指定 |
| DesMac | str | ✅ 必选 | 以太帧目的MAC(格式为H.H.H) | 未指定 |
| SrcMac | str | ✅ 必选 | 以太帧源MAC(格式为H.H.H) | 未指定 |
| ArpDesIP | str | ✅ 必选 | ARP/RARP目的IP(格式为H.H.H.H) | 未指定 |
| ArpSrcIP | str | ✅ 必选 | ARP/RARP源IP(格式为H.H.H.H) | 未指定 |
| ArpSrcMac | str | ⚪ 可选 | ARP/RARP源MAC(格式为H.H.H)，可选参数，如果不选本方法处理为和SrcMac一致 | 与SrcMac一致 |
| ArpDesMac | str | ⚪ 可选 | ARP/RARP目的MAC(格式为H.H.H)，可选参数，如果不选本方法处理为和DesMac一致，请求报文处理为0.0.0 | 与DesMac一致（请求报文为0.0.0） |
| EncapType | str | ⚪ 可选 | 封装类型， EET_II \| EET_802_2 \| EET_802_3 \| EET_SNAP，默认EET_II | EET_II |
| VlanID | int | ⚪ 可选 | vlan值，默认为0 | 0 |
| Priority | int | ⚪ 可选 | 优先级，默认值为0，当这个值不为0时必须指定vlan值 | 0 |

## 参数详细说明

### 1. PacketLen

**类型**: `int`

**说明**: 报文长度(不含CRC)

**默认值**: `未指定`

---

### 2. ArpType

**类型**: `int`

**说明**: ARP/RARP报文的类型

**默认值**: `未指定`

---

### 3. DesMac

**类型**: `str`

**说明**: 以太帧目的MAC(格式为H.H.H)

**默认值**: `未指定`

---

### 4. SrcMac

**类型**: `str`

**说明**: 以太帧源MAC(格式为H.H.H)

**默认值**: `未指定`

---

### 5. ArpDesIP

**类型**: `str`

**说明**: ARP/RARP目的IP(格式为H.H.H.H)

**默认值**: `未指定`

---

### 6. ArpSrcIP

**类型**: `str`

**说明**: ARP/RARP源IP(格式为H.H.H.H)

**默认值**: `未指定`

---

### 7. ArpSrcMac

**类型**: `str`

**说明**: ARP/RARP源MAC(格式为H.H.H)，可选参数，如果不选本方法处理为和SrcMac一致

**默认值**: `与SrcMac一致`

---

### 8. ArpDesMac

**类型**: `str`

**说明**: ARP/RARP目的MAC(格式为H.H.H)，可选参数，如果不选本方法处理为和DesMac一致，请求报文处理为0.0.0

**默认值**: `与DesMac一致（请求报文为0.0.0）`

---

### 9. EncapType

**类型**: `str`

**说明**: 封装类型， EET_II | EET_802_2 | EET_802_3 | EET_SNAP，默认EET_II

**默认值**: `EET_II`

---

### 10. VlanID

**类型**: `int`

**说明**: vlan值，默认为0

**默认值**: `0`

---

### 11. Priority

**类型**: `int`

**说明**: 优先级，默认值为0，当这个值不为0时必须指定vlan值

**默认值**: `0`

---

## Python示例

```python
args_dict = {'PacketLen':60, 'ArpType':1, 'DesMac':"1-1-1", 'SrcMac':"2-2-2", 'ArpDesIP':"10.0.0.10", 'ArpSrcIP':"20.0.0.20", 'ArpSrcMac':"1-1-1", 'ArpDesMac':"2-2-2", 'EncapType':"EET_II", 'VlanID':"10", "Priority":"0"}
SMB_PORT1.SetArpPkt(**args_dict)
```

## 使用说明

### 参数传递方式
1. **字典方式**（推荐）:
```python
args = {
    "参数名1": 值1,
    "参数名2": 值2,
}
result = obj.30_SetArpPkt(**args)
```

2. **直接传参方式**:
```python
result = obj.30_SetArpPkt(参数名1=值1, 参数名2=值2)
```

### 注意事项
1. 请根据实际需求选择必选参数
2. 可选参数如不指定，将使用默认值
3. 参数类型必须匹配，否则可能导致错误
4. 建议使用字典方式传参，便于代码维护

## 文档信息
- **源文档**: 30_SetArpPkt.html
- **生成时间**: 2026-04-25 12:21:23
- **参数完整性**: ✅ 完整（11个参数）
