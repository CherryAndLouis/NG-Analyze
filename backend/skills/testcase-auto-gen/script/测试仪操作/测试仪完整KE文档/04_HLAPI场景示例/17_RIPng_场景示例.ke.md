---
tags: [test-automation, testmaster, scenario-example]
keywords: [5.17. RIPng, TestMaster, 场景示例]
priority: medium
category: 场景示例文档
source: 17_RIPng.html
---

# 5.17. RIPng 场景示例

## 概述

本文档提供 5.17. RIPng 的常用场景示例，包含完整的Python脚本示例。


## 场景 1: 5.17. RIPng

### Python示例

```python
#Port1创建RIPng Router
RipngRouter1=SMB_PORT1.CreateRouter(RouterName='RipngRouter1', RouterType='RIPngRouter', RouterId='10.0.0.1')
#创建RIP协议仿真参数
RipngRouter1.RipngSetSession(SutIp='2018::1', TestIp='2018::2', PrefixLen=128)
#添加地址池路由到RipngRouter1
RipngRouter1.RipngCreateRouteBlock(BlockName='p1', NextHop='fe80::1', StartIPAddress='2000::1', PrefixLength=64, Number=5000)
#使能Router的仿真功能
RipngRouter1.RipngEnable()
#开始协议仿真
SMB_PORT1.StartRouter()
#配置清除
RipngRouter1.RipngDisable()
SMB_PORT1.StopRouter()
SMB_PORT1.DestroyRouter()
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
- **源文档**: 17_RIPng.html
- **生成时间**: 2026-04-25
- **场景数量**: 1
