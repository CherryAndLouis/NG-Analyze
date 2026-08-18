
#  测试仪发送HTTP请求
## 1. 测试仪发送HTTP请求业务介绍
1. **测试仪发送HTTP请求方法**


2. **KE作者**
- 作者: yangmingrui 30025

## 2. 测试仪创建持续流量
- 注意: 网络拓扑中DUTx/RTx为网络设备,TM/SMB/TC等一般为网络测试仪
- 创建的流为持续发送流
### 2.1 测试仪构造HTTP协议流量
- 本示例流为持续流量
#### 2.1.1 **脚本片段测试组网（设备+连接）**
- 测试网络拓扑和脚本代码片段如下：


```topox
devices：
    DUT,IXIABps                                     #待测设备
ports：                                         #待测设备的接口
    DUT[PORT1]
    DUT[PORT2]
    IXIABps[PORT1]
    IXIABps[PORT2]
links:                                          #设备间的接口连线
    link1：DUT.PORT1 to IXIABps.PORT1
    link1：DUT.PORT2 to IXIABps.PORT2
```

#### 2.1.2 **脚本片段示例**

```python
        temp = CVarsAndFuncs.bpsUser+'-'+'test-AVC-T48-P17365'
        cls.bpsUser1 = re.sub(r'\.', '-', temp)
        cls.netWorkName = 'test_AVC_T48_P17365'
        cls.testName = 'test_AVC_T48_P17365'
        # 配置BPS测试仪表
        bps = CIxBps(CVarsAndFuncs.bpsIp, CVarsAndFuncs.bpsUser, CVarsAndFuncs.bpsPassword)
        ret = bps.Login(ip=CVarsAndFuncs.bpsIp)
        bps.addUser(roles='Admin', username=cls.bpsUser1, password=CVarsAndFuncs.bpsPassword,email='', fullname='')
        #退出登录，换成新创建的user登录，避免测试冲突
        bps.Logout()
        cls.bps = CIxBps(CVarsAndFuncs.bpsIp, cls.bpsUser1, CVarsAndFuncs.bpsPassword)
        ret = cls.bps.Login(ip=CVarsAndFuncs.bpsIp)
        cls.bps.ReservePortsV2(gl.IXIABps.PORT1.intf,gl.IXIABps.PORT2.intf,group=1,capture=True,force=True)
        cls.bps.ConfigIPv4NetworkByPort(name=cls.netWorkName,host_id=CVarsAndFuncs.hostId1,ip_address=gl.IXIABps.PORT1.ip,gateway_ip_address=gl.DUT_0.PORT1.ip,netmask=gl.DUT_0.PORT1.mask, count=200)
        ret = cls.bps.SaveNetwork(name=cls.netWorkName)
        cls.bps.ConfigIPv4NetworkByPort(name=cls.netWorkName,host_id=CVarsAndFuncs.hostId2,ip_address=gl.IXIABps.PORT2.ip,gateway_ip_address=gl.DUT_0.PORT2.ip,netmask=gl.DUT_0.PORT2.mask, count=200)
        ret = cls.bps.SaveNetwork(name=cls.netWorkName)
        #配置完成，开始打流
        runid = self.bps.RunTest(name= self.testName, group=1,network=self.netWorkName)
        #停止，释放端口
        ret = self.bps.StopTest(runid) 
        self.bps.UnreservePortsV2(gl.IXIABps.PORT1.intf,gl.IXIABps.PORT2.intf)
        self.bps.CleanTest(runid)
        self.bps.Logout()
```

#### 2.1.3 **约束条件**

- 上述仅为脚本片段，实际生成时**需转为实际组网中的接口和设备****

## 3. 约束条件

1. **参考条件**
   - KE仅为代码片段，脚本片段与上文的脚本片段测试组网强相关，新生成的脚本必须基于conftest的上下文




