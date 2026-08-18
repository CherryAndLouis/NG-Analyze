---
tags:
  - 测试仪
  - 流量
  - MAC
  - 统计
  - 打流
  - CreateIPStream
  - GetPortInfo
  - CheckStreamStats
  - Run
  - Stop
  - Clear
  - WaitFor_TxStop
  - DeleteAllStream
  - TC
  - 测试仪操作
  - 流量发送
  - 报文统计
  - 抓包
  - 收包
  - 发包
  - 单播
  - 广播
  - CheckPortStats
  - SetTrig
  - CreateUDPStream
  - CreateCustomStream
  - CreateIPv6Stream
  - CreateHost
  - TestCenter
  - TestMaster
  - 流量构造
  - 流量验证
  - 端口统计
  - 流统计
keywords:
  - 测试仪API
  - gl.TC
  - gl.TC.PORT1
  - 测试仪端口操作
  - 流量控制
  - 统计检查
  - 触发器
  - 报文过滤
  - MAC学习
  - 转发验证
  - 丢包测试
  - 带宽测试
priority: high
module: MAC地址表
category: 测试仪操作KE
---

# 测试仪基础操作KE | 流量发送、统计检查、MAC学习验证

## 别名索引
- **测试仪操作KE**
- **流量操作KE**
- **打流KE**
- **测试仪API文档**
- **TC操作手册**
- **流量统计KE**
- **MAC测试仪操作**

---

## 文档概述

- **KE类型**：测试仪基础操作知识库
- **适用范围**：所有包含测试仪（TC）的测试场景
- **核心功能**：通过TestMaster/TestCenter等测试仪设备，在自动化脚本中构造流量、发送控制、统计检查等常用测试操作，用于验证数通设备的转发、学习、统计等功能
- **使用约束**：拓扑中包含测试仪（TC），使用本KE
- **KE作者**：系统整理

## 重要提示

**测试仪接口参数完整说明请参考官方文档**：https://rdtest.h3c.com/client/releases/auto_test/document/%E6%B5%8B%E8%AF%95%E4%BB%AA%E6%8E%A5%E5%8F%A3%E5%B8%AE%E5%8A%A9/index.html（需内网访问）

---

## API速查表

### 流创建API
| API名称 | 使用场景 | 关键词 |
|---------|----------|--------|
| CreateIPStream | 打流、打单播流、发送IPv4流、发包 | 发送流量、TC发送、测试仪发送、构造流量 |
| CreateUDPStream | 打UDP流、发送UDP报文 | UDP流量、构造UDP流量 |
| CreateCustomStream | 打自定义报文、构造特定报文 | 特殊报文、DHCP报文、协议报文 |
| CreateIPv6Stream | 打IPv6流、发送IPv6报文 | IPv6流量、构造IPv6流量 |
| CreateHost | 创建主机、协议仿真 | ND仿真、DHCP仿真、主机创建 |

### 流控制API
| API名称 | 使用场景 | 关键词 |
|---------|----------|--------|
| Run() | 开始打流、启动流量发送 | 开始发包、开始发送、发送流量 |
| Stop() | 停止打流、停止流量发送 | 停止发包、停止发送 |
| WaitFor_TxStop() | 等待发送完成 | 等待流量发送完、等待发包结束 |

### 统计API
| API名称 | 使用场景 | 关键词 |
|---------|----------|--------|
| Clear() | 清除统计、清空计数 | 重置统计、清除报文计数 |
| CheckStreamStats | 检查流统计、验证接收报文数 | 报文计数验证、收包统计、检查接收数量 |
| CheckPortStats | 检查端口统计、验证触发包 | 端口统计检查、过滤报文数 |
| GetPortInfo | 获取统计、获取报文数 | 手动查询统计、统计查询、报文计数查询 |
| SetTrig | 设置过滤、配置报文过滤 | 设置触发条件、报文过滤触发器 |

### 清理API
| API名称 | 使用场景 | 关键词 |
|---------|----------|--------|
| DeleteAllStream() | 删除流、清除流配置 | 删除所有流 |

---

## 快速检索指南

### 按测试点描述查找API

**如果您看到以下描述，请使用对应API：**

| 测试点描述 | 使用API |
|-----------|---------|
| "TC发送流量"、"RT1发送"、"打流"、"发包" | CreateIPStream + Run() |
| "验证接收报文数"、"检查报文计数"、"收包统计" | CheckStreamStats |
| "获取统计"、"查询报文数" | GetPortInfo |
| "等待流量发送完成" | WaitFor_TxStop() |
| "清除统计"、"清空计数" | Clear() |
| "设置过滤"、"配置触发条件" | SetTrig + CheckPortStats |
| "停止发送流量" | Stop() |

---

## 1. 业务介绍

### 1.1 测试目的

通过测试仪构造和发送流量，验证设备的MAC地址学习、报文转发、流量统计、DHCP Snooping/Relay/Server等功能，确保设备在各种流量场景下的正确性和稳定性。

**测试操作步骤来源**：测试点中通常包含以下测试仪操作步骤描述，用于验证设备功能：
- **发送流量/打流/发包**：测试仪通过指定端口构造并发送报文
- **接收报文/收包**：测试仪接收并统计收到的报文数量
- **构造流量/构造流/构造报文**：使用Scapy或其他方法创建特定格式的报文
- **RT1发送/TC发送/测试仪发送**：从测试仪端口发送流量到待测设备
- **报文计数/统计检查**：验证报文数量、接收数量是否符合预期
- **配置MAC后的流量转发验证**：发送单播流量验证MAC表项转发功能
- **打单播流/打广播流**：发送单播或广播类型流量

### 1.2 操作分类

| 序号 | 操作类别 | 函数 | 测试场景描述 | 说明 |
|------|---------|------|-------------|------|
| 1 | 流创建 | CreateIPStream | 打流、打单播流、打IPv4流、发送报文、构造流量、TC发送、RT1发送、测试仪发送、发包 | 创建IPv4 IP流（UDP），最常用 |
| 2 | 流创建 | CreateUDPStream | 打UDP流、发送UDP报文、构造UDP流量 | 创建IPv4 UDP流 |
| 3 | 流创建 | CreateCustomStream | 打自定义报文、构造特定报文、发送自定义流、打特殊报文 | 创建自定义报文流 |
| 4 | 流创建 | CreateIPv6Stream | 打IPv6流、发送IPv6报文、构造IPv6流量 | 创建IPv6流 |
| 5 | 流创建 | CreateHost | 创建主机、协议仿真、ND仿真、DHCP仿真 | 创建主机（协议仿真） |
| 6 | 流控制 | Run() | 开始打流、启动流量发送、开始发包、开始发送、发送流量 | 开始发送流量 |
| 7 | 流控制 | Stop() | 停止打流、停止流量发送、停止发包、停止发送 | 停止发送流量 |
| 8 | 流控制 | WaitFor_TxStop() | 等待发送完成、等待流量发送完、等待发包结束 | 等待发送完成 |
| 9 | 统计清除 | Clear() | 清除统计、清空计数、重置统计 | 清除统计信息 |
| 10 | 流删除 | DeleteAllStream() | 删除流、清除流配置、删除所有流 | 删除所有流 |
| 11 | 统计检查 | CheckStreamStats | 检查流统计、验证接收报文数、检查报文计数、收包统计、验证流量统计、检查接收数量 | 基于流统计检查，推荐使用 |
| 12 | 统计检查 | CheckPortStats | 检查端口统计、验证触发包、检查过滤报文数 | 基于端口统计检查 |
| 13 | 触发器 | SetTrig | 设置过滤、配置报文过滤、设置触发条件 | 设置报文过滤触发器 |
| 14 | 统计获取 | GetPortInfo | 获取统计、获取报文数、手动查询统计 | 获取端口统计信息 |

---

## 2. 测试组网（设备+连接）

### 2.1 组网说明

```
devices：
    TC          # 测试仪
    DUT1        # 待测设备

ports：
    TC[PORT1, PORT2]
    DUT1[PORT1, PORT2]

links：
    link1: TC.PORT1 to DUT1.PORT1
    link2: TC.PORT2 to DUT1.PORT2
```

### 2.2 设备配置

- **DUT1**：根据测试场景配置二层或三层转发功能
- **TC**：测试仪通过PORT1发送流量，PORT2接收流量

---

## 3. 脚本示例

### 3.1 单条流量发送与统计检查

```python
# 创建流
gl.TC.PORT1.DeleteAllStream()
gl.TC.PORT1.CreateIPStream(
    Name='test_stream',
    FrameLen=120,
    FrameRate=1000,
    TxMode='L3_SINGLE_BURST_MODE',
    BurstCount=1000,
    DesMac='2222-2222-2222',
    SrcMac='0010-9400-0001',
    DesIP='10.1.1.20',
    SrcIP='10.1.1.10'
)

# 发送流量
gl.TC.PORT1.Run()

# 等待流量发送完成
gl.TC.PORT1.WaitFor_TxStop()

# 检查统计
gl.TC.PORT2.CheckStreamStats(
    '预期接收1000个包',
    stream='test_stream',
    rcv_pkt=1000,
    errors=50,
    stop_max_attempt=3,
    wait_fixed=2
)

# 清理
gl.TC.PORT1.Stop()
gl.TC.PORT1.DeleteAllStream()
```

---

### 3.2 多VLAN流量测试

```python
# 创建多条流
gl.TC.PORT1.DeleteAllStream()
for vlan_id in range(1, 11):
    gl.TC.PORT1.CreateIPStream(
        Name=f'vlan_{vlan_id}_stream',
        FrameLen=120,
        FrameRate=5,
        TxMode='L3_SINGLE_BURST_MODE',
        IPMode='IP_INC_SRC_MAC',
        VlanID=vlan_id,
        IPCount1='20',
        BurstCount=100,
        DesMac='2222-2222-2222',
        SrcMac='0010-9400-0002',
        DesIP='10.1.1.20',
        SrcIP='10.1.1.10'
    )

# 发送所有流
gl.TC.PORT1.Run()
gl.TC.PORT1.WaitFor_TxStop()

# 检查每个流的接收情况
for vlan_id in range(1, 11):
    gl.TC.PORT2.CheckStreamStats(
        f'VLAN {vlan_id} 预期接收20个包',
        stream=f'vlan_{vlan_id}_stream',
        rcv_pkt=20,
        errors=5
    )

# 清理
gl.TC.PORT1.Stop()
gl.TC.PORT1.DeleteAllStream()
```

---

### 3.3 基于触发器的统计检查

```python
# 创建流
gl.TC.PORT1.CreateIPStream(
    FrameLen=120,
    FrameRate=100,
    TxMode='L3_SINGLE_BURST_MODE',
    BurstCount=1000,
    DesMac='2222-2222-2222',
    SrcMac='0010-9400-0001',
    DesIP='10.1.1.20',
    SrcIP='10.1.1.10'
)

# 配置触发器
gl.TC.PORT2.SetTrig(26, "0x78 0x01 0x01 0x01", "&&", 30, "0x02 0x02 0x02 0x02")
gl.TC.PORT2.Clear()

# 发送流量
gl.TC.PORT1.Run()
gl.TC.PORT1.WaitFor_TxStop()

# 检查统计
gl.TC.PORT2.CheckPortStats(
    '预期收到1000个触发包',
    rcv_trig_pkt=1000,
    errors=100,
    stop_max_attempt=3,
    wait_fixed=2
)

# 清理
gl.TC.PORT1.Stop()
gl.TC.PORT1.DeleteAllStream()
```

---

### 3.4 自定义流量构造

```python
from scapy.all import Ether, IP, bytes_hex

# 构造IP报文
pkt = Ether(dst='a0:8c:fd:e2:8d:f7') / IP(src='100.1.1.1', dst='120.1.1.1')
pkt_hex = bytes_hex(pkt).decode()

# 创建自定义流
gl.TC.PORT1.CreateCustomStream(
    FrameRate=10,
    ProHeader=pkt_hex
)

# 发送流量
gl.TC.PORT1.Run()
atf_wait('等待流量发送', 5)
gl.TC.PORT1.Stop()
```

---

### 3.5 连续模式流量测试

```python
# 创建流（连续模式）
gl.TC.PORT1.CreateIPStream(
    Name='continuous_stream',
    FrameLen=120,
    FrameRate=5000,
    TxMode='L3_CONTINUOUS_MODE',
    IPMode='IP_INC_SRC_MAC',
    IPCount1='65536',
    DesMac='2222-2222-2222',
    SrcMac='1010-9400-0000',
    DesIP='10.1.1.20',
    SrcIP='10.1.1.10'
)

# 发送流量
gl.TC.PORT1.Run()

# 等待MAC学习
atf_wait('等待MAC学习', 60)

# 检查统计
gl.TC.PORT2.CheckStreamStats(
    '预期接收流量',
    stream='continuous_stream',
    rcv_rate=5000,
    stop_max_attempt=3,
    wait_fixed=5
)

# 停止流量
gl.TC.PORT1.Stop()
gl.TC.PORT1.DeleteAllStream()
```

---

### 3.6 自定义检查（使用GetPortInfo）

```python
# 创建流
gl.TC.PORT1.CreateIPStream(
    Name='manual_check_stream',
    FrameLen=120,
    FrameRate=100,
    TxMode='L3_SINGLE_BURST_MODE',
    BurstCount=100,
    DesMac='2-2-2',
    SrcMac='1-1-1',
    DesIP='2.2.2.2',
    SrcIP='1.1.1.1'
)

# 配置触发器
gl.TC.PORT2.SetTrig(26, "0x78 0x01 0x01 0x01", "&&", 30, "0x02 0x02 0x02 0x02")

# 自定义重试检查
with atf_assert('检查PORT2端口能够收到正确的报文数量') as ars:
    for i in range(5):
        gl.TC.PORT2.Clear()
        gl.TC.PORT1.Run()
        gl.TC.PORT1.WaitFor_TxStop()

        pkt = gl.TC.PORT2.GetPortInfo('RcvTrig')
        if pkt[0] == 100:
            ars.append(True)
            break
        atf_wait('重试等待5s', 5)
    else:
        atf_log(f'PORT2端口实际收到{pkt[0]}个报文，预期为100个', 'error')

# 清理
gl.TC.PORT1.Stop()
gl.TC.PORT1.DeleteAllStream()
```

---

## 4. 测试仪函数说明

### 4.1 CreateIPStream函数

**功能**：创建IPv4 IP流（上层协议为UDP），用于**打流、发送流量、打单播流、打IPv4流、发包**等场景

**入口参数**：
- `Name` (str, 可选): 流名称，用于CheckStreamStats统计
- `Group` (str, 可选): 流组名称
- `FrameLen` (int or list, 可选): 帧长度（字节，不含CRC），范围14-9238，默认128
- `Utilization` (int, 可选): 发送带宽利用率（0-100），与FrameRate二选一
- `FrameRate` (int, 可选): 发送速率（pps）
- `TxMode` (str, 必需): 发送模式
  - `L3_CONTINUOUS_MODE`: 连续发送，持续发送直到Stop()
  - `L3_SINGLE_BURST_MODE`: 单次突发，发送BurstCount个包后停止
  - `L3_CONTINUOUS_MULTIBURST_MODE`: 连续多次突发
  - `L3_MULTIBURST_MODE`: 多次突发
- `BurstCount` (int, 可选): 突发包数量，单次突发时为发送包数，连续时为0
- `DesMac` (str, 必需): 目的MAC地址（格式H.H.H）
- `SrcMac` (str, 必需): 源MAC地址（格式H.H.H）
- `VlanID` (int, 可选): VLAN值
- `Priority` (int, 可选): 优先级，默认0
- `VlanIdMode` (str, 可选): VLAN变化模式（VLANID_INC递增/VLANID_DEC递减）
- `VlanIdCount` (int, 可选): VLAN变化次数
- `VlanIdStep` (int, 可选): VLAN变化步长
- `DesIP` (str, 必需): 目的IP地址（格式X.X.X.X）
- `SrcIP` (str, 必需): 源IP地址（格式X.X.X.X）
- `Tos` (int, 可选): 服务类型优先级
- `PortSpeed` (int, 可选): 端口速率，默认100
- `IPMode` (str, 可选): IP地址变化模式
  - `IP_INC_SRC_IP`: 源IP递增
  - `IP_INC_DST_IP`: 目的IP递增
  - `IP_INC_SRC_MAC`: 源MAC递增
  - `IP_INC_DST_MAC`: 目的MAC递增
  - `IP_RANDOM_SRC_IP`: 源IP随机
- `IPCount1` (int, 可选): IP变化次数
- `Signature` (int, 可选): 签名值

**Python示例**：
```python
gl.TC.PORT1.CreateIPStream(
    Name='stream1',
    FrameLen=120,
    FrameRate=1000,
    TxMode='L3_SINGLE_BURST_MODE',
    BurstCount=1000,
    DesMac='2222-2222-2222',
    SrcMac='0010-9400-0001',
    DesIP='10.1.1.20',
    SrcIP='10.1.1.10'
)
```

---

### 4.2 CreateUDPStream函数

**功能**：创建IPv4 UDP流，用于**打UDP流、发送UDP报文、构造UDP流量**等场景

**入口参数**：
- `Name` (str, 可选): 流名称
- `Group` (str, 可选): 流组名称
- `FrameLen` (int or list, 可选): 帧长度（字节，不含CRC），范围14-9238
- `Utilization` (int, 可选): 发送带宽利用率（0-100），与FrameRate二选一
- `FrameRate` (int, 可选): 发送速率（pps）
- `TxMode` (str, 必需): 发送模式
  - `L3_CONTINUOUS_MODE`: 连续发送
  - `L3_SINGLE_BURST_MODE`: 单次突发
  - `L3_CONTINUOUS_MULTIBURST_MODE`: 连续多次突发
  - `L3_MULTIBURST_MODE`: 多次突发
- `BurstCount` (int, 可选): 突发包数量
- `DesMac` (str, 必需): 目的MAC地址
- `SrcMac` (str, 必需): 源MAC地址
- `VlanID` (int, 可选): VLAN值
- `Priority` (int, 可选): 优先级
- `VlanIdMode` (str, 可选): VLAN变化模式
- `VlanIdCount` (int, 可选): VLAN变化次数
- `VlanIdStep` (int, 可选): VLAN变化步长
- `DesIP` (str, 必需): 目的IP地址
- `SrcIP` (str, 必需): 源IP地址
- `Tos` (int, 可选): 服务类型优先级
- `PortSpeed` (int, 可选): 端口速率
- `IPMode` (str, 可选): IP地址变化模式
- `IPCount1` (int, 可选): IP变化次数
- `DesPort` (int/str, 可选): 目的UDP端口
- `SrcPort` (int/str, 可选): 源UDP端口
- `PortMode` (str, 可选): 端口变化模式
  - `PORT_INC_SRC_PORT`: 源端口递增
  - `PORT_INC_DST_PORT`: 目的端口递增
- `PortCount1` (int, 可选): 端口变化次数

**Python示例**：
```python
gl.TC.PORT1.CreateUDPStream(
    Name='udp_stream',
    FrameLen=120,
    FrameRate=100,
    TxMode='L3_SINGLE_BURST_MODE',
    BurstCount=1000,
    DesMac='2-2-2',
    SrcMac='1-1-1',
    DesIP='2.2.2.2',
    SrcIP='1.1.1.1',
    DesPort='4791',
    SrcPort='1024'
)
```

---

### 4.3 CreateCustomStream函数

**功能**：创建自定义报文流，用于**打自定义报文、构造特定报文、发送自定义流、打特殊报文、构造DHCP报文、构造协议报文**等场景

**入口参数**：
- `Name` (str, 可选): 流名称
- `FrameLen` (int or list, 可选): 帧长度（字节，不含CRC），范围14-9238
- `Utilization` (int, 可选): 发送带宽利用率（0-100）
- `FrameRate` (int, 可选): 发送速率（pps）
- `TxMode` (str, 可选): 发送模式，默认L3_CONTINUOUS_MODE
  - `L3_CONTINUOUS_MODE`: 连续发送
  - `L3_SINGLE_BURST_MODE`: 单次突发
  - `L3_CONTINUOUS_MULTIBURST_MODE`: 连续多次突发
  - `L3_MULTIBURST_MODE`: 多次突发
- `BurstCount` (int, 可选): 突发包数量
- `ProHeader` (str, 必需): 自定义报文的协议头（十六进制字符串，每元素一字节）
- `PortSpeed` (int, 可选): 端口速率，默认100
- `Signature` (int, 可选): 签名值
- `ModifierList` (list, 可选): 设置报文可变字段：
  - `Id` (int): 序号，取值1,2,3,4...
  - `Mode` (str): 可变字段变化模式
    - `HVFD_RANDOM`: 随机模式
    - `HVFD_INCR`: 递增模式
    - `HVFD_DECR`: 递减模式
    - `HVFD_ENABLED`: 使能模式
    - `HVFD_SHFFLE`: 混淆模式
  - `Range` (int): 可变字段最长字节长度（1/2/4字节）
  - `Offset` (int): 可变字段字节偏移量（从0开始）
  - `Data` (str): 可变字段初始值（十六进制字符串）
  - `DataCount` (int): 可变字段变化次数
  - `Step` (int): 可变字段变化步长

**Python示例**：
```python
from scapy.all import Ether, IP, bytes_hex

pkt = Ether(dst='a0:8c:fd:e2:8d:f7') / IP(src='100.1.1.1', dst='120.1.1.1')
pkt_hex = bytes_hex(pkt).decode()

gl.TC.PORT1.CreateCustomStream(
    Name='custom_stream',
    FrameLen=128,
    FrameRate=50,
    TxMode='L3_SINGLE_BURST_MODE',
    BurstCount=3,
    ProHeader=pkt_hex
)
```

---

### 4.4 CreateIPv6Stream函数

**功能**：创建IPv6流（上层协议为UDP），用于**打IPv6流、发送IPv6报文、构造IPv6流量**等场景

**入口参数**：
- `Name` (str, 可选): 流名称
- `Group` (str, 可选): 流组名称
- `FrameLen` (int or list, 可选): 帧长度（字节，不含CRC），范围14-9238
- `Utilization` (int, 可选): 发送带宽利用率（0-100）
- `FrameRate` (int, 可选): 发送速率（pps）
- `TxMode` (str, 必需): 发送模式
  - `L3_CONTINUOUS_MODE`: 连续发送
  - `L3_SINGLE_BURST_MODE`: 单次突发
  - `L3_CONTINUOUS_MULTIBURST_MODE`: 连续多次突发
  - `L3_MULTIBURST_MODE`: 多次突发
- `BurstCount` (int, 可选): 突发包数量
- `DesMac` (str, 必需): 目的MAC地址（格式H.H.H）
- `SrcMac` (str, 必需): 源MAC地址（格式H.H.H）
- `VlanID` (int, 可选): VLAN值
- `Priority` (int, 可选): 优先级，默认0
- `VlanIdMode` (str, 可选): VLAN变化模式
- `VlanIdCount` (int, 可选): VLAN变化次数
- `VlanIdStep` (int, 可选): VLAN变化步长
- `DesIP` (str, 必需): 目的IPv6地址
- `SrcIP` (str, 必需): 源IPv6地址
- `NextHeader` (int, 可选): 下一报头类型，默认59
- `hopLimit` (int, 可选): 跳数限制，默认255
- `traffClass` (int, 可选): 流量类别值，默认0
- `flowLable` (int, 可选): 流标签值
- `PortSpeed` (int, 可选): 端口速率
- `IPMode` (str, 可选): IP地址变化模式
- `IPCount1` (int, 可选): IP变化次数

**Python示例**：
```python
gl.TC.PORT1.CreateIPv6Stream(
    FrameLen=120,
    FrameRate=100,
    TxMode='L3_SINGLE_BURST_MODE',
    BurstCount=1000,
    DesMac='2222-2222-2222',
    SrcMac='1010-9400-0000',
    DesIP='2001::2',
    SrcIP='2001::1'
)
```

---

### 4.5 CreateHost函数

**功能**：创建主机（用于协议仿真），用于**创建主机、协议仿真、ND仿真、DHCP仿真、DHCP Client仿真**等场景

**入口参数**：
- `HostName` (str, 必需): 主机名称
- `Count` (int, 可选): 主机数量，默认1
- `IpVersion` (str, 可选): IP版本，默认ipv4（ipv4/ipv6/both）
- `HostType` (str, 可选): 主机类型，默认normal（normal/IgmpHost/MldHost）
- `Ipv4Addr` (str, 可选): IPv4地址
- `Ipv4AddrGateway` (str, 可选): IPv4网关
- `Ipv4AddrPrefix` (int, 可选): IPv4地址前缀长度
- `Ipv4StepMask` (str, 可选): IPv4步长掩码，默认0.0.0.255
- `Ipv6Addr` (str, 可选): IPv6地址
- `Ipv6StepMask` (int, 可选): IPv6步长掩码
- `LinkLocalAddress` (str, 可选): IPv6 Link Local地址
- `Ipv6AddrGateway` (str, 可选): IPv6网关
- `Ipv6AddrPrefix` (int, 可选): IPv6地址前缀长度
- `LocalMac/MacAddr` (str, 可选): MAC地址
- `MacStepMask` (str, 可选): MAC步长掩码
- `MacCount` (int, 可选): MAC地址变化次数
- `LocalMacModifier` (str, 可选): MAC地址修改参数
- `Count` (int, 可选): Host IP地址数量
- `Increase` (str, 可选): IP地址步长
- `FlagPing` (str, 可选): 是否支持Ping功能（enable/disable）
- `Vlan1` (int, 可选): 第一个Vlan值
- `Vlan2` (int, 可选): 第二个Vlan值
- `VlanId` (int, 可选): VLAN ID（别名）

**Python示例**：
```python
gl.TC.PORT1.CreateHost(
    HostName='host1',
    Ipv6Addr='20::2',
    Ipv6SutAddr='20::1',
    Vlan1=2,
    localmac='0001-0001-0001'
)
```

---

### 4.6 Run函数

**功能**：开始发送流量，用于**开始打流、启动流量发送、开始发包、开始发送、发送流量、RT1发送、TC发送**等场景

**入口参数**：
- `StreamList` (list, 可选): 指定发送的流列表，默认空列表发送所有流
- `ApplyFlag` (bool, 可选): 是否立即应用配置，默认True

**返回值**：
- 成功返回True，失败返回False

**Python示例**：
```python
# 发送所有流
gl.TC.PORT1.Run()

# 发送指定流
gl.TC.PORT1.Run(StreamList=['stream1'])
```

---

### 4.7 Stop函数

**功能**：停止发送流量，用于**停止打流、停止流量发送、停止发包、停止发送**等场景

**入口参数**：
- `StreamList` (list, 可选): 指定停止的流列表，默认空列表停止所有流

**返回值**：
- 成功返回True，失败返回False

**Python示例**：
```python
# 停止所有流
gl.TC.PORT1.Stop()

# 停止指定流
gl.TC.PORT1.Stop(StreamList=['stream1'])
```

---

### 4.8 WaitFor_TxStop函数

**功能**：等待发送停止，用于**等待流量发送完成、等待发包结束、等待打流结束、等待发送**等场景

**入口参数**：
- `maxwaitsecond` (int, 可选): 等待最长时间（秒），默认120

**返回值**：
- 指定时间内未等到发送停止返回False，否则返回True

**Python示例**：
```python
gl.TC.PORT1.WaitFor_TxStop()
gl.TC.PORT1.WaitFor_TxStop(maxwaitsecond=60)
```

---

### 4.9 Clear函数

**功能**：清除端口统计，用于**清除统计、清空计数、重置统计、清除报文计数**等场景

**入口参数**：无

**返回值**：
- 成功返回True，失败返回False

**Python示例**：
```python
gl.TC.PORT1.Clear()
```

---

### 4.10 DeleteAllStream函数

**功能**：删除当前端口上的所有流配置，用于**删除流、清除流配置、删除所有流**等场景

**入口参数**：无

**返回值**：
- 成功返回True，失败返回False

**Python示例**：
```python
gl.TC.PORT1.DeleteAllStream()
```

---

### 4.11 CheckStreamStats函数

**功能**：基于流名称统计检查，推荐使用，用于**验证接收报文数、检查报文计数、收包统计、验证流量统计、检查接收数量、报文计数验证、统计检查**

**注意**：TestCenter不支持此接口，只能统计通过Traffic或CreateStream接口创建的流

**入口参数**：
- `desc` (str, 必需): 检查项的描述信息，位置参数
- `stream` (str, 必需): 流名称，位置参数（支持单流或多流，用逗号分隔，如stream="stream1,stream2,stream3"）
- `rcv_rate`/`rx_rate` (int or str, 可选): 期望的接收速度(pps)
- `tx_rate` (int or str, 可选): 期望的发送速度(pps)
- `tx_bps` (int or str, 可选): 期望的发送速度(bps)
- `rcv_bps`/`rx_bps` (int or str, 可选): 期望的接收速度(bps)
- `rcv_bps_l1`/`rx_bps_l1` (int or str, 可选): 期望的l1层接收速度(bps)
- `tx_bps_l1` (int or str, 可选): 期望的l1层发送速度(bps)
- `rcv_pkt`/`rx_pkt` (int or str, 可选): 期望的接收数量
- `tx_pkt` (int or str, 可选): 期望的发送数量
- `drop_pkt` (int or str, 可选): 期望的丢包数量
- `drop_rate` (str, 可选): 期望的丢包率，如'5%'
- `tx_error`/`rx_error` (int or str, 可选): 期望的错误报文数量（分别表示发送和接收的错误报文）
- `rcv_uti`/`tx_uti`/`rx_uti` (str, 可选): 期望的流量带宽利用率，如'10%'
- `rcv_bytes_rate`/`rx_bytes_rate` (int or str, 可选): 期望的接收字节速率
- `tx_bytes_rate` (int or str, 可选): 期望的发送字节速率
- `errors` (int or str, 可选): 允许的偏差值（整型或百分比字符串，如'10%'表示偏差范围为10%）
- `stop_max_attempt` (int, 可选): 最大检查次数，默认1
- `wait_fixed` (int, 可选): 检查间隔时间（秒），默认0

**返回值**：
- bool值，当返回False时，日志会记录tx_pps、rx_pps、tx_pkts、rx_pkts等信息

**Python示例**：
```python
gl.TC.PORT2.CheckStreamStats(
    '预期接收1000个包',
    stream='stream1',
    rcv_pkt=1000,
    errors=100,
    stop_max_attempt=3,
    wait_fixed=5
)
```

---

### 4.12 CheckPortStats函数

**功能**：基于端口统计检查，配合SetTrig使用，用于**验证触发包、检查过滤报文数、端口统计检查、验证接收数量、统计检查**

**入口参数**：
- `desc` (str, 必需): 检查项的描述信息，位置参数
- `rcv_rate`/`rx_rate` (int, 可选): 期望的接收速度(pps)
- `rcv_bps`/`rx_bps` (int, 可选): 期望的接收速度(bps)
- `rcv_pkt`/`rx_pkt` (int, 可选): 期望的接收数量
- `rcv_trig_rate`/`rx_trig_rate` (int, 可选): 期望的符合触发过滤条件的接收速度
- `rcv_trig_pkt`/`rx_trig_pkt` (int, 可选): 期望的触发过滤条件的接收数量
- `tx_error`/`rx_error` (int, 可选): 期望的错误报文数量（分别表示发送和接收的错误报文）
- `errors` (int or str, 可选): 允许的偏差值（整型或百分比字符串，如'10%'）
- `stop_max_attempt` (int, 可选): 最大检查次数，默认1
- `wait_fixed` (int, 可选): 检查间隔时间（秒），默认0

**返回值**：
- bool值，当返回False时，日志会记录tx_pps、rx_pps、tx_pkts、rx_pkts、rx_trig_pps、rx_trig_pkts等信息

**Python示例**：
```python
gl.TC.PORT2.CheckPortStats(
    '预期收到1000个触发包',
    rcv_trig_pkt=1000,
    errors=100,
    stop_max_attempt=3,
    wait_fixed=5
)
```

---

### 4.13 SetTrig函数

**功能**：设置报文过滤触发器，用于**设置过滤、配置报文过滤、设置触发条件**等场景

**说明**：
- 每个trig只支持1-2个，每个4字节或3字节长度
- 只支持2个模式，逻辑为&&（与）或||（或）
- 偏移量从0开始计数
- Trig为16进制和10进制兼容
- IPv4: 取4字节源IP地址或6字节的源MAC地址为trig
- IPv6: 取源IPv6地址前6字节 && 后6字节为trig: SetTrig 22 "0x00 0x01 0x00 0x00 0x00 0x00" "&&" 32 "0x00 0x00 0x00 0x00 0x00 0x02"

**入口参数**：
- `offset1` (int, 必需): 第一个过滤条件偏移量（从哪个字节开始）
- `pattern1` (str, 必需): 第一个过滤条件匹配模式（十六进制字符串）
- `TrigMode` (str, 可选): 设置两个条件之间过滤条件的逻辑模式
- `offset2` (int, 可选): 第二个过滤条件偏移量
- `pattern2` (str, 可选): 第二个过滤条件匹配模式

**返回值**：
- 成功返回True，失败返回False

**限制**：
- 最多支持2个过滤条件
- 每个过滤条件长度不大于6字节

**Python示例**：
```python
# IPv4 源IP过滤
gl.TC.PORT2.SetTrig(26, "0x78 0x01 0x01 0x01", "&&", 30, "0x02 0x02 0x02 0x02")

# IPv6 过滤
gl.TC.PORT2.SetTrig(22, "0x00 0x01 0x00 0x00 0x00 0x00", "&&", 32, "0x00 0x00 0x00 0x00 0x00 0x02")

# 单条件
gl.TC.PORT2.SetTrig(52, "0x00 0x02 0x00")

# 使用IP地址
gl.TC.PORT2.SetTrig(26, "192.168.1.1", "&&", 55, "0x45 0x00 0xA1 0x00 0x00 0x00")
```

---

### 4.14 GetPortInfo函数

**功能**：获取端口统计信息，用于**获取统计、获取报文数、手动查询统计、统计查询、报文计数查询**等场景

**入口参数**：
- `stat_name` (str, 必需): 统计项名称（支持多个参数）

**可用统计项**：
- `RcvPkt`: 接收的报文数
- `TmtPkt`: 发送的报文数
- `RcvTrig`: 接收触发过滤的报文数
- `RcvTrigRate`: 接收触发过滤的报文速率
- `RcvTrigByte`: 接收触发过滤的报文Byte数
- `RcvByte`: 接收的Byte数
- `RcvByteRate`: 接收的Byte速率
- `RcvPktRate`: 接收的报文速率
- `TmtPktRate`: 发送的报文速率
- `TxSigPKt`: 发送带sig标记的报文数
- `RxSigPKt`: 接收带sig标记的报文数

**返回值**：
- 成功返回result: list（列表元素为各统计项对应的统计值）
- 失败返回False

**Python示例**：
```python
# 获取单个统计项
count = gl.TC.PORT2.GetPortInfo('RcvTrig')
print(count[0])

# 获取多个统计项
tmt_pkt_rate, tmt_pkt = gl.TC.PORT1.GetPortInfo("TmtPktRate", "TmtPkt")
```

---

## 5. 函数选择指南

### 5.1 测试点关键词与函数映射

根据测试点中的描述性文字，自动选择对应的测试仪函数：

| 测试点关键词 | 对应函数 | 使用场景 |
|-------------|---------|---------|
| 打流、发送流量、打单播流、打IPv4流、发包、TC发送、RT1发送、测试仪发送、构造流量 | CreateIPStream | 发送普通IPv4 UDP报文 |
| 打UDP流、发送UDP报文、构造UDP流量 | CreateUDPStream | 发送UDP协议报文 |
| 打自定义报文、构造特定报文、打特殊报文、构造DHCP报文、构造协议报文 | CreateCustomStream | 发送自定义格式报文 |
| 打IPv6流、发送IPv6报文、构造IPv6流量 | CreateIPv6Stream | 发送IPv6报文 |
| 创建主机、协议仿真、ND仿真、DHCP仿真 | CreateHost | 创建协议仿真主机 |
| 开始打流、启动流量发送、开始发包、开始发送 | Run() | 启动流量发送 |
| 停止打流、停止流量发送、停止发包、停止发送 | Stop() | 停止流量发送 |
| 等待流量发送完成、等待发包结束、等待打流结束、等待发送 | WaitFor_TxStop() | 等待流量发送完成 |
| 清除统计、清空计数、重置统计、清除报文计数 | Clear() | 清除统计信息 |
| 删除流、清除流配置、删除所有流 | DeleteAllStream() | 删除所有流 |
| 检查流统计、验证接收报文数、检查报文计数、收包统计、验证流量统计、检查接收数量、报文计数验证 | CheckStreamStats | 验证流统计（推荐） |
| 验证触发包、检查过滤报文数、端口统计检查、验证接收数量 | CheckPortStats | 验证端口统计 |
| 设置过滤、配置报文过滤、设置触发条件 | SetTrig | 配置报文过滤触发器 |
| 获取统计、获取报文数、手动查询统计、统计查询、报文计数查询 | GetPortInfo | 获取统计信息 |

### 5.2 测试步骤识别模式

典型测试点中的测试步骤描述：

**场景1：发送流量并验证接收**
- 测试点描述："RT1发送目的MAC为xxx的报文" → 使用CreateIPStream构造流
- 测试点描述："RT1流量发送正常，报文计数增加" → 使用Run()发送流量
- 测试点描述："预期接收1000个包" → 使用CheckStreamStats检查统计

**场景2：配置后验证转发**
- 测试点描述："配置静态MAC后的流量转发验证" → 使用CreateIPStream + Run() + CheckStreamStats
- 测试点描述："RT1发送源MAC为xxx的报文进入DUT1" → 使用CreateIPStream构造指定源MAC的流

**场景3：构造特殊报文**
- 测试点描述："构造DHCP Discover报文" → 使用CreateCustomStream构造报文
- 测试点描述："发送广播报文" → 使用CreateIPStream，DesMac设置为广播地址

---

## 6. 约束条件

- 上述脚本片段均需在对应的topox和conftest环境下使用，实际生成时需转为实际组网中的接口和设备
- 测试仪端口命名需与topox文件中定义一致
- 使用Scapy库构造报文时，需确保Scapy库已安装：`pip install scapy`
- 流量创建前建议先调用DeleteAllStream()清除旧流
- 获取统计前需确保流量已发送完成（使用atf_wait等待或WaitFor_TxStop）
- L3_CONTINUOUS_MODE连续模式必须手动Stop()停止流
- L3_SINGLE_BURST_MODE单次突发模式会自动停止，但也可以手动Stop()
- Clear()只清除统计不删除流，DeleteAllStream()删除流配置
- SetTrig常与CheckPortStats配合使用，用于精确统计特定报文
- SetTrig最多支持2个过滤条件，每个条件长度不大于6字节
- errors参数允许一定的误差范围，避免因网络抖动导致测试失败
- 可以连续调用CreateIPStream创建多条流，然后单次Run()发送所有流
- 测试完成后必须调用DeleteAllStream()清理所有流配置
- 使用GetPortInfo时在接收端口调用Clear()清空统计
