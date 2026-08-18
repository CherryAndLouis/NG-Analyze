# 测试仪模拟PPPoE用户上下线host构造和检查方法

## 1. 测试仪模拟PPPoE用户上下线
1. **测试仪模拟PPPoE用户上下线介绍**
    - 注意: 网络拓扑中DUTx/RTx为网络设备,TM/SMB/TC/STM等一般为网络测试仪

## KE作者
作者：zhangzhengyu 17210

## 2. 测试仪模拟PPPoE用户上下线测试分析

### 2.1 测试仪模拟PPPoE用户上下线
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

        # STM构造pppoev4用户上线
        pppoev4 = gl.STM.PORT1.CreateRouter(RouterType="PPPoEClient", RouterName="pppoev4", RouterId="192.0.0.1")
        pppoev4.SetSession(Count=1, AutoRetryNum=3, LocalMac="00:11:94:00:01:01", AuthenticationRole="chap", Username="TestMaster", Password="123456", PPPoERetransmitTimer=3, PPPoEMaxRetransmitCount=10, ConnectRate=10, DisconnectRate=10)
        pppoev4.Enable()
        gl.STM.PORT1.StartRouter()
		
        #下线pppoe用户
        gl.STM.PORT1.StopRouter()

        #删除STM上的device
        gl.STM.PORT1.DestroyRouter()

```
2.1.3 **约束条件**
- 上述仅为脚本片段，实际生成时需要考虑前置条件topox和conftest，脚本强依赖前置条件
- 邻居建立支持多地址族

