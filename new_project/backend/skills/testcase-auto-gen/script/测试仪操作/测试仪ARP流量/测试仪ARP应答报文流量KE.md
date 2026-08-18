# 测试仪ARP应答报文流量构造和检查方法

## 1. 测试仪模拟发送ARP应答报文
1. **测试仪模拟发送ARP应答报文介绍**
    - 注意: 网络拓扑中DUTx/RTx为网络设备,TM/SMB/TC/STM等一般为网络测试仪

## KE作者
作者：sunguirong 13074

## 2. 测试仪模拟发送ARP应答报文分析

### 2.1 测试仪模拟发送ARP应答报文
- 测试网络拓扑和脚本代码片段如下：

2.1.1 **脚本片段测试组网（设备+连接）**
```
devices：
    DUT1                                   	#待测设备
    TM                                   	#测试仪
ports：
    DUT1[PORT1]                          	#待测设备的接口
    TM[PORT1]                        		#测试仪的接口
links:                                   	#设备间的接口连线
    link1：DUT1.PORT1 to TM.PORT1
```

2.1.2 **脚本片段示例**
```python

        # 测试仪构造ARP应答报文Burst流
		gl.TM.PORT1.CreateARPStream(TxMode='L3_SINGLE_BURST_MODE', BurstCount=2, FrameLen=[128,1500], ArpType=2, ArpDesMac="1-1-1", ArpSrcMac="2-2-2", ArpDesIP="1.0.0.2", ArpSrcIP="1.0.0.3")
        # 测试仪端口启动流量
		gl.TM.PORT1.Run()
		
		# 测试仪构造带VLAN的ARP应答报文Burst流
		gl.TM.PORT1.CreateARPStream(TxMode='L3_SINGLE_BURST_MODE', BurstCount=100, FrameLen=[128], VlanID=10, ArpType=2, ArpDesMac="1-1-1", ArpSrcMac="2-2-2", ArpDesIP="10.0.0.1", ArpSrcIP="10.0.0.2")
		# 测试仪端口启动流量
		gl.TM.PORT1.Run()
		
		# 测试仪构造ARP应答报文持续流
		gl.TM.PORT1.CreateARPStream(TxMode='L3_CONTINUOUS_MODE', FrameLen=[128], FrameRate=20, ArpType=2, ArpDesMac="1-1-1", ArpSrcMac="2-2-2", ArpDesIP="10.0.0.1", ArpSrcIP="10.0.0.2")
        # 测试仪端口启动流量
		gl.TM.PORT1.Run()
		# 测试仪端口停止流量
		gl.TM.PORT1.Stop()
```
2.1.3 **约束条件**
- 上述仅为脚本片段，实际生成时需要考虑前置条件topox和conftest，脚本强依赖前置条件