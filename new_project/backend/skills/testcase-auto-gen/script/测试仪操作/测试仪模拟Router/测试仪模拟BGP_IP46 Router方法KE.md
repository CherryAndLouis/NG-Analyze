# 测试仪模拟BGP IPv4/IPv6 路由器方法
- 测试仪模拟BGP IP46 unicast路由器,指通过testmaster、testcenter等网络测试仪构造BGP Router,与网络设备建立BGP IPv4或IPv6邻居,并模拟发布IPv4和IPv6 unicast路由,发布给网络设备,验证网络设备的BGP IPv4/IPv6 unicast协议功能.
- 注意: 测试仪接口参数可填写值,**查找pypilot框架对应函数的说明文档**

## 1. 测试仪模拟BGP IPv4/IPv6 unicast Router业务介绍
1. **测试仪模拟BGP IPv4/IPv6 Unicast Router**
- 测试仪BGP特性功能测试介绍，测试仪模拟BGP特性基础的特性包括如下
    - BGP IPv4 unicast 与测试仪可以建立邻居
    - BGP IPv4 unicast 路由通过测试仪模拟发布
    - BGP IPv6 unicast与测试仪可以建立邻居
    - BGP IPv6 unicast路由通过测试仪模拟发布

2. **KE作者**
- 作者: guorao 23702

## 2. 测试仪模拟BGP IPv4/IPv6 Router
- 注意: 网络拓扑中DUTx/RTx为网络设备,TM/SMB/TC等一般为网络测试仪
### 2.1 测试仪模拟BGP IPv4 Router作为设备邻居
- BGP IPv4邻居建立要求,AS号必须符合,地址族能力和测试仪使能需要对应
2.1.1 **脚本片段测试组网（设备+连接）**
- 示例只以BGP ipv4 unicast为例,测试仪可支持BGP ipv4 vpn邻居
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
# 业务部署,测试仪与设备建立EBGP ipv4 unicast邻居
## 设备创建EBGP IPv4邻居
gl.DUT1.send(f'''
    ctrl+z
    system-view            
    bgp 100
    peer {gl.TM.PORT1.ip} as-number 200
    address-family ipv4 unicast
    peer {gl.TM.PORT1.ip} enable
''')
## 网络测试仪模拟EBGP IPv4 unicast Router
bgprouter1 = gl.TM.PORT1.CreateRouter(
    RouterName="ebgp_v4", # 必选,str。Router的名称标识
    RouterType='bgpv4router', # 必选,str。Router类型。可选值为 bgpv4router、bgpv6router
    RouterId=gl.TM.PORT1.ip, # 可选,str。Router的RouterId
    DeviceBlockType='ipv4' # 可选, str。routerd使用的ip类型：ipv4、ipv6、both/ipv4v6
)
### 设置EBGP IPv4 router的属性
bgprouter1.BgpV4SetSession(
    SutAs=100,  # 必选, int。设备上的AS号
    TesterAs=200, # 必选, int。测试仪模拟router的AS号
    SutIp=gl.DUT1.PORT1.ip, # 必选, str。设备上的ipv4地址
    TesterIp=gl.TM.PORT1.ip, # 必选, str。测试仪模拟router的ipv4地址
    PrefixLen=gl.DUT1.PORT1.masklen, # 必选, str。模拟router的ipv4地址前缀
    GateWay=gl.DUT1.PORT1.ip, # 必选, str。模拟router的网关地址
    Count=1,    # 可选,int。该device模拟的bgp router数量
    SutIpStep='0.0.0.1', # 可选, str,默认值为'0.0.0.1'。设备上 ipv4地址的步长
    TesterIpStep='0.0.0.1' # 可选, str,默认值为'0.0.0.1'。模拟router ipv4地址的步长
)
### 下发BGP ipv4 router的配置
bgprouter1.BgpV4Enable()
### 启动测试仪的OSPF router模拟
gl.TM.PORT1.StartRouter(RouterList=['ebgp_v4'],ApplyFlag=True)
# 业务检查
gl.DUT1.CheckCommand(
    'DUT1检查与TM的EBGP ipv4邻居关系建立成功',
    cmd=f'display bgp peer ipv4 {gl.TM.PORT1.ip} verbose',
    expect=['BGP current state:Established','Type: EBGP link'],
    expect_count=1,
    stop_max_attempt=8,
    wait_fixed=5
)
...
# 业务检查完成后
# 测试仪清除router
gl.TM.PORT1.StopRouter(RouterList=['ebgp_v4'])
gl.TM.PORT1.DestroyRouter(RouterName=['ebgp_v4'])
```

2.1.3 **约束条件**

- 上述仅为脚本片段，实际生成时**需转为实际组网中的接口和设备**
- 注意,**BgpV4SetSession 函数中使用参数除示例给出之外,其它参数要参考pypilot框架说明文档**
- 注意, **# 测试仪清除router操作 必须在业务检查完成后再调用**

### 2.2 测试仪模拟BGP IPv4路由发布

- 测试仪构造BGP IPv4 unicast路由发布给设备,也支持BGP IPv4 VPN路由发布给设备
- 测试网络拓扑和脚本代码片段如下：

2.2.1 **脚本片段测试组网（设备+连接）**

```python
devices：
    DUT1,TM                                     #待测设备
ports：                                         #待测设备的接口
    DUT1[PORT1]
    TM[PORT1]
links:                                          #设备间的接口连线
    link1：DUT1.PORT1 to TM.PORT1
```

2.2.2 **脚本片段示例**

```python
## 网络测试仪模拟BGP ipv4 Router
### 测试仪发布EBGP ipv4 unicast路由地址,假设测试仪使用的AS号为200
as_path=[2,[200,201]] 
bgprouter1.BgpV4CreateRouteBlock(
    BlockName="block1", # 必选,str。BGP 地址池的名称标识，要求唯一
    AddressFamily="ipv4",   # 必选,str。routes类型,可选值为ipv4, ipv6,flowspec_ipv4, flowspec_ipv6,evpn_mac_ipType2,evpn_mac_ipType3,evpn_mac_ipType5,sr_te_policy
    FirstRoute='170.1.1.1', # 必选, str。RouteBlock 的起始地址, 形如:1.0.0.0
    PrefixLen=32,           # 必选, int。RouteBlock 的前缀长度
    RouteNum=15,           # 必选, int。RouteBlock 的条目数量
    ASPATH=as_path, # 必选,list。 使用格式为[type,[value]],其中type为as path的类型，用数字表示， AS_Set type 为1 、AS_Sequence type 为2 、Confed_Sequence type 为3 、Confed_Set type为4.value表示一个as path值。EBGP邻居的[value]第一个值必须为rouer使用的AS号
    subAFI='unicast' # 可选,str,默认为'unicast'。值为unicast或vpn. unicast表示路由为公网单播路由地址,vpn表示为vpn单播路由地址
)
bgprouter1.BgpV4SetRouteBlock(
    BlockName='block1', # 必选属性,str。BGP 地址池的名称标识，要求唯一
    Origin=2, # 必选属性,int。IGP——0、EGP——1、INCOMPLETE——2
    Local_Pref=1, #可选属性,int。BGP路由优先级
    Active=True # 可选属性, bool。该路由block是否为active
)
### 下发BGP ipv4 router的配置
bgprouter1.BgpV4Enable(BlockName='block1',ApplyFlag=True)
### 启动测试仪的BGP ipv4 router模拟
gl.TM.PORT1.StartRouter(RouterList=['ebgp_v4'],ApplyFlag=True)
gl.TM.PORT1.StartArpd(HostName='ebgp_v4',ApplyFalg=True)
# 业务检查
gl.DUT1.CheckCommand(
    'DUT1见擦测试仪发布了15条BGP IPv4 unicast路由',
    cmd=f'display bgp routing-table ipv4 peer {gl.TM.PORT1.ip} received-routes statistics',
    expect=['Received routes total: 15'],
    expect_count=1,
    stop_max_attempt=6,
    wait_fixed=3
)
gl.DUT1.CheckCommand(
    'DUT1检查测试仪发布的15条中BGP IPv4 unicast路由在路由表中生效',
    cmd='display ip routing-table 107.1.1.1 32 verbose',
    expect=['Protocol: BGP instance default','State: Active Adv'],
    expect_count=1,
    stop_max_attempt=3,
    wait_fixed=3
)
...
# 业务检查完成后
# 测试仪撤销路由发布和配置
bgprouter1.BgpV4WithdrawRouteBlock(BlockName="block1")
bgprouter1.BgpV4DeleteRouteBlock(BlockName="block1")
```

2.2.3 **约束条件**

- 上述仅为脚本片段，实际生成时 **必须更换为实际组网中的路由地址、设备接口**,注意**测试仪必须先提前建立OSPF Router**
- **BgpV4CreateRouteBlock、BgpV4SetRouteBlock函数中使用参数除示例中给出外,其它参数要参考pypilot框架说明文档**

### 2.3 测试仪模拟BGP IPv6 router

- 测试仪构造BGP IPv6 router与设备建立邻居
- 测试网络拓扑和脚本代码片段如下：

2.3.1 **脚本片段测试组网（设备+连接）**

```python
devices：
    DUT1,TM                                     #待测设备
ports：                                         #待测设备的接口
    DUT1[PORT1]
    TM[PORT1]
links:                                          #设备间的接口连线
    link1：DUT1.PORT1 to TM.PORT1
```

2.3.2 **脚本片段示例**

```python
## 网络测试仪模拟BGP IPv6 Router
bgprouterv6 = gl.TM.PORT1.CreateRouter(
    RouterName="ebgp_v6", # 必选,str。Router的名称标识
    RouterType='bgpv6router', # 必选,str。Router类型。可选值为 bgpv4router、bgpv6router
    DeviceBlockType='ipv6' # 可选, str。routerd使用的ip类型：ipv4、ipv6、both/ipv4v6
)
bgprouterv6.BgpV6SetSession(
    SutAs=100,  # 必选, int。设备上的AS号
    TesterAs=200, # 必选, int。测试仪模拟router的AS号
    SutIp=gl.DUT1.PORT1.ip6, # 必选, str。设备上的ipv4地址
    TesterIp=gl.TM.PORT1.ip6, # 必选, str。测试仪模拟router的ipv4地址
    PrefixLen=gl.DUT1.PORT1.masklen6, # 必选, int。模拟router的ipv4地址前缀
    GateWay=gl.DUT1.PORT1.ip6, # 必选, str。模拟router的网关地址
    Count=1,    # 可选,int。该device模拟的bgp router数量
    SutIpStep='::1', # 可选, str,默认值为'0.0.0.1'。设备上 ipv4地址的步长
    TesterIpStep='::1' # 可选, str,默认值为'0.0.0.1'。模拟router ipv4地址的步长
)
gl.TM.PORT1.StartRouter(RouterList=['ebgp_v6'],ApplyFlag=True)
# 业务检查
gl.DUT1.CheckCommand(
    'DUT1检查与TM的EBGP ipv6邻居关系建立成功',
    cmd=f'display bgp peer ipv6 {gl.TM.PORT1.ip6} verbose',
    expect=['BGP current state:Established','Type: EBGP link'],
    expect_count=1,
    stop_max_attempt=8,
    wait_fixed=5
)
...
# 业务检查完成后
# 测试仪清除router
gl.TM.PORT1.StopRouter(RouterList=['ebgp_v6'])
gl.TM.PORT1.DestroyRouter(RouterName=['ebgp_v6'])
```

2.3.3 **约束条件**

- 上述仅为脚本片段，实际生成时 **必须更换为实际组网中的路由地址、设备接口**,注意**测试仪必须先提前建立OSPF Router**
- 注意,**BgpV6SetSession 函数中使用参数示例给出注释说明,非示例中其它参数要参考pypilot框架说明文档**

### 2.4 测试仪模拟BGP IPv6路由发布

- 测试仪构造BGP IPv6 unicast路由发布给设备,也支持通过subAFI参数发布BGP IPv6 VPN路由
- 测试网络拓扑和脚本代码片段如下：

#### 2.4.1 **脚本片段测试组网（设备+连接）**

```python
devices：
    DUT1,TM                                     #待测设备
ports：                                         #待测设备的接口
    DUT1[PORT1]
    TM[PORT1]
links:                                          #设备间的接口连线
    link1：DUT1.PORT1 to TM.PORT1
```

#### 2.4.2 **脚本片段示例**

```python
## 网络测试仪模拟BGP ipv6 Router
### 测试仪发布BGP ipv6 unicast路由地址,假设测试仪使用的AS号为200
as_path=[2,[200,201]] 
### 测试仪发布BGP ipv6 unicast路由地址
bgprouterv6.BgpV6CreateRouteBlock(
    BlockName="blockv6_1", # 必选,str。BGP 地址池的名称标识，要求唯一
    AddressFamily="ipv6",   # 必选,str。routes类型,可选值为ipv4, ipv6,flowspec_ipv4, flowspec_ipv6,evpn_mac_ipType2,evpn_mac_ipType3,evpn_mac_ipType5,sr_te_policy
    FirstRoute='1700::1', # 必选, str。RouteBlock 的起始地址, 形如:1.0.0.0
    PrefixLen=128,           # 必选, int。RouteBlock 的前缀长度
    RouteNum=100,           # 必选, int。RouteBlock 的条目数量
    ASPATH=as_path, # 必选,list。 使用格式为[type,[value]],其中type为as path的类型，用数字表示， AS_Set type 为1 、AS_Sequence type 为2 、Confed_Sequence type 为3 、Confed_Set type为4.value表示一个as path值。EBGP邻居的[value]第一个值必须为rouer使用的AS号
    subAFI='unicast' # 可选,str,默认为'unicast'。值为unicast或vpn. unicast表示路由为公网单播路由地址,vpn表示为vpn单播路由地址
)
bgprouterv6.BgpV6SetRouteBlock(
    BlockName='blockv6_1',
    Origin=0, # 必选属性：IGP——0、EGP——1、INCOMPLETE——2
    Local_Pref=1, #可选属性,int。BGP路由优先级
    Active=True # 可选属性, bool。该路由block是否为active
)
### 下发BGP ipv6 router的路由地址配置
bgprouterv6.BgpV6Enable(BlockName='blockv6_1',ApplyFlag=True)
# 业务检查
gl.DUT1.CheckCommand(
    'DUT1见擦测试仪发布了100条BGP IPv6 unicast路由',
    cmd=f'display bgp routing-table ipv6 peer {gl.TM.PORT1.ip6} received-routes statistics',
    expect=['Received routes total: 100'],
    expect_count=1,
    stop_max_attempt=6,
    wait_fixed=3
)
gl.DUT1.CheckCommand(
    'DUT1检查测试仪发布的100条BGP IPv6 unicast路由其中一条在路由表中生效',
    cmd='display ipv6 routing-table 1700::1 128 verbose',
    expect=['Protocol: BGP instance default','State: Active Adv'],
    expect_count=1,
    stop_max_attempt=3,
    wait_fixed=3
)
...
# 业务检查完成后
# 测试仪撤销路由发布和配置
bgprouter1.BgpV6WithdrawRouteBlock(BlockName="block1")
bgprouter1.BgpV6DeleteRouteBlock(BlockName="block1")
```

#### 2.4.3 **约束条件**

- 上述仅为脚本片段，实际生成时 **必须更换为实际组网中的路由地址、设备接口**,注意**测试仪必须先提前建立OSPF Router**
- **BgpV6CreateRouteBlock、BgpV6SetRouteBlock函数中使用参数除示例中给出外,其它参数要参考pypilot框架说明文档**


## 3. 约束条件

1. **参考条件**
   - KE仅为代码片段，脚本片段与上文的脚本片段测试组网强相关，新生成的脚本必须基于conftest的上下文
   - 新生成的测试脚本需要参考测试设计和思路