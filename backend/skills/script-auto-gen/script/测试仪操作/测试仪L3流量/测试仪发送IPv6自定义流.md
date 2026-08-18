
#  测试仪模拟L3层IPv6自定义流量构造和检查方法
- 测试仪可以构造L3的IPv6层自定义流量,手动指定报文的源地址和目的地址
## 1. 测试仪模拟L3层IPv6自定义流量业务介绍
1. **测试仪构造L3层IPv6自定义流量方法**
- 测试仪支持custom流量,指定IPv6报文的源、目的地址

2. **KE作者**
- 作者: guorao 23702

## 2. 测试仪创建持续流量
- 注意: 网络拓扑中DUTx/RTx为网络设备,TM/SMB/TC等一般为网络测试仪
- 创建的流为持续发送流

### 2.1 测试仪构造custom IPv6流量
- 本节只说明构建IPv6的自定义流量(手动构造报文IPv6源、IPv6目的等参数)
- 本示例流为持续流量
#### 2.1.1 **脚本片段测试组网（设备+连接）**
- 测试网络拓扑和脚本代码片段如下：
- 示例构造报文流向为 TM.PORT2-> DUT1 -> TM.PORT1

```python
devices：
    DUT1,TM                                     #待测设备
ports：                                         #待测设备的接口
    DUT1[PORT1]
    DUT1[PORT2]
    TM[PORT1]
    TM[PORT2]
links:                                          #设备间的接口连线
    link1：DUT1.PORT1 to TM.PORT1
    link1：DUT1.PORT2 to TM.PORT2
```

#### 2.1.2 **脚本片段示例**

```python
## 网络测试仪构造目标为的三层流量
## 提取DUT1 PORT2接口的MAC地址,作为3层报文的Ethernet目的地址
port2_mac = gl.DUT1.getStringValue(
    cmd=f'display interface {gl.DUT1.PORT2.l3intf}',
    target=['hardware address'],
    match='first',
    rule=2,
    is_strict=False
)

atf_logs(f'提取的DUT1 PORT1 mac地址为{port2_mac}','info')
# 将MAC地址转为 00:00:00:00:00:00格式
s = port2_mac.replace("-", "")
port2_mac_format = ":".join(s[i:i+2] for i in range(0, len(s), 2))
print(f'mac地址格式化为{port2_mac_format}')


## 创建流量发送引擎对象
traffic1=gl.TM.PORT2.CreateTraffic(TrafficName='to_ospf1')
## 创建流量发送引擎的特性参数,为 1000 fps流量
traffic1.CreateProfile(
    Name='profile1', # 必选,str。流量发送引擎名称
    Type='Constant', # 可选,str。流量发送类型,为Constant/Burst，默认值 Constant,
    TrafficLoad=1000, # 可选,int。流量的负荷（结合流量的单位设置该值），默认值10
    TrafficLoadUnit='fps', # 可选,str。流量速率单位，可取值:fps/kbps/mbps/percent，默认值percent
)
## 在TM.PORT2端口创建三层流量,IPv6报文目的地址为105::1起始递增的50个ip地址,IPv6源地址为TM.PORT1的ip地址,网关为DUT1.PORT2的IP地址
stream1=traffic1.CreateStream(
    StreamName='stream1',           # 必选, str。报文流名称
    FrameLen=[128],                 # 可选, list。 报文指定长度
    EthSrc="00:01:00:01:00:01",     # 可选,str。报文的MAC源地址
    EthDst=port2_mac_format,        # 必选,str。报文的MAC目的地址,L3流量要求为测试仪连接设备的MAC地址,以走三层转发
    Ipv6SrcAddress=gl.TM.PORT2.ip6, # 必选,str。 报文的IPv6源地址
    IPv6Gateway=gl.DUT1.PORT2.ip6,  # 必选,str。报文的IPv6网关地址
    Ipv6DstAddressMode='increment', # 可选,str。报文的IPv6目的地址变化类型
    Ipv6DstAddressCount=50,         # 可选,int。报文的IPv6目的地址个数
    Ipv6DstAddressStep='::1',   # 可选,str。报文的IPv6目的地址变化步进
    Ipv6DstAddress="105::1",        # 可选,str。报文的IPv6目的地址初始值
    ProFileName='profile1'          # 必选,str。stream使用的流量模型名称
)
if stream1:
    # 创建流量发送接口流量统计对象
    staEngine2 = gl.TM.PORT2.CreateStaEngine(StaEngineName='staEngine2', StaType='Statistics')
    # 创建流量接收接口流量统计对象
    staEngine1 = gl.TM.PORT1.CreateStaEngine(StaEngineName='staEngine1', StaType='Statistics')
    # 确认测试仪接收流量未丢包
    with atf_assert('发送流量:stream1,检查stream1流量未丢包') as ars:
        # 发送流量前清除发送端和接收端的统计
        staEngine2.CleanPortStats()
        staEngine1.CleanPortStats()
        arp_result = gl.TM.PORT2.StartTraffic(ProfileList=['profile1'],ClearStatistic=1,FlagArp=True)
        if not arp_result:
            atf_logs('ARP学习失败,请检查流量配置','warn')
        for i in range(3):
            txrate = staEngine2.GetStreamStats('stream1','TxSignatureRate')
            atf_wait(f'初始流量发出稳定,速率:{txrate}',5)
            expect_rate = 1000*0.1
            if txrate[0] > expect_rate:
                gl.TM.PORT2.StopTraffic(ProfileList=['profile1'])
                atf_wait('等待发送端流量停止发送',5)
                txrate,txfames = staEngine2.GetStreamStats('stream1','TxRateFrames','TxFrames')
                rxrate,rxfames = staEngine1.GetStreamStats('stream1','RxRateFrames','RxFrames')
                if (txfames > 0) and (rxfames != txfames):
                    atf_logs(f'流量出现丢包!,发出报文数{txfames},接收报文数{rxfames}','error')
                    break
                else:
                    ars.append(True)
                    break
            else:
                continue
else:
    atf_logs('stream1流量创建失败!','warn')
...

# 业务完成后要清除创建的流量
gl.TM.PORT2.StopTraffic()
traffic1.DestroyStream(StreamName="stream1")
traffic1.DestroyProfile(Name="profile1") 
gl.TM.PORT2.DestroyTraffic(TrafficName = "to_ospf1")

```

#### 2.1.3 **约束条件**

- 上述仅为脚本片段，实际生成时**需转为实际组网中的接口和设备**,
- 注意**三层流量的Ethernet目的地址必须为设备接口的MAC地址,以走3层转发**
- 注意**流量检查不要自创封装函数,严格按照以上脚本片段样式去生成**


### 2.2 测试仪构造携带VLAN的custom IPv6流量
- 本节只说明构建IPv6的自定义流量(手动构造报文MAC源地址、MAC目的地址、VLAN ID、IPv6源、IPv6目的地址等参数)
- 本示例流为持续流量
#### 2.2.1 **脚本片段测试组网（设备+连接）**
- 测试网络拓扑和脚本代码片段如下：
- 示例构造报文流向为 TM.PORT2-> DUT1 -> TM.PORT1

```python
devices：
    DUT1,TM                                     #待测设备
ports：                                         #待测设备的接口
    DUT1[PORT1]
    DUT1[PORT2]
    TM[PORT1]
    TM[PORT2]
links:                                          #设备间的接口连线
    link1：DUT1.PORT1 to TM.PORT1
    link1：DUT1.PORT2 to TM.PORT2
```

#### 2.2.2 **脚本片段示例**

```python
# 网络测试仪构造带VLAN ID的IPv6流量
port2_sub1_vlan = gl.DUT1.getStringValue(
    cmd=f'''
        ctrl+z
        system-view 
        interface {gl.DUT1.PORT2.l3intf}.1
        display this
    ''',
    target=['vlan-type dot1q vid'],
    match='first',
    rule=3,
    is_strict=False
)
## 提取DUT1 PORT2接口的MAC地址,作为3层报文的Ethernet目的地址
port2_mac = gl.DUT1.getStringValue(
    cmd=f'display interface {gl.DUT1.PORT2.l3intf}',
    target=['hardware address'],
    match='first',
    rule=2,
    is_strict=False
)

atf_logs(f'提取的DUT1 PORT1 mac地址为{port2_mac}','info')
# 将MAC地址转为 00:00:00:00:00:00格式
s = port2_mac.replace("-", "")
port2_mac_format = ":".join(s[i:i+2] for i in range(0, len(s), 2))
print(f'mac地址格式化为{port2_mac_format}')


## 创建流量发送引擎对象
traffic1=gl.TM.PORT2.CreateTraffic(TrafficName='to_ospf1')
## 创建流量发送引擎的特性参数,为 1000 fps流量
traffic1.CreateProfile(
    Name='profile1', # 必选,str。流量发送引擎名称
    Type='Constant', # 可选,str。流量发送类型,为Constant/Burst，默认值 Constant,
    TrafficLoad=1000, # 可选,int。流量的负荷（结合流量的单位设置该值），默认值10
    TrafficLoadUnit='fps', # 可选,str。流量速率单位，可取值:fps/kbps/mbps/percent，默认值percent
)
## 在TM.PORT2端口创建三层流量,IPv6报文目的地址为105::1起始递增的50个ip地址,IPv6源地址为TM.PORT1的ip地址,网关为DUT1.PORT2的IP地址
stream1=traffic1.CreateStream(
    StreamName='stream1',
    FrameLen=[128],                 # 可选, list。 报文指定长度
    EthSrc="00:01:00:01:00:01",     # 可选,str。报文的MAC源地址
    EthDst=port2_mac_format,        # 必选,str。报文的MAC目的地址,L3流量要求为测试仪连接设备的MAC地址,以走三层转发
    vlanid=port2_sub1_vlan,         # 必选,int。报文流使用初始Vlan值
    VlanIdCount=1,                  # 可选,int。报文流使用VLAN个数
    VlanIdStep=1,                   # 可选,int。报文流使用VLAN递增时的步长
    Ipv6SrcAddress=gl.TM.PORT2.ip,  # 必选,str。 报文的IPv6源地址
    IPv6Gateway=gl.DUT1.PORT2.ip,   # 必选,str。报文的IPv6网关地址
    Ipv6DstAddressMode='increment', # 可选,str。报文的IPv6目的地址变化类型
    Ipv6DstAddressCount=50,         # 可选,int。报文的IPv6目的地址个数
    Ipv6DstAddressStep='0.0.0.1',   # 可选,str。报文的IPv6目的地址变化步进
    Ipv6DstAddress="105::1",        # 可选,str。报文的IPv6目的地址初始值
    ProFileName='profile1'          # 必选,str。stream使用的流量模型名称
)
if stream1:
    # 创建流量发送接口流量统计对象
    staEngine2 = gl.TM.PORT2.CreateStaEngine(StaEngineName='staEngine2', StaType='Statistics')
    # 创建流量接收接口流量统计对象
    staEngine1 = gl.TM.PORT1.CreateStaEngine(StaEngineName='staEngine1', StaType='Statistics')
    # 确认测试仪接收流量未丢包
    with atf_assert('发送流量:stream1,检查stream1流量未丢包') as ars:
        # 发送流量前清除发送端和接收端的统计
        staEngine2.CleanPortStats()
        staEngine1.CleanPortStats()
        arp_result = gl.TM.PORT2.StartTraffic(ProfileList=['profile1'],ClearStatistic=1,FlagArp=True)
        if not arp_result:
            atf_logs('ARP学习失败,请检查流量配置','warn')
        for i in range(3):
            txrate = staEngine2.GetStreamStats('stream1','TxSignatureRate')
            atf_wait(f'初始流量发出稳定,速率:{txrate}',5)
            expect_rate = 1000*0.1
            if txrate[0] > expect_rate:
                gl.TM.PORT2.StopTraffic(ProfileList=['profile1'])
                atf_wait('等待发送端流量停止发送',5)
                txrate,txfames = staEngine2.GetStreamStats('stream1','TxRateFrames','TxFrames')
                rxrate,rxfames = staEngine1.GetStreamStats('stream1','RxRateFrames','RxFrames')
                if (txfames > 0) and (rxfames != txfames):
                    atf_logs(f'流量出现丢包!,发出报文数{txfames},接收报文数{rxfames}','error')
                    break
                else:
                    ars.append(True)
                    break
            else:
                continue
else:
    atf_logs('stream1流量创建失败!','warn')
...

# 业务完成后要清除创建的流量
gl.TM.PORT2.StopTraffic()
traffic1.DestroyStream(StreamName="stream1")
traffic1.DestroyProfile(Name="profile1") 
gl.TM.PORT2.DestroyTraffic(TrafficName = "to_ospf1")

```

#### 2.2.3 **约束条件**

- 上述仅为脚本片段，实际生成时**需转为实际组网中的接口和设备**,
- 注意**流量检查不要自创封装函数,严格按照以上脚本片段样式去生成**
- 注意,**本示例只针对与测试仪发流端口连接的设备端口,使用3层子接口且配置了VLAN终结或者其它配置了VLAN情况**


## 3. 约束条件

1. **参考条件**
   - KE仅为代码片段，脚本片段与上文的脚本片段测试组网强相关，新生成的脚本必须基于conftest的上下文
   - 注意,**本示例针对测试仪两端Port没有对应routeblock情况的L3层流**




