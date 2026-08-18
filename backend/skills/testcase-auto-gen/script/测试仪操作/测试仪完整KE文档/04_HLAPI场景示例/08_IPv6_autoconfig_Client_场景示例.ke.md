---
tags: [test-automation, testmaster, scenario-example]
keywords: [5.8. IPv6_autoconfig_Client, TestMaster, 场景示例]
priority: medium
category: 场景示例文档
source: 08_IPv6_autoconfig_Client.html
---

# 5.8. IPv6_autoconfig_Client 场景示例

## 概述

本文档提供 5.8. IPv6_autoconfig_Client 的常用场景示例，包含完整的Python脚本示例。


## 场景 1: 5.8. IPv6_autoconfig_Client

### Python示例

```python
# 创建ipv6_autoconfig Client
Router1=SMB_PORT1.CreateRouter(RouterName="Router1", RouterType="IPv6_Autoconfig_Client")
# 配置ipv6_autoconfig Client
Router1.Config(deviceCount=1, vlanLayerCnt=2, macStart="00:10:94:00:00:62", vlan1IdStart=100, vlan2IdStart=200)
# IPv6 Autoconfig用户拨号上线
Router1.Bind()
# IPv6 Autoconfig用户下线
Router1.Release()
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
- **源文档**: 08_IPv6_autoconfig_Client.html
- **生成时间**: 2026-04-25
- **场景数量**: 1
