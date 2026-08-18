# 测试仪模拟DHCP客户端方法
- 测试仪模拟DHCP客户端,指通过testmaster、testcenter等网络测试仪构造DHCP客户端,模拟DHCP客户端上线、下线、续约等客户端动作.
- 注意: 测试仪接口参数可填写值,**查找pypilot框架对应函数的说明文档**
## 1. DHCP基本业务介绍
- COMWARE DHCP特性公共功能测试介绍，测试DHCP特性基础公共特性包括如下
    - DHCP服务器上线检查
    - DHCP服务器下线检查

## 2. 测试仪模拟DHCP客户端上线
- 注意: 网络拓扑中DUTx/RTx为网络设备,TM/SMB/TC等一般为网络测试仪
### 2.1 测试仪模拟DHCP客户端上线、续约renew、rebind、reboot、下线
- TM测试仪和服务器直连或过DHCP中继或过DHCP_Snooping相连;
#### 2.1.1 **脚本片段测试组网（设备+连接）**
- 测试网络拓扑和脚本代码片段如下：

```python
devices：
    DUT1,TM                                     #待测设备
ports：                                         #待测设备的接口
    DUT1[PORT1]
    TM[PORT1]
links:                                          #设备间的接口连线
    link1：DUT1.PORT1 to TM.PORT1
```

2.1.2 **脚本片段示例**

```python
# 业务部署
"""创建TM测试仪DHCP客户端"""
# 设置客户端mac和上线vlan
mac1 = "00:00:00:19:85:10"
dut2_snooping_vlan = 1001

# 创建DHCP Client
dhcphost1 = gl.TC.PORT1.CreateRouter(
    RouterName="dhcphost1",
    RouterType="dhcpclient"
)
# 配置DHCP Client
dhcphost1.SetSession(
    Count=13,
    AutoRetryNum=1,
    LocalMac=mac1,
    VlanType1="0x8100",
    VlanId1=dut2_snooping_vlan,
    VlanIdModifier1=0,
    FlagGateway=True,
    FlagBroadcast=True,
)

# 客户端1上线
dhcphost1.Enable()

# 等待客户端1上线完成
atf_wait('等待客户端1上线完成', 10)

# 业务检查
gl.DUT1.CheckCommand(
    '检查DHCP服务器上线成功',
    cmd=f'display dhcp server ip-in-use',
    expect=['Auto(C)'],
    expect_count=13,
    stop_max_attempt=6,
    wait_fixed=3
)

# 客户端1 renew
dhcphost1.Renew()
# 等待客户端1续约完成
atf_wait('等待客户端1续约完成', 5)

# 客户端1 rebind
dhcphost1.Rebind()
# 等待客户端1续约完成
atf_wait('等待客户端1 rebind完成', 5)

# 客户端1 reboot-request
dhcphost1.Reboot()
# 等待客户端1续约完成
atf_wait('等待客户端1 reboot-request完成', 5)

# 客户端1下线（释放地址）
dhcphost1.Release()

# 等待客户端1下线完成
atf_wait('等待客户端1下线完成', 5)
# 业务检查
gl.DUT1.CheckCommand(
    '检查DHCP服务器上线成功',
    cmd=f'display dhcp server ip-in-use',
    expect=['Auto(C)'],
    expect_count=0,
    stop_max_attempt=6,
    wait_fixed=3
)

# 业务检查完成后
# 业务检查完成后,测试仪清除router
gl.TC.PORT1.StopRouter()
gl.TC.PORT1.DestroyRouter()
```

2.1.3 **约束条件**

- 上述仅为脚本片段，实际生成时**需转为实际组网中的接口和设备**
- **DHCP接口函数中使用参数需要参考pypilot框架说明文档，关键函数说明如下**
dhcphost1.SetSession函数入参说明
        功能:
            根据用户传入的参数对之前已经创建的DHCP Host进行配置
        入参:
            Count : int
                模拟的DHCP客户端数量
            PoolName : str
                对测试DHCP客户端无实际用处，可以不带
            LocalMac : str
                客户端的mac地址，格式"00:10:94:00:00:02"，当模拟主机数〉1 时，递增
            LocalMacModifier : str
                当模拟主机的数量大于 1 时，MAC 地址变化的方式。00:00:00:00:00:01
            TesterIpAddr : str
                对测试DHCP客户端无实际用处，可以不带
            VlanType1 : str
                该处指明 DHCP 发出的报文 vlanId，目前支持二层 vlan 封装 。测试带vlan的DHCP用户使用0x8100，该处值为枚举类型：0x8100, 0x9100,0x88A8,0x9200，
            VlanId1 : int，测试带vlan的DHCP用户带上不测可以不带
                一层 VlanId
            VlanIdModifier1 : int
                一层 vlanId 变化步长，数量同Count，默认为0，一般测试客户端带相同vlan，可以不带
            VlanType2 : str
                该处指明 DHCP 发出的报文 vlanId，目前支持二层 vlan 封装 。该处值为枚举类型：0x8100, 0x9100,0x88A8,0x9200，测试带二层vlan的DHCP用户使用0x8100，不测二层vlan用户可以不带
            VlanId2 : int
                二层 VlanId，测试带二层vlan的DHCP用户使用，不测二层vlan用户可以不带
            VlanIdModifier2 : int
                二层 vlanId 变化步长，数量同Count，测试带二层vlan的DHCP用户使用，不测二层vlan用户可以不带
            Encapsulation : str
                封装类型，这个预接口得类型相关。目前 Ethernet 支持 EthernetII SNAP NAP三种封装。默认为 EthernetII，不带，默认参数即可
            Active : bool
                使能改仿真功能与否. true/false   不带，默认参数即可
            vlan1IdRepeatCnt : int
                当 vlanLayerCnt=1 或 2 时，指明第一层 vlan id 的重复次数，不带，默认参数即可
            vlan1IdRecycleCnt : int
                当 vlanLayerCnt=1 或 2 时，指明第一层 vlan id 取值的循环次数，不带，默认参数即可
            vlan2IdRepeatCnt : int
                当 vlanLayerCnt=2 时，指明第二层 vlan id 的重复次数，不带，默认参数即可
            vlan2IdRecycleCnt : int
                当 vlanLayerCnt=2 时，指明第二层 vlan id 取值的循环次数，不带，默认参数即可
            FlagGateway : bool
                是否配置网关地址，测试DHCP客户端gateway选项带上设为true，不用设置网关地址
            Ipv4Gateway : str
                Ipv4 网关地址，不用设置网关地址
            FlagBroadcast : int
                广播标识位 1 广播 0 单播，测试DHCP客户端广播标志位、单播标志位上线使用，不测试时，默认参数即可
            AutoRetryNum : int
                最大尝试建立连接的次数，测试DHCP上线重传次数，不测试时，默认参数即可
            FlagRelayAgentOption : bool
                是否使用 DHCP Relay Agent，一般不使用，不带
            EnableRouterOption : bool
                是否使能 RouterOption，取值有：true或 false，测试DHCP客户端gateway选项带上设为true，不用设置网关地址
            CircuitId : str
                字符串标志的 circuitID. RelayAgentOption 的 sub-option（82），一般不使用，不带
            RemoteId : str
                字符串标志的 RemoteID .RelayAgentOption 的 sub-option（82），一般不使用，不带
            DiscoveryOptionType : list
                列表表达形式，与 value 为一一对应。如果一个类型对应多个值，局部列表表示 。list的value值直接使用选项数字，如[50,60]，测试客户端discover选项参数
            DiscoveryOptionValue : list
                列表表达形式，与 type 为一一对应。如果一个类型对应多个值，局部列表表示。list的value值为选项内容缺省为ascii格式，测试客户端discover选项参数，不同选项格式需统一使用hex格式
            StringIsHex : bool
                option字符串是否为16进制，默认False，表示DiscoveryOptionValue元素选项内容为ascii，true表示选项内容为hex格式
            RequestOptionType : str
                同 DiscoveryOptionType 描述
            RequestOptionValue : str
                同 DiscoveryOptionValue 描述
            ConnectRate : int       
                连接速率，缺省为100session/s，测试客户端上线速率指定此参数，一般测试不带
            DisConnectRate : int
                断开连接速率，缺省为100session/s，测试客户端下线速率指定此参数，一般测试不带
            ApplyFlag
                是否下发配置，可选False或True，默认为True 即下发配置，一般不带

        出参:
            成功返回True，失败返回False

**dhcphost1.Bind函数入参说明**

功能:
    启动DHCP绑定过程，dhcp客户端重新开始分配过程，从初始状态，从而完成分配全过程

入参:
    ApplyFlag : bool
        是否下发配置，可选False或True，默认为True 即下发配置

出参:
    成功返回True，失败返回False

**dhcphost1.Enable函数入参说明**

功能:
    使能DHCP Router

入参:
    ApplyFlag : bool
        是否下发配置，可选False或True，默认为True 即下发配置

出参:
    成功返回True，失败返回False

**dhcphost1.Disable函数入参说明**

功能:
    停止DHCP Router

入参:
    ApplyFlag : bool
        是否下发配置，可选False或True，默认为True 即下发配置

出参:
    成功返回True，失败返回False

**dhcphost1.ReBind函数入参说明**

功能:
    发送DHCP ReBind重新绑定报文

入参:
    无

出参:
    成功返回True，失败返回False

**dhcphost1.Reboot函数入参说明**

功能:
    使dhcp host 进行reboot状态，进入一个新的请求过程，重新开始新的一轮循环，Reboot应该发送在以前获得的IP地址上

入参:
    无

出参:
    成功返回True，失败返回False

**dhcphost1.Abort函数入参说明**

功能:
    停止所有active Session的dhcp host,使其状态变为idle

入参:
    无

出参:
    成功返回True，失败返回False

**dhcphost1.Release函数入参说明**

功能:
    释放绑定关系

入参:
    m_deviceblockid : int
        device id
    ApplyFlag : bool
        是否下发配置，可选False或True，默认为True 即下发配置

出参:
    成功返回True，失败返回False

**dhcphost1.Renew函数入参说明**

功能:
    发送续约DHCP绑定关系

入参:
    无

出参:
    成功返回True，失败返回False

**dhcphost1.RetrieveHostState函数入参说明**

功能:
    查询所有DHCP绑定信息

入参:
    Mac : str
        Mac 地址，冒号分隔表示格式支持（可选）
    state : str
        某 host 状态（可选）
    ipaddr : str
        某 host 获取得到的地址（可选）
    leaseTimer : str
        某 host 的 LeaseTimer（可选）
    DhcpServer : str
        DhcpServer 的 Ip 地址（可选）
    Option82CircuitId : str
        某 host Option82CircuitId（可选，暂不支持）
    Option82RemoteId : str
        某 host Option82RemoteId（可选，暂不支持）
    EstablishmentTimer : str
        Bind 获取时间（暂不支持）

出参:
    成功返回True，失败返回False

**dhcphost1.RetrieveRouterStats函数入参说明**

功能:
    获取DHCP统计信息

入参:
    StateBoundNum : str
        当前 bound 的 client 数量
    StateInitNum : str
        当前 Init 的 client 数量
    StateRequestingNum : str
        当前 Requesting 的 client 数量
    ACKRxCount : str
        接收 ACk 数量
    NAKRxCount : str
        接收 NAK 数量
    ReleaseRxCount : str
        接收 Release 数量
    ForceRenewRxCount : str
        接收 forceRenew 数量
    OfferRxCount : str
        接收 Offer 数量
    DiscoverTxCount : str
        发送 Discover 数量
    RequestTxCount : str
        发送 Request 数量
    DeclineTxCount : str
        发送 Decline 数量
    ACKTxCount : str
        发送 ACk 数量
    NAKTxCount : str
        发送 NAK 数量
    ReleaseTxCount : str
        发送 Release 数量
    ForceRenewTxCount : str
        发送 forceRenew 数量
    OfferTxCount : str
        发送 Offer 数量
    attemptedrate : str
        尝试速率(sessions/sec)
    bindrate : str
        绑定速率(sessions/sec)
    currentlyattempting : str
        当前正在尝试数量
    currentlybound : str
        当前绑定数量
    currentlyidle : str
        当前idle数量
    elapsedtime : str
        运行时间(seconds)
    initreboottxcount : str
        init-reboot发送数量
    rebindtxcount : str
        rebind发送数量
    renewtxcount : str
        renew发送数量

出参:
    成功返回获取值，失败返回False

**dhcphost1.RetrieveRouter函数入参说明**

功能:
    获取DHCP Host 配置

入参:
    Encapsulation : str
        封装类型
    Count : int
        模拟主机数量
    LocalMac : str
        主机 MAC 地址，当模拟主机数量> 1 时，递增
    LocalMacModifier : str
        当模拟主机的数量大于 1 时，MAC 地址变化的方式。00：00：00：00：00：01
    PoolName : str
        从 poolname 创建的地址池，目的地址来源地址，并非应用（应用于应答地址变化、发送客户端时），或者功能应用于哪个层级的封装或 MAC 地址、封装或链路封装
    Active : bool
        使能该仿真功能与否. Enable disable 可选
    VlanType1 : str
        一层 vlan 类型，该处值为枚举类型：0x8100, 0x9100,0x88A8,0x9200
    VlanId1 : int
        一层vlan
    VlanIdModifier1 : int
        变化的一层vlanId 步长，数量同 count 可选
    VlanType2 : str
        二层 vlan 类型
    VlanId2 : int
        二层vlan
    VlanIdModifier2 : int
        变化的二层vlanId 步长，数量同 count 可选
    FlagGateway : bool
        是否设置网关地址 可选
    Ipv4Gateway : str
        Ipv4 网关地址 可选
    FlagBroadcast : int
        广播标识位 1 广播 0 单播 可选
    AutoRetryNum : int
        最大尝试建立连接的次数 可选
    FlagRelayAgentOption : bool
        是否使用 DHCP Relay Agent 可选
    CircuitId : str
        字符串标志的 circuitID, RelayAgentOption 的 sub-option（82）
    RemoteId : str
        字符串标志的 RemoteID, RelayAgentOption 的 sub-option（82）
    DiscoveryOptionType : list
        列表表达形式，与 value 为一一对应。如果一个类型对应多个值，局部列表表示。枚举类型包括：submask，DNS， Gateway， RelayAgent
    DiscoveryOptionValue : list
        列表表达形式，与 type 为一一对应。如果一个类型对应多个值，局部列表表示。RelayAgent
    RequestOptionType : str
        同 DiscoveryOptionType 描述 可选
    RequestOptionValue : str
        同 DiscoveryOptionValue 描述 可选
    ConnectRate : int
        连接速率
    DisConnectRate : int
        断开连接速率

出参:
    返回值以字典形式返回，参数名为要获取的参数，值为对应应取值