---
tags: [test-automation, testmaster, complete-parameters]
keywords: [51_CreateAccessHost, TestMaster, 完整参数]
priority: high
module: testmaster.CSTMPort
category: 完整参数文档
source: 测试仪源文档
---

# 51_CreateAccessHost 完整参数文档

## API速查表

| 类名 | 方法名 | 功能描述 | 返回值 |
| :--- | :--- | :--- | :--- |
| `CSTMPort` | `51_CreateAccessHost` | 创建端口下的主机对象,并初始化相应的端口配置信息 | 成功返回创建的host对象,失败返回False |

## 参数完整列表

### 参数统计
- **参数总数**: 8
- **文档来源**: 51_CreateAccessHost.html
- **作者**: zhouyuanhui 24755

### 参数详情表

| 参数名 | 类型 | 必选/可选 | 说明 | 默认值 |
|  |:---|:---:|:---|:---|
| HostName | str | ✅ 必选 | 主机对象名称, 必传参数 | 未指定 |
| UpperLayer/IpVersion | str | ⚪ 可选 | IP的版本 ,可设置 ipv4/ipv6/both/dualstack,默认ipv4 | ipv4 |
| Ipv6Addr | str | ✅ 必选 | 主机 ipv6 地址 | 未指定 |
| Ipv6LinkLocalAddr | str | ✅ 必选 | Host 起始 IPv6 Link Local 地址 | 未指定 |
| Ipv6SutAddr | str | ✅ 必选 | 主机 ipv6 网关，同Ipv6AddrGateway | 未指定 |
| MacAddr | str | ✅ 必选 | Host 起始 MAC 地址，同LocalMac | 未指定 |
| Ipv6Mask | int | ✅ 必选 | 主机 ipv6 掩码，同Ipv6AddrPrefix | 未指定 |
| ApplyFlag | bool | ⚪ 可选 | 是否下发配置，默认True | True |

## 参数详细说明

### 1. HostName

**类型**: `str`

**说明**: 主机对象名称, 必传参数

**默认值**: `未指定`

---

### 2. UpperLayer/IpVersion

**类型**: `str`

**说明**: IP的版本 ,可设置 ipv4/ipv6/both/dualstack,默认ipv4

**默认值**: `ipv4`

---

### 3. Ipv6Addr

**类型**: `str`

**说明**: 主机 ipv6 地址

**默认值**: `未指定`

---

### 4. Ipv6LinkLocalAddr

**类型**: `str`

**说明**: Host 起始 IPv6 Link Local 地址

**默认值**: `未指定`

---

### 5. Ipv6SutAddr

**类型**: `str`

**说明**: 主机 ipv6 网关，同Ipv6AddrGateway

**默认值**: `未指定`

---

### 6. MacAddr

**类型**: `str`

**说明**: Host 起始 MAC 地址，同LocalMac

**默认值**: `未指定`

---

### 7. Ipv6Mask

**类型**: `int`

**说明**: 主机 ipv6 掩码，同Ipv6AddrPrefix

**默认值**: `未指定`

---

### 8. ApplyFlag

**类型**: `bool`

**说明**: 是否下发配置，默认True

**默认值**: `True`

---

## Python示例

```python
host1=SMB_PORT1.CreateAccessHost(HostName='host1', UpperLayer='ipv6', Ipv6Addr='2000::1', ipv6sutaddr='2000::1', Ipv6Mask=64)
```

## 使用说明

### 参数传递方式
1. **字典方式**（推荐）:
```python
args = {
    "参数名1": 值1,
    "参数名2": 值2,
}
result = obj.51_CreateAccessHost(**args)
```

2. **直接传参方式**:
```python
result = obj.51_CreateAccessHost(参数名1=值1, 参数名2=值2)
```

### 注意事项
1. 请根据实际需求选择必选参数
2. 可选参数如不指定，将使用默认值
3. 参数类型必须匹配，否则可能导致错误
4. 建议使用字典方式传参，便于代码维护

## 文档信息
- **源文档**: 51_CreateAccessHost.html
- **生成时间**: 2026-04-25 12:21:24
- **参数完整性**: ✅ 完整（8个参数）
