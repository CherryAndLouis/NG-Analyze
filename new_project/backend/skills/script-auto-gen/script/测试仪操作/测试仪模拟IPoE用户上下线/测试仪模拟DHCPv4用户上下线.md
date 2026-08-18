# 测试仪模拟DHCPv4用户上下线host构造和检查方法

## 1. 测试仪模拟DHCPv4用户上下线
1. **测试仪模拟DHCPv4用户上下线介绍**
    - 注意: 网络拓扑中DUTx/RTx为网络设备,TM/SMB/TC/STM等一般为网络测试仪

## KE作者
作者：zhangzhengyu 17210

## 2. 测试仪模拟DHCPv4用户上下线测试分析

### 2.1 测试仪模拟DHCPv4用户上下线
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

        # STM构造dhcpv4用户上线
        host_dhcpv4 = gl.STM.PORT1.CreateAccessHost(HostName="host_dhcpv4", IpVersion="ipv4")
        dhcphost1=gl.STM.PORT1.CreateRouter(RouterName="dhcphost1", RouterType="dhcpclient", HostName="host_dhcpv4")
        dhcphost1.SetSession(Count=1, AutoRetryNum=3, LocalMacModifer="00:00:00:00:00:01", LocalMac="94:29:2f:00:00:04")
        dhcphost1.SetSession(FlagGateway=True, Ipv4Gateway="10.4.11.1", FlagBroadcast=True, FlagRelayAgentOption=False)
        dhcphost1.Enable()
        dhcphost1.Bind()
		
        #dhcpv4用户下线
        dhcphost1.Release()
        dhcphost1.Disable()

        #测试仪销毁host
        gl.STM.PORT1.DestroyRouter()
        gl.STM.PORT1.DestroyHost(HostName="host_dhcpv4")

```
2.1.3 **约束条件**
- 上述仅为脚本片段，实际生成时需要考虑前置条件topox和conftest，脚本强依赖前置条件
- 邻居建立支持多地址族

