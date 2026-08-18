# 测试仪模拟BGP L3VPN路由器方法
- 测试仪模拟BGP L3VPN路由器,指通过testmaster、testcenter等网络测试仪构造BGP Router,与网络设备建立BGP VPNV4或VPNV6邻居,并模拟发布IPv4和IPv6 vpn路由,发布给网络设备,验证网络设备的BGP L3VPN协议功能.
- 注意: 测试仪接口参数可填写值,**查找pypilot框架对应函数的说明文档**

## 1. 测试仪模拟BGP L3VPN Router业务介绍
1. **测试仪模拟BGP L3VPN Router**
- 测试仪模拟BGP L3VPN基础特性包括如下
    - BGP VPNV4 路由发布
    - BGP VPNV6 路由发布
    - 设备通过作为PE使用VPN与测试仪模拟CE建立BGP IPv4邻居,测试仪进行IPv4路由发布
    - 设备通过作为PE使用VPN与测试仪模拟CE建立BGP IPv6邻居,测试仪进行IPv6路由发布

2. **KE作者**
- 作者: guorao 23702

## 2. 测试仪模拟BGP VPNV4/6 Router
- 注意: 网络拓扑中DUTx/RTx为网络设备,TM/SMB/TC等一般为网络测试仪

### 2.1 测试仪模拟BGP VPNV4路由发布

- 测试仪构造BGP VPNV4路由发布给设备
- 测试网络拓扑和脚本代码片段如下：

#### 2.1.1 **脚本片段测试组网（设备+连接）**

```python
devices：
    DUT1,TM                                     #待测设备
ports：                                         #待测设备的接口
    DUT1[PORT1]
    TM[PORT1]
links:                                          #设备间的接口连线
    link1：DUT1.PORT1 to TM.PORT1
```

#### 2.1.2 **脚本片段示例**

```python
# 设备上创建VPN实例
gl.DUT1.send('''
    ctrl+z
    system-view
    ip vpn-instance vpn1
    route-distinguisher 1:1
    vpn-target 100:1
''')
### 测试仪发布EBGP VPNV4路由地址,假设测试仪使用的AS号为200
as_path=[2,[200,201]] 
bgprouter1.BgpV4CreateRouteBlock(
    BlockName="block1", # 必选,str。BGP 地址池的名称标识，要求唯一
    AddressFamily="ipv4",   # 必选,str。测试仪模拟router的地址类型
    FirstRoute='170.1.1.1', # 必选, str。RouteBlock 的起始地址, 形如:1.0.0.0
    PrefixLen=32,           # 必选, int。RouteBlock 的前缀长度
    RouteNum=15,           # 必选, int。RouteBlock 的条目数量
    ASPATH=as_path, # 必选,list。 使用格式为[type,[value]],其中type为as path的类型，用数字表示， AS_Set type 为1 、AS_Sequence type 为2 、Confed_Sequence type 为3 、Confed_Set type为4.value表示一个as path值。EBGP邻居的[value]第一个值必须为rouer使用的AS号
    subAFI='unicast' # 可选,str,默认为'unicast'。值为unicast或vpn. unicast表示路由为公网单播路由地址,vpn表示为vpn单播路由地址
)
bgprouter1.BgpV4SetRouteBlock(
    BlockName='block1', # 必选属性,str。BGP 地址池的名称标识，要求唯一
    Origin='igp', # 必选属性,str。BGP路由中的origin属性,IGP、EGP、INCOMPLETE
    VpnVrfRouteDistinguisher='100:1', # 必选属性, str. VPN实例使用的RD值
    VpnVrfRouteTarget='100:1', # 必选属性,str.VPN实例的RT值，必须与设备上VPN实例的RT值一致
    Active=True # 可选属性, bool。该路由block是否为active
)
### 下发BGP ipv4 router的配置
bgprouter1.BgpV4Enable(BlockName='block1',ApplyFlag=True)
### 启动测试仪的BGP ipv4 router模拟
gl.TM.PORT1.StartRouter(RouterList=['ebgp_v4'],ApplyFlag=True)
gl.TM.PORT1.StartArpd(HostName='ebgp_v4',ApplyFalg=True)
# 业务检查
gl.DUT1.CheckCommand(
    'DUT1检查测试仪发布了15条BGP VPNV4路由有效',
    cmd=f'display bgp routing-table ipv4 peer {gl.TM.PORT1.ip} received-routes statistics',
    expect=['Received routes total: 15'],
    expect_count=1,
    stop_max_attempt=6,
    wait_fixed=3
)
...
# 业务检查完成后,测试仪撤销路由发布和配置
bgprouter1.BgpV4WithdrawRouteBlock(BlockName="block1")
bgprouter1.BgpV4DeleteRouteBlock(BlockName="block1")
```

#### 2.1.3 **约束条件**

- 上述仅为脚本片段，实际生成时 **必须更换为实际组网中的路由地址、设备接口**
- 注意1: **测试仪必须先提前建立BGP IPv4 Router**
- 注意2: **示例调用前,要BGP VPNV4路由可以生效,要求设备必须已有VPN实例,且存在RT值一致的VPN实例**


### 2.2 测试仪模拟BGP IPv6路由发布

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
   - 注意: **默认要在所有业务检查完成,才需调用测试仪撤销路由或关闭Router,**