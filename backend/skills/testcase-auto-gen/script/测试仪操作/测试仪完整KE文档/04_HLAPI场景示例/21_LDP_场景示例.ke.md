---
tags: [test-automation, testmaster, scenario-example]
keywords: [5.21. LDP, TestMaster, 场景示例]
priority: medium
category: 场景示例文档
source: 21_LDP.html
---

# 5.21. LDP 场景示例

## 概述

本文档提供 5.21. LDP 的常用场景示例，包含完整的Python脚本示例。


## 场景 1: 5.21. LDP

### Python示例

```python
#变量配置
routerid='1.1.1.1'
firstAddress='192.1.1.1'
sutip='10.0.0.5'
testerip='10.0.0.1'

# 在测试仪ctx端口1创建ldp router对象ldprouter1
ldprouter1=ctx.port1.CreateRouter(RouterName="ldprouter1",RouterType="ldprouter",RouterId=routerid,FlagPing=True)
# ldprouter1设置ldp协议仿真参数
ldprouter1.LdpSetSession(TesterIp=testerip,SutIp=sutip, HelloType='targeted',TargetedHelloTimer=30)
# ldprouter1协议仿真创建出口LSP池
ldprouter1.LdpCreateEgressLspPool(PoolName="Ipv4PrefixLsp",NumLsp=12,FecType='prefix',PrefixFirstAddress=firstAddress,PrefixPrefixLength=24)
# ldprouter1协议仿真根据POOL建立相应的LSP
ldprouter1.LdpEstablishLspPool(PoolName="Ipv4PrefixLsp")
# ldprouter1使能ldp协议仿真功能
ldprouter1.LdpEnable()
# 测试仪ctx端口1启动协议仿真
ctx.port1.StartRouter()
time.sleep(10)
# ldprouter1协议仿真获取出口lsp条目信息
PrefixPrefixLength,num = ldprouter1.LdpRetrieveEgressLspPool(type='ipv4_prefix_host_egress',PoolName='Ipv4PrefixLsp',PrefixPrefixLength='PrefixPrefixLength',NumLsp='numlsp')
# 获取LDP统计信息
NumLabelRequestReceived,NumLabelWithdrawSent=ldprouter1.LdpRetrieveLdpStat(NumLabelRequestReceived='NumLabelRequestReceived',NumLabelWithdrawSent='NumLabelWithdrawSent')
# 获取LDPRouter统计信息
active,HelloType, DirectedHelloTimer,TargetedHelloTimer= ldprouter1.LdpRetrieveRouter(Active='Active',HelloType='HelloType',DirectedHelloTimer='DirectedHelloTimer',TargetedHelloTimer='TargetedHelloTimer')
# ldprouter1撤销pool对应的lsp
ldprouter1.LdpTeardownLspPool(PoolName="Ipv4PrefixLsp")
# ldprouter1协议撤销Ldp的出口lsp池
ldprouter1.LdpDeleteEngressLspPool(PoolName="Ipv4PrefixLsp")
# ldprouter1去使能ldp协议仿真功能
ldprouter1.LdpDisable()
# 停止路由仿真
ctx.port1.StopRouter()
# 销毁已创建的Router对象
ctx.port1.DestroyRouter()
```

---


## 使用说明

### 适用场景
- 自动化测试脚本开发
- 测试场景验证
- 测试仪功能学习

### 注意事项
1. 示例代码中的参数值（如IP地址、MAC地址）需要根据实际环境修改
2. 端口名称（如SMB_PORT1）需要根据实际拓扑配置修改
3. 建议先理解示例代码的逻辑，再应用到实际测试中

## 文档信息
- **源文档**: 21_LDP.html
- **生成时间**: 2026-04-25
- **场景数量**: 1
