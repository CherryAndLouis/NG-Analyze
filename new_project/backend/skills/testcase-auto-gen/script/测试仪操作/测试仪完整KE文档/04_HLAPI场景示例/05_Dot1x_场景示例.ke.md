---
tags: [test-automation, testmaster, scenario-example]
keywords: [5.5. Dot1x, TestMaster, 场景示例]
priority: medium
category: 场景示例文档
source: 05_Dot1x.html
---

# 5.5. Dot1x 场景示例

## 概述

本文档提供 5.5. Dot1x 的常用场景示例，包含完整的Python脚本示例。


## 场景 1: 5.5. Dot1x

### Python示例

```python
# 创建802.1x Host
host1=SMB_PORT1.CreateHost(HostName='host1', HostType='802_1x', ConnectRate=100)
# 配置802.1x Host
host1.Config(EapAuthMethod="md5", UserId="testmaster", Password="testmaster")
# 开始认证
host1.StartAuthentication()
# 登出
host1.Logout()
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
- **源文档**: 05_Dot1x.html
- **生成时间**: 2026-04-25
- **场景数量**: 1
