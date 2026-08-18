
#  Avalanche测试仪模拟SSLVPN用户上下线等构造和检查方法
- 测试仪可以构造模拟SSLVPN用户上下线
## 1. 测试仪模拟模拟SSLVPN用户上下线业务介绍
1. **测试仪模拟SSLVPN用户上下线流量方法**
- 使用7层Avalanche测试仪模拟用户上下线操作，需要使用自动化环境的测试仪环境，登录ITC执行机，先构造生成用户上下线的流量模板，如构造的流量模板为：sslvpn_login_logout.spf
- 该调用也适用于SSLVPN访问资源的测试仪调用

2. **KE作者**
- 作者: haoguilan 13127

## 2. 测试仪创建持续流量
- 注意: 网络拓扑中DUTx/RTx为网络设备,Avalanche为7层测试仪
- 创建的流为持续发送流
### 2.1 测试仪构造模拟SSLVPN用户上下线
- 本节只说明使用如何调用模板使用情况
#### 2.1.1 **脚本片段测试组网（设备+连接）**
- 测试网络拓扑和脚本代码片段如下：
- 示例构造报文流向为 Avalanche.PORT1 -> DUT1
    - 示例脚本片段,要求测试仪为客户端模拟用户上下线

```topox
devices：
    DUT1,Avalanche                                     #待测设备
ports：                                         #待测设备的接口
    DUT1[PORT1]
    Avalanche[PORT1]
links:                                          #设备间的接口连线
    link1：DUT1.PORT1 to Avalanche.PORT1
```

#### 2.1.2 **脚本片段示例**

```python
    #设置DUT.port1的IP地址，由于SSLVPN脚本中Action比较复杂，目前看到的脚本无法修改Action中的IP地址，所以Action中地址即网关为接口IP
    gateway = '17.141.25.1'
    gl.DUT1.send(f'''
                ctrl+z
                system-view            
                interface {gl.DUT1.PORT1.intf}
                ip address {gateway}  {gl.DUT1.PORT1.masklen}
                ''')
    AvalancheIP = str(ipaddress.IPv4Address(gl.DUT1.PORT2.ip)+ 10)

    # Avalanche测试仪TCL API所在的绝对路径
    pathAvalanche = "E:/Program Files (x86)/Spirent Communications/Spirent TestCenter 4.79/Layer 4-7 Application/TclAPI"
        
    #avalanche测试仪初始化
    gl.Avalanche.create_tcl_object()
    gl.Avalanche.InitEnv(pathAvalanche)
    
    #加载流量模板
    file_path = os.path.dirname(os.path.abspath(__file__))
    file_path_1 = file_path.replace('\\', '/')
    avalanche_file = f"{file_path_1}/resource/sslvpn_login_logout.spf"
    gl.Avalanche.LoadConfigFile(avalanche_file)
    #设置client端参数
    gl.Avalanche.ConfigClientNetwork(name='Default',ipType='ipv4',ipAddr={AvalancheIP},ipCount='10',gateway={gateway},netmask=gl.DUT.PORT1.masklen)
    #
    #占用测试仪端口
    gl.Avalanche.ReservePorts(name='Default',ports=gl.Avalanche.PORT1.name,type='CLIENT',info=gl.Avalanche.term.access_address)  
    #开始测试
    gl.Avalanche.RunTest()
    #等待测试
    gl.Avalanche.WaitTest(time=20)
    #设备上检查用户上下线情况或者反复拷机情况

    #停止打流
    gl.Avalanche.StopTest()
    gl.Avalanche.CleanTest()

```

#### 2.1.3 **约束条件**

- 上述仅为脚本片段，实际生成时**需转为实际组网中的接口和设备**
- **CreateStream函数使用时参数,要参考pypilot框架说明文档**
- 注意, ***必须先生成流量模板，放到固定路径下调用***

## 3. 约束条件

1. **参考条件**
   - KE仅为代码片段，脚本片段与上文的脚本片段测试组网强相关，新生成的脚本必须基于conftest的上下文




