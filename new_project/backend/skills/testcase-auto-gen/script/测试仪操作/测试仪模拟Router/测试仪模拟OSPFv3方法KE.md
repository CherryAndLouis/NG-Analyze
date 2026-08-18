# 测试仪模拟OSPFv3路由器方法
- 测试仪模拟OSPFv3路由器,指通过testmaster、testcenter等网络测试仪构造OSPFv3 Router,与网络设备建立OSPFv3邻居,并模拟发布各个类型 OSPFv3 LSA报文,以构造OSPFv3路由发布给网络设备,验证网络设备的OSPFv3协议功能.
- 注意: 测试仪接口参数可填写值,**查找pypilot框架对应函数的说明文档**
## 1. OSPFv3基本业务介绍
- COMWARE OSPFv3特性公共功能测试介绍，测试OSPFv3特性基础公共特性包括如下
    - OSPFv3邻居建立查询

## 2. 测试仪模拟OSPFv3 Router
- 注意: 网络拓扑中DUTx/RTx为网络设备,TM/SMB/TC等一般为网络测试仪
### 2.1 测试仪模拟OSPFv3 Router作为设备邻居
- OSPFv3邻居建立完全邻接关系(Full)要求:(1)同一个网络类型;(2)Hello和Dead定时器一致;(3)区域一致;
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
## 接口使能OSPFv3
gl.DUT1.send(f'''
    ctrl+z
    system-view            
    interface {gl.DUT1.PORT1.l3intf}
    ospfv3 100 area 0
    ospfv3 timer hello 2
    ospfv3 timer dead 8 
''')
## 网络测试仪模拟OSPFv3 Router
ospfv3router1 = gl.TM.PORT1.CreateRouter(
    RouterName="OSPFv3_1",
    RouterType='ospfv3router',
    RouterId=gl.TM.PORT1.ip,
    DeviceBlockType='ipv6'
)
### 设置OSPFv3 router属性,接口的ipv6地址、网关ipv6地址、地址掩码长度、设备角色为ABR和ASBR、区域ID、hello定时器、dead定时器、接口网络类型、邻居LSA选项值(取19表示支持AS外部LSA的接收能力、参与IPv6路由计算、活跃路由器)
ospfv3router1.Ospfv3SetSession(
    IpAddr=gl.TM.PORT1.ip6,
    SutIpAddress=gl.DUT1.PORT1.ip6, 
    PrefixLen=gl.DUT1.PORT1.masklen6,
    Abr=True,Asbr=True,
    Area='0.0.0.0', 
    HelloInterval=2,
    DeadInterval=8,
    NetworkType="native",
    Options=19
)
### 下发OSPFv3router的配置
ospfv3router1.Ospfv3Enable()
### 启动测试仪的OSPFv3 router模拟
gl.TM.PORT1.StartRouter(RouterList=['OSPFv3_1'],ApplyFlag=True)
# 业务检查
gl.DUT1.CheckCommand(
    'DUT1检查与DUT2的邻居建立邻接关系成功',
    cmd=f'display ospfv3 100 peer verbose {gl.DUT1.PORT1.l3intf}',
    expect=['State:Full'],
    expect_count=1,
    stop_max_attempt=6,
    wait_fixed=3
)
...
# 业务检查完成后
# 测试仪清除router
gl.TM.PORT1.StopRouter()
gl.TM.PORT1.DestroyRouter()
```

2.1.3 **约束条件**

- 上述仅为脚本片段，实际生成时**需转为实际组网中的接口和设备**
- **Ospfv3SetSession 函数中使用参数一定要参考pypilot框架说明文档**


### 2.2 测试仪模拟OSPFv3 Intra路由

- Type-1 LSA:为OSPFv3 Router LSA,描述路由器的链路状态和开销，在其始发的区域内传播
- Type-8 LSA：Link LSA,路由器为每一条链路生成一个Link LSA，在本地链路范围内传播，描述该链路上所连接的IPv6地址前缀及路由器的Link-local地址。
- Type-9 LSA：Intra-Area-Prefix LSA,包含路由器上的IPv6前缀信息，Stub区域信息或穿越区域（Transit Area）的网段信息，该LSA在区域内传播。由于Router LSA和Network LSA不再包含地址信息，导致了Intra-Area-Prefix LSA的引入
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
## 网络测试仪模拟OSPFv3 Router发布区域内路由
### 创建type-9 lsa,起始路由地址为101::1/128,个数为100个,为递增::1,发布者router-id为ospfv3 router-id值
ospfv3router1.Ospfv3CreateTopIntraAreaPrefixRouteBlock(
    Lsaname='routerlsa1',
    blockname='IntraPrefixLsa1',
    startingaddress="101::1", 
    prefix=128, 
    number=100,
    modifier=1,
    advertisingrouterid=gl.TM.PORT1.ip,
    refadvertisingrouterid=gl.TM.PORT1.ip,
    reflstype='2001',
    options='0',
    flagadvertise=1,
    active=True
) 
# ### 下发OSPFv3router的配置
ospfv3router1.Ospfv3Enable()
# ### 启动测试仪的OSPFv3 router模拟
gl.TM.PORT1.StartRouter(RouterList=['OSPFv3_1'],ApplyFlag=True) 
# 业务检查
gl.DUT1.CheckCommand(
    'DUT1检查Type-9 LSA的路由个数符合测试仪发布数量',
    cmd='display ospfv3 100 routing',
    expect=['Intra area: 101'],
    expect_count=1,
    stop_max_attempt=5,
    wait_fixed=3
)
gl.DUT1.CheckCommand(
    'DUT1检查Type-9 LSA其中一条路由发布成功',
    cmd='display ipv6 routing-table 101::1 128 verbose',
    expect=['Protocol: O_Intra','State: Active Adv'],
    expect_count=1,
    stop_max_attempt=5,
    wait_fixed=3
)

# 业务检查完成后,测试仪清除router
gl.TM.PORT1.StopRouter()
gl.TM.PORT1.DestroyRouter()
```

2.2.3 **约束条件**

- 上述仅为脚本片段，实际生成时 **必须更换为实际组网中的路由地址、设备接口**,注意**测试仪必须先提前建立OSPFv3 Router**
- **Ospfv3CreateTopIntraAreaPrefixRouteBlock 函数中使用参数一定要参考pypilot框架说明文档**
- **示例中创建的ospfv3 routerid使用接口ip地址,实际使用时需要与CreateRouter 中创建的RouterId一致**

### 2.3 测试仪模拟OSPFv3 Type-3 LSA

- Type-3 LSA(Network Summary LSA):由ABR（Area Border Router，区域边界路由器）产生，在与该LSA相关的区域内传播，描述一条到达本自治系统内其他区域的IPv6地址前缀的路由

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
## 网络测试仪模拟OSPFv3 Router作为ABR,发布Type-3 LSA
ospfv3router1.Ospfv3SetSession(IpAddr=gl.TM.PORT1.ip6,SutIpAddress=gl.DUT1.PORT1.ip6, PrefixLen=gl.DUT1.PORT1.masklen6,Abr=True,Area='0.0.0.0',NetworkType="native",Options=19)
## 发布network lsa,发布路由地址为103::1/128,个数为50,该函数默认会创建router-lsa,不需重复创建
ospfv3router1.Ospfv3CreateTopInterAreaPrefixRouteBlock(
    BlockName="InterAreaPrefix1", 
    StartingAddress='103::1',
    prefix=128,
    number=50,
    advertisingrouterid=gl.TM.PORT1.ip,
)
### 下发OSPFv3router的配置
ospfv3router1.Ospfv3Enable()
### 启动测试仪的OSPFv3 router模拟
gl.TM.PORT1.StartRouter(RouterList=['OSPFv3_1'],ApplyFlag=True)
# 业务检查
gl.DUT1.CheckCommand(
    'DUT1检查Type-3 LSA的路由个数符合测试仪发布数量',
    cmd='display ospfv3 100 routing',
    expect=['Inter area: 50'],
    expect_count=1,
    stop_max_attempt=5,
    wait_fixed=3
)
gl.DUT1.CheckCommand(
    'DUT1检查Type-3 LSA其中一条路由发布成功',
    cmd='display ipv6 routing-table 103::1 128 verbose',
    expect=['Protocol: O_Inter','State: Active Adv'],
    expect_count=1,
    stop_max_attempt=5,
    wait_fixed=3
)
# 业务检查完成后
# 测试仪清除router
gl.TM.PORT1.StopRouter()
gl.TM.PORT1.DestroyRouter()
```

2.3.3 **约束条件**

- 上述仅为脚本片段，实际生成时 **必须更换为实际组网中的路由地址、设备接口**,注意**测试仪必须先提前建立OSPFv3 Router**
- **Ospfv2CreateSummaryLsa函数中使用参数一定要参考pypilot框架说明文档,关键字参数保证大小写保持**,
- **Ospfv2CreateSummaryLsa 函数默认可以创建router lsa,因此不需要 Ospfv2CreateRouterLsa 函数重复创建**
- **示例中创建的ospfv3 routerid使用接口ip地址,实际使用时需要与CreateRouter 中创建的RouterId一致**

### 2.4 测试仪模拟OSPFv3 Type-5 LSA

- Type-5 LSA(AS External LSA):由ASBR生成，描述到达其它AS（Autonomous System，自治系统）的路由，传播到整个AS（Stub区域和NSSA区域除外）。缺省路由也可以用AS External LSA来描述

2.4.1 **脚本片段测试组网（设备+连接）**

```python
devices：
    DUT1,TM                                     #待测设备
ports：                                         #待测设备的接口
    DUT1[PORT1]
    TM[PORT1]
links:                                          #设备间的接口连线
    link1：DUT1.PORT1 to TM.PORT1
```

2.4.2 **脚本片段示例**

```python
## 网络测试仪模拟OSPFv3 Router作为ASBR,发布Type-5 LSA
ospfv3router1.Ospfv3SetSession(
    IpAddr=gl.TM.PORT1.ip6,
    SutIpAddress=gl.DUT1.PORT1.ip6,
    PrefixLen=gl.DUT1.PORT1.masklen6,
    Asbr=True,
    Area='0.0.0.0',
    NetworkType="native",
    Options=19
)
## 发布ase lsa,为第二类外部路由类型,地址为105.1.1.1/32,个数为100个,路由开销为100,发布的router-id为gl.DUT1.PORT1.ip
ospfv3router1.Ospfv3CreateTopExternalPrefixRouteBlock(
    BlockName="aseLSA1",
    StartingAddress="105::1",
    advertisingrouterid=gl.DUT1.PORT1.ip,
    prefix=128,
    number=100,
    metric=10,
    metrictype=True
)
### 下发OSPFv3router的配置
ospfv3router1.Ospfv3Enable()
### 启动测试仪的OSPFv3 router模拟
gl.TM.PORT1.StartRouter(RouterList=['OSPFv3_1'],ApplyFlag=True)
# 业务检查
gl.DUT1.CheckCommand(
    'DUT1检查Type-5 LSA的路由个数符合测试仪发布数量',
    cmd='display ospfv3 100 routing',
    expect=['ASE: 100'],
    expect_count=1,
    stop_max_attempt=5,
    wait_fixed=3
)
gl.DUT1.CheckCommand(
    'DUT1检查Type-5 LSA其中一条路由发布成功',
    cmd='display ipv6 routing-table 105::1 128 verbose',
    expect=['Protocol: O_ASE2','State: Active Adv'],
    expect_count=1,
    stop_max_attempt=5,
    wait_fixed=3
)
# 业务检查完成后
# 测试仪清除router
gl.TM.PORT1.StopRouter()
gl.TM.PORT1.DestroyRouter()
```

2.4.3 **约束条件**

- 上述仅为脚本片段，实际生成时 **必须更换为实际组网中的路由地址、设备接口**,注意**测试仪必须先提前创建OSPFv3 Router可以与设备建立邻居**
- **Ospfv2CreateAsExtLsa 函数使用参数一定要参考pypilot框架说明文档.关键字参数保证大小写保持**
- **示例中创建的ospfv3 routerid使用接口ip地址,实际使用时需要与CreateRouter 中创建的RouterId一致**



### 2.5 测试仪模拟OSPFv3 Type-7 LSA

- Type-7 LSA(NSSA External LSA):由NSSA（Not-So-Stubby Area）区域内的ASBR产生，描述到AS外部的路由，仅在NSSA区域内传播
- 以下Ospfv3CreateNssaLsa 接口创建NSSA LSA,不支持testcenter测试仪使用

2.5.1 **脚本片段测试组网（设备+连接）**

```python
devices：
    DUT1,TM                                     #待测设备
ports：                                         #待测设备的接口
    DUT1[PORT1]
    TM[PORT1]
links:                                          #设备间的接口连线
    link1：DUT1.PORT1 to TM.PORT1
```

2.5.2 **脚本片段示例**

```python
# 设备配置与测试仪间区域为NSSA区域
gl.DUT1.send(f'''
    ctrl+zsystem-view
    ospfv3 100
    area 1
    nssa            
    interface {gl.DUT1.PORT1.l3intf}
    ospfv3 100 area 1
''')
## 网络测试仪模拟OSPFv3 Router作为NSSA及ASBR,发布Type-7 LSA
ospfv3router2 = gl.TM.PORT2.CreateRouter(
    RouterName="OSPFv3_2",
    RouterType='ospfv3router',
    RouterId=gl.TM.PORT2.ip,
    DeviceBlockType='ipv6'
)
## 模拟router LSA,N bit位：支持NSSA外部LSA,router类型为ASBR
ospfv3router2.Ospfv2CreateRouterLsa(Lsaname='routerlsa',Options='8',RouterType='E')
### 设置OSPFv3 router属性,接口的ipv6地址、网关ipv6地址、地址掩码长度、设备角色为ABR和ASBR、区域ID、hello定时器、dead定时器、接口网络类型、邻居LSA选项值(取27表示支持NSSA外部LSA、参与IPv6路由计算、活跃路由器)
ospfv3router2.Ospfv3SetSession(
    IpAddr=gl.TM.PORT2.ip6,
    SutIpAddress=gl.DUT1.PORT2.ip6, 
    PrefixLen=gl.DUT1.PORT2.masklen6,
    Abr=False,
    Asbr=True,
    Area='0.0.0.1', 
    HelloInterval=2,
    DeadInterval=8,
    NetworkType="native",
    Options=27
)
### 设置type-7 lsa,路由地址为107::1/128,个数为100,递增为::1,路由类型为2类,路由开销为10.options设置为19,表示支持NSSA
ospfv3router2.Ospfv3CreateNssaLsa(
    LsaName="nssaLsa1",
    options="19",
    StartIpv6Prefix="107::1",
    AdverRouter=gl.TM.PORT1.ip,
    PrefixLen=128,
    NumOfPriFix=100,
    Metric=10,
    IsMetric=True
)
### 下发OSPFv3router的配置
ospfv3router2.Ospfv3Enable()
### 启动测试仪的OSPFv3 router模拟
gl.TM.PORT2.StartRouter(RouterList=['ospfv3router2'],ApplyFlag=True)
# 业务检查
gl.DUT1.CheckCommand(
    'DUT1检查Type-7 LSA的路由个数符合测试仪发布数量',
    cmd='display ospfv3 100 routing',
    expect=['NSSA:100'],
    expect_count=1,
    stop_max_attempt=5,
    wait_fixed=3
)
gl.DUT1.CheckCommand(
    'DUT1检查OSPFv3 Type-7 LSA且为第2类外部路由类型的路由发布成功',
    cmd='display ipv6 routing-table 107::1 128 verbose',
    expect=['Protocol:O_NSSA2','State: Active Adv'],
    expect_count=1,
    stop_max_attempt=5,
    wait_fixed=3
)
# 业务检查完成后
# 测试仪清除router
gl.TM.PORT1.StopRouter()
gl.TM.PORT1.DestroyRouter()
```

2.5.3 **约束条件**

- 上述仅为脚本片段，实际生成时 **必须更换为实际组网中的路由地址、设备接口**,注意**测试仪必须先提前创建OSPFv3 Router可以与设备建立邻居**
- **Ospfv2CreateAsExtLsa 函数使用参数一定要参考pypilot框架说明文档.关键字参数保证大小写保持**
- **示例中创建的ospfv3 routerid使用接口ip地址,实际使用时需要与CreateRouter 中创建的RouterId一致**


