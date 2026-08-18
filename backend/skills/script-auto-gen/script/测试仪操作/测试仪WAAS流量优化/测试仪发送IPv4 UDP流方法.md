
#  测试仪模拟L3层UDP流量构造和检查方法
- 测试仪可以构造L3的IPv4、IPv6层流量
## 1. 测试仪模拟L3层UDP流量业务介绍
1. **测试仪构造L3层UDP流量方法**
- 测试仪支持选择报文的源UDP端口号和目的UDP端口号,方便大量IPv4地址之间打流

2. **KE作者**
- 作者: yangbaohua 25981

## 2. 测试仪创建持续流量
- 注意: 网络拓扑中DUTx/RTx为网络设备,TM/SMB/TC等一般为网络测试仪
- 创建的流为持续发送流
### 2.1 测试仪构造IPv4 UDP流量
- 本节只说明构建IPv4的UDP流量,即根据测试仪构建IP报文的基础上添加UDP头部，通过修改UDP端口号的count数，生成大量会话的流量
- 本示例流为持续流量
#### 2.1.1 **脚本片段测试组网（设备+连接）**
- 测试网络拓扑和脚本代码片段如下：
- 示例构造报文流向为 TM.PORT2 -> DUT1 ----DUT2 ---> TM.PORT1
    - 示例脚本片段,要求测试仪必须已经创建了device且路由可达的情况下

```topox
devices：
    DUT1,TM                                     #待测设备
ports：                                         #待测设备的接口
    DUT1[PORT1]
    DUT1[PORT2]
	DUT2[PORT1]
    DUT2[PORT2]
    TM[PORT1]
    TM[PORT2]
links:        
    link1：DUT1.PORT1 to DUT1.PORT1	#设备间的接口连线
    link1：DUT1.PORT2 to TM.PORT1
    link1：DUT2.PORT2 to TM.PORT2
```

#### 2.1.2 **脚本片段示例**

```python
    # 创建UDP流
		
        desMac_DUT1 = gl.DUT1.getStringValue(cmd=f'display interface {gl.DUT1.PORT2.intf}',
                            target='hardware address')	# 获取该IP数据流的目的MAC地址
		TxMode='L3_CONTINUOUS_MODE'	# 可选, str。 数据流的发送方式, 默认为L3_CONTINUOUS_MODE
        FrameLen=[128],         	# 可选, list。 报文指定长度
        FrameRate=200000,   		# 可选, int。流的速率（pps）,当同时设置带宽占有率和pps时,FrameRate有效
        DesMac=desMac_DUT1,   		# 必选, str。该IP数据流的目的MAC地址(格式为H.H.H)
        SrcMac="1-1-1",     		# 必选, str。该IP数据流的源MAC地址(格式为H.H.H)
        DesIP="90.1.1.2",   		# 必选, str。该IP数据流的目的IP地址(格式为X.X.X.X)
        SrcIP="80.1.1.2"  			# 必选,	str。该IP数据流的源IP地址(格式为X.X.X.X)
		SrcPort=1024				# 可选,	str。必选数据流的源端口号(缺省为2000)
		DesPort=1024				# 可选,	str。必选数据流的目的端口号(缺省为2000)
		
        gl.TM.PORT1.CreateUDPStream(TxMode=TxMode, FrameLen=FrameLen, FrameRate=FrameRate, DesMac=DesMac, SrcMac=SrcMac, DesIP=DesIP, SrcIP=SrcIP, SrcPort=SrcPort, DesPort=DesPort)
        gl.TM.PORT1.Run()
        atf_wait('固定等待', 15)
		
		gl.DUT1.CheckCommand('DUT1端查看sdwan隧道流量统计存在，流量转发成功',
                        cmd=f'dis tunnel flow-statisticsverbose',
                        not_expect=[' Out pps : 0'],
                        stop_max_attempt=3,
                        wait_fixed=30)  
...

# 业务完成后要清除创建的流量
 gl.TC.PORT1.Stop()
 gl.TC.PORT1.DeleteAllStream()

```

#### 2.1.3 **约束条件**

- 上述仅为脚本片段，实际生成时**需转为实际组网中的接口和设备**
- **CreateStream函数使用时参数,要参考pypilot框架说明文档**
- 注意**流量检查不要自创封装函数,严格按照以上脚本片段样式去生成**


## 3. 约束条件

1. **参考条件**
   - KE仅为代码片段，脚本片段与上文的脚本片段测试组网强相关，新生成的脚本必须基于conftest的上下文





