
#  测试仪模拟L3层bound流量构造和检查方法
- 测试仪可以构造L3的IPv4、IPv6层流量
## 1. 测试仪模拟L3层bound流量业务介绍
1. **测试仪构造L3层bound流量方法**
- 测试仪支持选择报文的源routeblock和目的routeblock,即路由地址池,方便大量IPv4地址之间打流
- 使用bound流时

2. **KE作者**
- 作者: guorao 23702

## 2. 测试仪创建持续流量
- 注意: 网络拓扑中DUTx/RTx为网络设备,TM/SMB/TC等一般为网络测试仪
- 创建的流为持续发送流
### 2.1 测试仪构造IPv4 bound流量
- 本节只说明构建IPv4的bound流量,即根据测试仪创建Router上添加的RouteBlock(路由地址池)之间,创建流
- 本示例流为持续流量
#### 2.1.1 **脚本片段测试组网（设备+连接）**
- 测试网络拓扑和脚本代码片段如下：
- 示例构造报文流向为 TM.PORT2 -> DUT1 -> TM.PORT1，使用的流为Router2 -> DUT1 -> Router1
    - 示例脚本片段,要求测试仪必须已经创建了Router且已发布IPv4路由

```topox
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
    # 创建bound流
    traffic1=gl.TM.PORT2.CreateTraffic(TrafficName='bgp_ipv4_1')
    ## 创建流量发送引擎的特性参数,为 1000 fps的持续流量
    traffic1.CreateProfile(
        Name='profile1', # 必选,str。流量发送引擎名称
        Type='Constant', # 可选,str。流量发送类型,为Constant/Burst，默认值 Constant,
        TrafficLoad=1000, # 可选,int。流量的负荷（结合流量的单位设置该值），默认值10
        TrafficLoadUnit='fps', # 可选,str。流量速率单位，可取值:fps/kbps/mbps/percent，默认值percent
    )
    ## 在TM.PORT2端口创建三层流量,IPv4报文目的地址为105.1.1.1起始递增的50个ip地址,IPv4源地址为TM.PORT1的ip地址,网关为DUT1.PORT2的IP地址
    stream1 = traffic1.CreateStream(
        StreamName='stream1',   # 必选, str。报文流名称
        FrameLen=[128],         # 可选, list。 报文指定长度
        SrcPoolName='block2',   # 必选, str。源Routeblock名称
        DstPoolName='block1',   # 必选, str。目的Routeblock名称
        L3BoundType='IPv4',     # 必选, str。指定报文为IPv4封装
        FrameLenMode='fixed',   # 必选, str。报文长度模式
        ProFileName='profile1'  # 必选,str。stream使用的流量模型名称
    )
    ## 在TM.PORT2端口创建三层流量,IPv4报文目的地址为105.1.1.1起始递增的50个ip地址,IPv4源地址为TM.PORT1的ip地址,网关为DUT1.PORT2的IP地址
    stream1 = traffic1.CreateStream(
        StreamName='stream1',
        FrameLen=[128],
        SrcPoolName='block2',
        DstPoolName='block1',
        L3BoundType='IPv4',
        FrameLenMode='fixed',
        ProFileName='profile1'          # 必选,str。stream使用的流量模型名称
    )
    # 流创建成功才进行判断
    if stream1:
        # 创建流量发送接口流量统计对象
        staEngine2 = gl.TM.PORT2.CreateStaEngine(StaEngineName='staEngine2', StaType='Statistics')
        staEngine2.CleanPortStats()
        # 创建流量接收接口流量统计对象
        staEngine1 = gl.TM.PORT1.CreateStaEngine(StaEngineName='staEngine1', StaType='Statistics')
        # 确认测试仪接收流量未丢包
        with atf_assert('发送流量:stream1,检查stream1流量未丢包') as ars:
            # 发送流量前清除发送端和接收端的统计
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
gl.TM.PORT2.DestroyTraffic(TrafficName = "bgp_ipv4_1")

```

#### 2.1.3 **约束条件**

- 上述仅为脚本片段，实际生成时**需转为实际组网中的接口和设备**
- **CreateStream函数使用时参数,要参考pypilot框架说明文档**
- 注意**流量检查不要自创封装函数,严格按照以上脚本片段样式去生成**
- 注意, ***测试仪必须预先创建了Router且发布了IPv4地址的RouteBlock***

## 3. 约束条件

1. **参考条件**
   - KE仅为代码片段，脚本片段与上文的脚本片段测试组网强相关，新生成的脚本必须基于conftest的上下文
   - 注意,**本示例针对要测试业务,测试仪已在两端都创建了Router且发布IPv4 RouteBlock地址池情况,流量为IPv4报文流**




