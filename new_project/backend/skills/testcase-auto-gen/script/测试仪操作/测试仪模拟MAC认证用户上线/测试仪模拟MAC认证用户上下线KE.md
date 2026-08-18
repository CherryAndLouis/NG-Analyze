# 测试仪模拟MAC认证用户上线device构造和检查方法

## 1. 测试仪模拟MAC认证用户上线
1. **测试仪模拟MAC认证用户上线介绍**
    - 注意: 网络拓扑中DUTx/RTx为网络设备,TM/SMB/TC/STM等一般为网络测试仪

## KE作者
作者：zhangzhengyu 17210

## 2. 测试仪模拟MAC认证用户上线分析

### 2.1 测试仪模拟MAC认证用户上线
- 测试网络拓扑和脚本代码片段如下：

2.1.1 **脚本片段测试组网（设备+连接）**
```
devices：
    DUT1                                   #待测设备
    STM                                   #测试仪
ports：
    DUT1[PORT1]                                         #待测设备的接口
    STM[PORT1]                                         #测试仪的接口
links:                                          #设备间的接口连线
    link1：DUT1.PORT1 to STM.PORT1
```

2.1.2 **脚本片段示例**
```python

        #测试仪创建NewMAC流量
        gl.STM.PORT1.CreateIPStream(Name='P1_1',FrameLen=256,TxMode='L3_SINGLE_BURST_MODE',BurstCount=10,DesMac=list(CVarsAndFuncs.P2_host.values())[0],SrcMac=list(CVarsAndFuncs.P1_host.values())[0],DesIP=list(CVarsAndFuncs.P2_host.keys())[0],SrcIP=list(CVarsAndFuncs.P1_host.keys())[0])

        #打流触发MAC认证用户上线
        gl.STM.PORT1.StartTraffic(StreamNameList=['P1_1']) 

        #测试仪销毁host
        gl.STM.PORT1.DestroyHost(HostName='host1')

```
2.1.3 **约束条件**
- 上述仅为脚本片段，实际生成时需要考虑前置条件topox和conftest，脚本强依赖前置条件
- 邻居建立支持多地址族

