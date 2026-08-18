# 测试仪模拟OSPF路由器方法
- 测试仪模拟OSPF路由器,指通过testmaster、testcenter等网络测试仪构造OSPF Router,与网络设备建立OSPF邻居,并模拟发布各个类型 OSPF LSA报文,以构造OSPF路由发布给网络设备,验证网络设备的OSPF协议功能.
- 注意: 测试仪接口参数可填写值,**查找pypilot框架对应函数的说明文档**
## 1. OSPF基本业务介绍
- COMWARE OSPF特性公共功能测试介绍，测试OSPF特性基础公共特性包括如下
    - OSPF邻居建立查询
    - OSPF路由查询
    - OSPF邻居震荡
    - OSPF路由震荡
## 2. 测试仪模拟OSPF Router
- 注意: 网络拓扑中DUTx/RTx为网络设备,TM/SMB/TC等一般为网络测试仪
### 2.1 测试仪模拟OSPF Router作为设备邻居
- OSPF邻居建立完全邻接关系(Full)要求:(1)同一个网络类型;(2)Hello和Dead定时器一致;(3)区域一致;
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
## 接口使能OSPF
gl.DUT1.send(f'''
    ctrl+z
    system-view            
    interface {gl.DUT1.PORT1.l3intf}
    ospf 100 area 0
    ospf timer hello 2
    ospf timer dead 8 
''')
## 网络测试仪模拟OSPF Router
ospfrouter1 = gl.TM.PORT1.CreateRouter(RouterName="OSPF_1",RouterType='ospfv2router',RouterId=gl.TM.PORT1.ip,DeviceBlockType='ipv4')
### 设置OSPF router属性,接口ip、网关ip、ip掩码长度、设备角色为ABR和ASBR、区域ID、hello定时器、dead定时器、接口网络类型、邻居LSA选项值(取2表示支持AS外部LSA的接收能力)
ospfrouter1.Ospfv2SetSession(IpAddr=gl.TM.PORT1.ip,SutIpAddress=gl.DUT1.PORT1.ip, PrefixLen=gl.DUT1.PORT1.masklen,Abr=True,Asbr=True,Area='0.0.0.0', HelloInterval=2,DeadInterval=8,NetworkType="native",Options='2')
### 下发OSPFrouter的配置
ospfrouter1.Ospfv2Enable()
### 启动测试仪的OSPF router模拟
gl.TM.PORT1.StartRouter(RouterList=['OSPF_1'],ApplyFlag=True)
# 业务检查
gl.DUT1.CheckCommand(
    'DUT1检查与DUT2的邻居建立邻接关系成功',
    cmd=f'display ospf 100 peer verbose {gl.DUT1.PORT1.l3intf}',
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
- **Ospfv2SetSession函数中使用参数一定要参考pypilot框架说明文档**

### 2.2 测试仪模拟OSPF Type-1 LSA

- Type-1 LSA:为OSPF Router LSA,描述路由器的链路状态和开销，在其始发的区域内传播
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
## 网络测试仪模拟OSPF Router
## 发布router LSA,使能了E bit位：AS外部LSA的接收能力,router类型为ASBR和ABR
ospfrouter1.Ospfv2CreateRouterLsa(Lsaname='lsa1',Options='2',RouterType='EB')
### 设置OSPF router lsa携带的100个路由地址,由101.1.1.1/32起,地址递增为 0.0.0.1,
ospfrouter1.Ospfv2CreateRouterLsaLink(
    Lsaname='OSPF_1', 
    LinkId="101.1.1.1", 
    LinkData="255.255.255.255", 
    LinkType='stub',
    CountPerDevice=100,
)  
### 下发OSPFrouter的配置
ospfrouter1.Ospfv2Enable()
### 启动测试仪的OSPF router模拟
gl.TM.PORT1.StartRouter(ApplyFlag=True)
# 业务检查
gl.DUT1.CheckCommand(
    'DUT1检查Type-1 LSA的路由个数符合测试仪发布数量',
    cmd='display ospf 100 routing',
    expect=['Intra area: 101'],
    expect_count=1,
    stop_max_attempt=5,
    wait_fixed=3
)
gl.DUT1.CheckCommand(
    'DUT1检查Type-1 LSA的其中一个路由发布成功',
    cmd='display ospf 100 routing 101.1.1.1 32 verbose',
    expect=['Type: Stub','Routing for network'],
    expect_count=1,
    stop_max_attempt=5,
    wait_fixed=3
)

# 业务检查完成后
# 测试仪清除router
gl.TM.PORT1.StopRouter()
gl.TM.PORT1.DestroyRouter()
```

2.2.3 **约束条件**

- 上述仅为脚本片段，实际生成时 **必须更换为实际组网中的路由地址、设备接口**,注意**测试仪必须先提前建立OSPF Router**
- **Ospfv2CreateRouterLsa函数中使用参数一定要参考pypilot框架说明文档**
- **注意,统计Type-1 LSA的路由时要计算设备本机发布的type-1 lsa路由数量**

### 2.3 测试仪模拟OSPF Type-3 LSA

- Type-3 LSA(Network Summary LSA):由ABR（Area Border Router，区域边界路由器）产生，描述区域内某个网段的路由，并通告给其他区域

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
## 网络测试仪模拟OSPF Router作为ABR,发布Type-3 LSA
ospfrouter1.Ospfv2SetSession(IpAddr=gl.TM.PORT1.ip,SutIpAddress=gl.DUT1.PORT1.ip, PrefixLen=gl.DUT1.PORT1.masklen,Abr=True,Area='0.0.0.0',NetworkType="native",Options='2')
## 发布network lsa,发布路由地址为103.1.1.1/32,个数为1,该函数默认会创建router-lsa,不需重复创建
ospfrouter1.Ospfv2CreateSummaryLsa(LsaName="networkSummarylsa1", FirstAddress='103.1.1.1', Prefixlength=32, NumAddress=1)
### 下发OSPFrouter的配置
ospfrouter1.Ospfv2Enable()
### 启动测试仪的OSPF router模拟
gl.TM.PORT1.StartRouter(RouterList=['OSPF_1'],ApplyFlag=True)
# 业务检查
gl.DUT1.CheckCommand(
    'DUT1检查Type-3 LSA的路由个数符合测试仪发布数量',
    cmd='display ospf 100 routing',
    expect=['Inter area: 1'],
    expect_count=1,
    stop_max_attempt=5,
    wait_fixed=3
)
gl.DUT1.CheckCommand(
    'DUT1检查OSPF Type-3 LSA的路由发布成功',
    cmd='display ospf 100 routing 103.1.1.1 32 verbose',
    expect=['Type: Inter'],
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

- 上述仅为脚本片段，实际生成时 **必须更换为实际组网中的路由地址、设备接口**,注意**测试仪必须先提前建立OSPF Router**
- **Ospfv2CreateSummaryLsa函数中使用参数一定要参考pypilot框架说明文档,关键字参数保证大小写保持**,
- **Ospfv2CreateSummaryLsa 函数默认可以创建router lsa,因此不需要 Ospfv2CreateRouterLsa 函数重复创建**

### 2.4 测试仪模拟OSPF Type-5 LSA

- Type-5 LSA(AS External LSA):由ASBR产生，描述到AS（Autonomous System，自治系统）外部的路由，通告到所有的区域（除了Stub区域和NSSA区域）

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
## 网络测试仪模拟OSPF Router作为ASBR,发布Type-5 LSA
ospfrouter1.Ospfv2SetSession(IpAddr=gl.TM.PORT1.ip,SutIpAddress=gl.DUT1.PORT1.ip, PrefixLen=gl.DUT1.PORT1.masklen,Asbr=True,Area='0.0.0.0',NetworkType="native",Options='2')
## 需要发布router lsa,且声明可以接收外部路由(E bit置位)
ospfrouter1.Ospfv2CreateRouterLsa(Lsaname='erouterlsa',Options='2',RouterType='E')
## 发布ase lsa,为第二类外部路由类型,地址为105.1.1.1/32,个数为1个
ospfrouter1.Ospfv2CreateTopExternalRouteBlock(
    BlockName="aseLSA",
    LsaType="5",
    StartingAddress="105.1.1.1",
    prefix=32,
    MetricType='type2',
    advertisingrouterid=gl.DUT1.PORT1.ip,
    number=1
)
### 下发OSPFrouter的配置
ospfrouter1.Ospfv2Enable()
### 启动测试仪的OSPF router模拟
gl.TM.PORT1.StartRouter(RouterList=['OSPF_1'],ApplyFlag=True)
# 业务检查
gl.DUT1.CheckCommand(
    'DUT1检查Type-5 LSA的路由个数符合测试仪发布数量',
    cmd='display ospf 100 routing',
    expect=['ASE: 1'],
    expect_count=1,
    stop_max_attempt=5,
    wait_fixed=3
)
gl.DUT1.CheckCommand(
    'DUT1检查OSPF Type-5 LSA且为第2类外部路由类型的路由发布成功',
    cmd='display ospf 100 routing 105.1.1.1 32 verbose',
    expect=['Type: Type2','Routing for ASEs'],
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

- 上述仅为脚本片段，实际生成时 **必须更换为实际组网中的路由地址、设备接口**,注意**测试仪必须先提前创建OSPF Router可以与设备建立邻居**
- **Ospfv2CreateAsExtLsa 函数使用参数一定要参考pypilot框架说明文档.关键字参数保证大小写保持**



### 2.5 测试仪模拟OSPF Type-7 LSA

- Type-7 LSA(NSSA External LSA):由NSSA（Not-So-Stubby Area）区域内的ASBR产生，描述到AS外部的路由，仅在NSSA区域内传播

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
    ospf 100
    area 1
    nssa            
    interface {gl.DUT1.PORT1.l3intf}
    ospf 100 area 1
''')
## 网络测试仪模拟OSPF Router作为NSSA及ASBR,发布Type-7 LSA
ospfrouter1.Ospfv2SetSession(IpAddr=gl.TM.PORT1.ip,SutIpAddress=gl.DUT1.PORT1.ip, PrefixLen=gl.DUT1.PORT1.masklen,Asbr=True,Area='0.0.0.1',NetworkType="native",Options='2')
## 模拟router LSA,N bit位：支持NSSA外部LSA,router类型为ASBR
ospfrouter2.Ospfv2CreateRouterLsa(Lsaname='routerlsa',Options='8',RouterType='E')
## 发布nssa lsa,地址为107.0.0.1/30,个数为1个,路由类型为第一类外部路由
ospfrouter2.Ospfv2CreateAsExtLsa(
    LsaName="nssaLSA",
    LsaType="7",
    Options='8',
    FirstAddress="107.1.1.1",
    PrefixLength=32,
    NumAddress=1,
    MetricType=1
)
### 下发OSPFrouter的配置
ospfrouter1.Ospfv2Enable()
### 启动测试仪的OSPF router模拟
gl.TM.PORT1.StartRouter(RouterList=['OSPF_1'],ApplyFlag=True)
# 业务检查
gl.DUT1.CheckCommand(
    'DUT1检查Type-7 LSA的路由个数符合测试仪发布数量',
    cmd='display ospf 100 routing',
    expect=['NSSA: 1'],
    expect_count=1,
    stop_max_attempt=5,
    wait_fixed=3
)
gl.DUT1.CheckCommand(
    'DUT1检查OSPF Type-7 LSA且为第1类外部路由类型的路由发布成功',
    cmd='display ip routing-table 107.1.1.1 32 verbose',
    expect=['Protocol:O_NSSA1','State: Active Adv'],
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

- 上述仅为脚本片段，实际生成时 **必须更换为实际组网中的路由地址、设备接口**,注意**测试仪必须先提前创建OSPF Router可以与设备建立邻居**
- **Ospfv2CreateAsExtLsa 函数使用参数一定要参考pypilot框架说明文档.关键字参数保证大小写保持**


