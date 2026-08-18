# 测试仪API合法调用校验库

**版本**: v1.0  
**创建日期**: 2026-05-20  
**用途**: 定义合法的测试仪API调用，用于脚本矫正时校验

---

## 一、校验机制

### 1.1 校验流程

```
Step 1: 从脚本中提取所有测试仪API调用
    └── 正则匹配: gl\.(TM|TC|STM|TestMaster\d*|TestCenter\d*)\.\w+

Step 2: 分离对象调用和API名称
    └── 例如: gl.TM.PORT1.CreateTraffic → API名称 = CreateTraffic

Step 3: 与合法API列表比对
    ├── API名称在列表中 → ✅ 合法
    └── API名称不在列表中 → ❌ 错误，标记为TM_API_NOT_EXISTS

Step 4: 检查参数名合法性
    ├── 参数名在合法参数列表中 → ✅ 合法
    └── 参数名不在列表中 → ❌ 错误，标记为TM_PARAM_NAME_ERROR
```

---

## 二、合法API名称列表

### 2.1 流量创建API（L23层）

| API名称 | 功能 | 合法参数 | 示例 |
|---------|------|----------|------|
| `CreateTraffic` | 创建流量对象 | TrafficName | `gl.TM.PORT1.CreateTraffic(TrafficName='traffic1')` |
| `CreateStream` | 创建基础流量流 | StreamName, FrameLen, DesMac, SrcMac, VlanId等 | `traffic.CreateStream(StreamName='s1', FrameLen=[128])` |
| `CreateIPStream` | 创建IPv4流量流 | DesIP, SrcIP, Protocol, FrameLen等 | `gl.TM.PORT1.CreateIPStream(DesIP='10.1.1.1')` |
| `CreateIPv6Stream` | 创建IPv6流量流 | DesIP, SrcIP, Ipv6Gateway, FrameLen等 | `gl.TM.PORT1.CreateIPv6Stream(DesIP='2001::1')` |
| `CreateTCPStream` | 创建TCP流量流 | DesIP, SrcIP, DesPort, SrcPort等 | `gl.TM.PORT1.CreateTCPStream(DesPort=80)` |
| `CreateUDPStream` | 创建UDP流量流 | DesIP, SrcIP, DesPort, SrcPort等 | `gl.TM.PORT1.CreateUDPStream(DesPort=53)` |
| `CreateICMPStream` | 创建ICMP流量流 | DesMac, SrcMac, FrameLen等 | `gl.TM.PORT1.CreateICMPStream()` |
| `CreateICMPv6Stream` | 创建ICMPv6流量流 | DesIP, SrcIP等 | `gl.TM.PORT1.CreateICMPv6Stream()` |
| `CreateARPStream` | 创建ARP流量流 | DesMac, SrcMac, TargetIp等 | `gl.TM.PORT1.CreateARPStream(TargetIp='10.1.1.1')` |
| `CreateCustomStream` | 创建自定义流量流 | StreamName, FrameLen, Payload等 | `gl.TM.PORT1.CreateCustomStream(Payload='DEADBEEF')` |
| `CreateVLANStream` | 创建VLAN流量流 | VlanId, FrameLen等 | `gl.TM.PORT1.CreateVLANStream(VlanId=100)` |
| `CreateMPLSStream` | 创建MPLS流量流 | MplsLabel, FrameLen等 | `gl.TM.PORT1.CreateMPLSStream(MplsLabel=100)` |
| `CreateVXLANStream` | 创建VXLAN流量流 | Vni, FrameLen等 | `gl.TM.PORT1.CreateVXLANStream(Vni=100)` |

**⚠️ 注意**: `CreateIPv6Traffic`、`CreateIPv4Traffic`、`CreateTrafficStream` 等API**不存在**，是常见错误

---

### 2.2 Profile创建API

| API名称 | 功能 | 合法参数 | 示例 |
|---------|------|----------|------|
| `CreateProfile` | 创建流量Profile | Name, Type, TrafficLoad, TrafficLoadUnit等 | `traffic.CreateProfile(Name='p1', Type='Constant')` |
| `DestroyProfile` | 销毁Profile | Name | `traffic.DestroyProfile(Name='p1')` |

---

### 2.3 流量控制API

| API名称 | 功能 | 合法参数 | 示例 |
|---------|------|----------|------|
| `StartTraffic` | 启动流量发送 | ProfileList, ClearStatistic, FlagArp等 | `gl.TM.PORT1.StartTraffic(ProfileList=['p1'])` |
| `StopTraffic` | 停止流量发送 | ProfileList | `gl.TM.PORT1.StopTraffic(ProfileList=['p1'])` |
| `Run` | 启动端口流量 | 端口列表 | `gl.TM.Run([gl.TM.PORT1, gl.TM.PORT2])` |
| `Stop` | 停止端口流量 | 端口列表 | `gl.TM.Stop([gl.TM.PORT1])` |
| `Pause` | 暂停流量 | 端口列表 | `gl.TM.Pause([gl.TM.PORT1])` |
| `Resume` | 恢复流量 | 端口列表 | `gl.TM.Resume([gl.TM.PORT1])` |
| `Clear` | 清除统计/配置 | ObjectType ('Stats'/'Config') | `gl.TM.Clear('Stats')` |
| `Reset` | 重置端口 | 无 | `gl.TM.PORT1.Reset()` |

**⚠️ 注意**: `StartStream`、`StopStream`、`RunStream` 等API**不存在**

---

### 2.4 统计API

| API名称 | 功能 | 合法参数 | 返回值 | 示例 |
|---------|------|----------|--------|------|
| `CreateStaEngine` | 创建统计引擎 | StaEngineName, StaType | StaEngine对象 | `gl.TM.PORT1.CreateStaEngine(StaEngineName='sta1')` |
| `GetStreamStats` | 获取流统计 | StreamName, 统计项名称 | 统计值列表 | `staEngine.GetStreamStats('s1', 'TxFrames')` |
| `GetPortStats` | 获取端口统计 | 统计项名称 | 统计值 | `gl.TM.PORT1.GetPortStats('TxSigFrames')` |
| `CheckPortStats` | 检查端口统计 | 描述, rx_rate, tx_rate等 | None（自动验证） | `gl.TM.PORT1.CheckPortStats('验证', rx_rate=1000)` |
| `CheckStreamStats` | 检查流统计 | 描述, stream, tx_pkt等 | None（自动验证） | `gl.TM.PORT1.CheckStreamStats('验证', stream='s1')` |
| `CleanPortStats` | 清除端口统计 | 无 | None | `staEngine.CleanPortStats()` |

**统计项名称列表**:
- `TxSigFrames`: 发送帧数（带签名）
- `RxSigFrames`: 接收帧数（带签名）
- `TxFrames`: 发送帧数
- `RxFrames`: 接收帧数
- `TxRateFrames`: 发送速率（帧/秒）
- `RxRateFrames`: 接收速率（帧/秒）
- `TxSignatureRate`: 发送签名速率
- `TxFps`: 发送帧率
- `RxFps`: 接收帧率
- `TxBps`: 发送比特率
- `RxBps`: 接收比特率
- `TxByteCount`: 发送字节数
- `RxByteCount`: 接收字节数

**⚠️ 注意**: `GetTxFrames`、`GetRxFrames`、`CheckTraffic` 等API**不存在**

---

### 2.5 Router创建API（HLAPI协议层）

| API名称 | 功能 | Router类型参数 | 示例 |
|---------|------|----------------|------|
| `CreateRouter` | 创建协议Router | Bgpv4Router, Bgpv6Router, Ospfv2Router等 | `gl.TM.PORT1.CreateRouter(Bgpv4Router)` |
| `SetSession` | 设置Router会话 | 各种协议参数 | `router.SetSession(LocalAs=65001)` |
| `Enable` | 启用Router | 无 | `router.Enable()` |
| `StartRouter` | 启动Router | 无 | `router.StartRouter()` |
| `StopRouter` | 停止Router | 无 | `router.StopRouter()` |
| `DestroyRouter` | 销毁Router | 无 | `router.DestroyRouter()` |

**合法Router类型列表**:
- `Bgpv4Router`: BGP IPv4 Router
- `Bgpv6Router`: BGP IPv6 Router
- `Ospfv2Router`: OSPFv2 Router
- `Ospfv3Router`: OSPFv3 Router
- `IsisRouter`: IS-IS Router
- `RipRouter`: RIP Router
- `RipngRouter`: RIPng Router
- `LdpRouter`: LDP Router
- `PimRouter`: PIM Router
- `IgmpRouter`: IGMP Router
- `MldRouter`: MLD Router
- `Dhcpv4ServerRouter`: DHCPv4 Server
- `Dhcpv6ServerRouter`: DHCPv6 Server

---

### 2.6 用户模拟API

| API名称 | 功能 | 说明 | 示例 |
|---------|------|------|------|
| `CreateRouter` (PPPoE) | 创建PPPoE客户端 | RouterType='PPPoEClient' | `gl.TM.PORT1.CreateRouter(RouterType='PPPoEClient')` |
| `CreateRouter` (DHCP) | 创建DHCP客户端 | RouterType='DHCPv4Client'等 | `gl.TM.PORT1.CreateRouter(RouterType='DHCPv4Client')` |
| `CreateHost` | 创建Host对象 | 用于用户模拟 | `gl.TM.PORT1.CreateHost()` |

---

### 2.7 流量销毁/清理API

| API名称 | 功能 | 合法参数 | 示例 |
|---------|------|----------|------|
| `DestroyStream` | 销毁流 | StreamName | `traffic.DestroyStream(StreamName='s1')` |
| `DestroyTraffic` | 销毁流量对象 | TrafficName | `gl.TM.PORT1.DestroyTraffic(TrafficName='t1')` |
| `DestroyStaEngine` | 销毁统计引擎 | StaEngineName | `gl.TM.PORT1.DestroyStaEngine(StaEngineName='sta1')` |
| `DeleteAllStream` | 删除所有流 | 无 | `gl.TM.DeleteAllStream()` |

---

### 2.8 端口配置API

| API名称 | 功能 | 合法参数 | 示例 |
|---------|------|----------|------|
| `SetPortAddress` | 设置端口IPv4地址 | IpAddr, MacAddr, Gateway等 | `gl.TM.PORT1.SetPortAddress(IpAddr='10.1.1.1')` |
| `SetPortIPv6Address` | 设置端口IPv6地址 | Ipv6Addr, Gateway等 | `gl.TM.PORT1.SetPortIPv6Address(Ipv6Addr='2001::1')` |
| `SetTxSpeed` | 设置发送速率 | SpeedPercentage | `gl.TM.PORT1.SetTxSpeed(SpeedPercentage=50)` |
| `SetTxMode` | 设置发送模式 | Mode ('Continuous'/'Burst') | `gl.TM.PORT1.SetTxMode(Mode='Continuous')` |
| `Reserve` | 预留端口 | 无 | `gl.TM.PORT1.Reserve()` |
| `Unreserve` | 释放端口 | 无 | `gl.TM.PORT1.Unreserve()` |

---

### 2.9 抓包API

| API名称 | 功能 | 合法参数 | 示例 |
|---------|------|----------|------|
| `StartCapture` | 启动抓包 | BufferSize | `gl.TM.PORT1.StartCapture(BufferSize=10000)` |
| `StopCapture` | 停止抓包 | 无 | `gl.TM.PORT1.StopCapture()` |
| `ReturnCaptureCount` | 获取抓包数量 | 无 | `count = gl.TM.PORT1.ReturnCaptureCount()` |
| `ReturnCapturePkt` | 获取抓包数据 | PktIndex | `pkt = gl.TM.PORT1.ReturnCapturePkt(PktIndex=0)` |

---

## 三、常见错误API对照表

| 错误API | 正确API | 错误原因 |
|---------|---------|----------|
| ❌ `CreateIPv6Traffic()` | ✅ `CreateTraffic()` + `CreateStream(L3='IPv6')` | API不存在 |
| ❌ `CreateIPv4Traffic()` | ✅ `CreateTraffic()` + `CreateStream()` | API不存在 |
| ❌ `StartStream()` | ✅ `StartTraffic()` 或 `Run()` | API不存在 |
| ❌ `StopStream()` | ✅ `StopTraffic()` 或 `Stop()` | API不存在 |
| ❌ `RunStream()` | ✅ `Run()` | API不存在 |
| ❌ `GetTxFrames()` | ✅ `GetStreamStats('TxFrames')` | API不存在 |
| ❌ `GetRxFrames()` | ✅ `GetStreamStats('RxFrames')` | API不存在 |
| ❌ `CheckTraffic()` | ✅ `CheckStreamStats()` 或 `GetStreamStats()` | API不存在 |
| ❌ `GetTxCount()` | ✅ `GetPortStats('TxSigFrames')` | API不存在 |
| ❌ `GetRxCount()` | ✅ `GetPortStats('RxSigFrames')` | API不存在 |
| ❌ `SendTraffic()` | ✅ `StartTraffic()` 或 `Run()` | API不存在 |
| ❌ `PauseStream()` | ✅ `Pause()` | API不存在 |
| ❌ `ResumeStream()` | ✅ `Resume()` | API不存在 |
| ❌ `ClearStreamStats()` | ✅ `CleanPortStats()` | API不存在 |
| ❌ `GetTrafficStats()` | ✅ `GetStreamStats()` | API不存在 |

---

## 四、合法参数名称列表

### 4.1 MAC地址参数

| 正确参数 | 错误参数 | 类型 | 说明 |
|----------|----------|------|------|
| ✅ `DesMac` | ❌ `EthDst`, `DstMac`, `DestMac` | str | 目的MAC地址 |
| ✅ `SrcMac` | ❌ `EthSrc`, `SrcMacAddr` | str | 源MAC地址 |

**格式**: `XX:XX:XX:XX:XX:XX`（冒号分隔）

---

### 4.2 IP地址参数

| 正确参数 | 错误参数 | 类型 | 说明 |
|----------|----------|------|------|
| ✅ `DesIP` | ❌ `Ipv6DstAddress`, `Ipv4DstAddress`, `DstIP` | str | 目的IP地址（IPv4/IPv6通用） |
| ✅ `SrcIP` | ❌ `Ipv6SrcAddress`, `Ipv4SrcAddress`, `SrcIPAddr` | str | 源IP地址（IPv4/IPv6通用） |
| ✅ `Ipv6Gateway` | ❌ `Gateway`（用于IPv6时）, `IPv6Gateway` | str | IPv6网关地址 |
| ✅ `Gateway` | ❌ 无 | str | IPv4网关地址 |

**重要**: IPv4和IPv6统一使用 `DesIP`/`SrcIP`

---

### 4.3 端口参数

| 正确参数 | 错误参数 | 类型 | 说明 |
|----------|----------|------|------|
| ✅ `DesPort` | ❌ `DstPort`, `DestPort` | int | TCP/UDP目的端口 |
| ✅ `SrcPort` | ❌ 无 | int | TCP/UDP源端口 |

---

### 4.4 VLAN参数

| 正确参数 | 错误参数 | 类型 | 说明 |
|----------|----------|------|------|
| ✅ `VlanId` | ❌ `VLAN`, `VlanID`, `vlan_id` | int | VLAN ID（**I大写d小写**） |
| ✅ `VlanPriority` | ❌ 无 | int | VLAN优先级（0-7） |
| ✅ `VlanTpid` | ❌ 无 | int | VLAN TPID标签 |

---

### 4.5 报文参数

| 正确参数 | 错误参数 | 类型 | 说明 |
|----------|----------|------|------|
| ✅ `FrameLen=[128]` | ❌ `FrameLen=128` | **list** | 报文长度（**必须是列表**） |
| ✅ `FrameCount` | ❌ 无 | int | 报文数量 |
| ✅ `Rate` | ❌ 无 | int | 发送速率（百分比0-100） |

---

### 4.6 流量名称参数

| 正确参数 | 错误参数 | 类型 | 说明 |
|----------|----------|------|------|
| ✅ `StreamName` | ❌ `Name`, `Stream` | str | 流名称 |
| ✅ `TrafficName` | ❌ 无 | str | 流量对象名称 |
| ✅ `ProFileName` | ❌ `Profile` | str | Profile名称 |
| ✅ `StaEngineName` | ❌ 无 | str | 统计引擎名称 |

---

## 五、校验执行规范

### 5.1 检测正则表达式

```regex
# 提取所有测试仪API调用
检测模式: gl\.(TM|TC|STM|TestMaster\d*|TestCenter\d*|SMB)\.(\w+)

# 提取API名称和参数
分解: gl.{设备名}.{API名}({参数列表})

# 提取参数名
参数检测: (\w+)\s*=\s*
```

### 5.2 校验步骤

```python
def validate_testmaster_api(script_path):
    """校验测试仪API调用"""
    
    # Step 1: 提取API调用
    api_calls = extract_api_calls(script_path)
    
    # Step 2: 校验API名称
    for call in api_calls:
        api_name = call['api_name']
        if api_name not in LEGAL_API_LIST:
            # ❌ 错误：API不存在
            errors.append({
                'code': 'TM_API_NOT_EXISTS',
                'line': call['line'],
                'api_name': api_name,
                'suggestion': find_similar_api(api_name)  # 查找相似的正确API
            })
        
        # Step 3: 校验参数名
        for param_name in call['params']:
            if param_name not in LEGAL_PARAM_LIST:
                # ❌ 错误：参数名不正确
                errors.append({
                    'code': 'TM_PARAM_NAME_ERROR',
                    'line': call['line'],
                    'param_name': param_name,
                    'correct': find_correct_param(param_name)
                })
    
    return errors
```

---

## 六、API相似度匹配

当检测到API名称不存在时，尝试匹配相似的正确API：

| 错误API | 相似正确API | 匹配规则 |
|---------|-------------|----------|
| `CreateIPv6Traffic` | `CreateTraffic` + `CreateIPv6Stream` | 包含'IPv6'和'Traffic' |
| `StartStream` | `StartTraffic` | 'Stream' → 'Traffic' |
| `GetTxFrames` | `GetStreamStats('TxFrames')` | 包含'Tx'和'Frames' |
| `SendTraffic` | `StartTraffic` | 'Send' → 'Start' |

---

## 七、版本维护

- **v1.0**: 初始版本，包含基础流量、统计、Router等API
- **后续**: 根据测试仪操作目录更新同步添加新API

**参考文档**:
- `/home/h16540/project/h16540/测试仪操作/测试仪完整KE文档/`
- `examples/basic_traffic_examples.md`
- `examples/protocol_router_examples.md`