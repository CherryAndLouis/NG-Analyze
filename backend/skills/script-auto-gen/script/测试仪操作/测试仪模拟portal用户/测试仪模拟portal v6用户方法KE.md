# 测试仪模拟portal v6用户上线方法
- 测试仪模拟portal v6用户上线方法,指通过testmaster构造客户端,模拟客户端上线、下线等客户端动作.
- 注意: 测试仪接口参数可填写值,**查找pypilot框架对应函数的说明文档**
### 2.1 portal 用户上线
- 接口配置portal enable 命令，使用远端portal server（imc），使用TM测试仪上线用户
- 如下以TM[PORT1]为客户端，DUT1为portal接入设备，imc为portal server
- 测试网络拓扑和脚本代码片段如下：

2.1.1 **脚本片段测试组网（设备+连接）**
```
devices：
    TM,DUT1,Portal_Server                       #待测设备
ports：                                         #待测设备的接口
    TM[PORT1]
    DUT1[PORT1]
    DUT1[PORT2]
    Portal_Server[PORT1] 
    
links:                                          #设备间的接口连线
    link1：TM.PORT1 to DUT1.PORT1 
    link2：DUT1.PORT2 to Portal_Server.PORT1 
```

2.1.2 **脚本片段示例**
```python
        #业务配置
        gl.DUT1.send(f'''
            ctrl+z
            system-view            
            portal web-server ws1
            url http://[{CVarsAndFuncs.imcipv6}]:8080/portal/
            
            radius scheme rs1
            primary authentication ipv6 {CVarsAndFuncs.imcipv6} key simple {CVarsAndFuncs.passw}
            primary accounting ipv6 {CVarsAndFuncs.imcipv6} key simple {CVarsAndFuncs.passw}
            key authentication simple {CVarsAndFuncs.passw}
            key accounting simple {CVarsAndFuncs.passw}
            user-name-format without-domain
            domain name d1
            authentication portal radius-scheme rs1
            authorization portal radius-scheme rs1
            accounting portal radius-scheme rs1
            portal server 1
            ipv6 {CVarsAndFuncs.imcipv6} key simple {CVarsAndFuncs.passw}
           
            interface Vlan-interface {CVarsAndFuncs.vlanTM}
            portal ipv6 enable method direct
            portal ipv6 domain d1
            portal ipv6 apply web-server ws1
            
        ''')
        #portal用户上线操作及检查
		#测试仪端口reset
        gl.STM.PORT1.Reset()
        host_portal= gl.STM.PORT1.CreateHost(HostName="host_portal", IpVersion='ipv6', Ipv6Address=CVarsAndFuncs.useripodd6, Ipv6AddrPrefix=64,Ipv6AddrGateway=CVarsAndFuncs.gateway6)
        portalv6 = gl.STM.PORT1.CreateRouter(RouterType="portalclient", RouterName="portalv6", HostName="host_portal",FlagPing='true')
        #上线1个v6 portal用户
        portalv6.SetSession(Count=1,UserName=CVarsAndFuncs.username1,Password=CVarsAndFuncs.passw,ServerType="imc",ConnectRate=1,AuthType="direct")
        gl.STM.PORT1.StartRouter()
        atf_wait('等待3s',3)
        gl.DUT1.CheckCommand('v6 portal用户上线成功',
                    cmd=f'display portal user all',
                    expect=['State: Online','Total portal users: 1',f'{CVarsAndFuncs.useripodd6}'],
                    stop_max_attempt=3,
                    wait_fixed=3)
```
2.1.3 **约束条件**
- 上述仅为脚本片段，实际生成时需要考虑前置条件topox和conftest，脚本强依赖前置条件
- 确保TM和imc server可用


### 2.2 portal 用户下线
- 接口配置portal enable 命令，使用远端portal server（imc），使用TM测试仪上线用户
- 如下以TM[PORT1]为客户端，DUT1为portal接入设备，imc为portal server
- 测试网络拓扑和脚本代码片段如下：

2.2.1 **脚本片段测试组网（设备+连接）**
```
devices：
    TM,DUT1,Portal_Server                       #待测设备
ports：                                         #待测设备的接口
    TM[PORT1]
    DUT1[PORT1]
    DUT1[PORT2]
    Portal_Server[PORT1] 
    
links:                                          #设备间的接口连线
    link1：TM.PORT1 to DUT1.PORT1 
    link2：DUT1.PORT2 to Portal_Server.PORT1 
```

2.2.2 **脚本片段示例**
```python
        #portal用户下线操作及检查
        gl.STM.PORT1.StopRouter()
        atf_wait('等待3s',3)
        gl.STM.PORT1.DestroyHost(HostName="host_portal")

        gl.DUT1.CheckCommand('v6 portal用户下线成功',
                    cmd=f'display portal user all',
                    expect=['Total portal users: 0'],
                    stop_max_attempt=3,
                    wait_fixed=3)

```
2.2.3 **约束条件**
- 上述仅为脚本片段，实际生成时需要考虑前置条件topox和conftest，脚本强依赖前置条件
- 确保TM和imc server可用