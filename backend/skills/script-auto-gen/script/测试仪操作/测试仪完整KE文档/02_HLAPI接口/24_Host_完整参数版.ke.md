---
tags: [test-automation, testmaster, hlapi, host]
keywords: [Host, STMDevice, SendArpRequest, Ping, StartPing, StopPing, GetPingStats, TestMaster, HLAPI]
priority: high
module: testmaster.hlapi.host.STMDevice
category: HLAPI接口
source: 测试仪源文档
---

# Host (STMDevice) 完整参数文档

## 类概述

**类名**: `testmaster.hlapi.host.STMDevice`
**基类**: `STMAutoNode`
**描述**: Host设备类,用于模拟网络主机行为,包括ARP请求、ICMP Ping等网络工具功能

## 方法列表

| 序号 | 方法名 | 功能描述 |
|-----|--------|---------|
| 1 | clear_class_resource | 清理类变量 |
| 2 | SendArpRequest | 发送ARP请求,获取目标IP的MAC地址 |
| 3 | Ping | 执行Ping测试(同步模式)并返回结果 |
| 4 | StartPing | 启动Ping功能(异步模式) |
| 5 | StopPing | 停止Ping功能 |
| 6 | GetPingStats | 获取Ping统计结果 |

---

## 方法详细说明

### 1. clear_class_resource

**方法功能**: 清理类变量

**入口参数**: 无

**出口参数**: 无返回值

**Python示例**:
```python
host1.clear_class_resource()
```

---

### 2. SendArpRequest

**方法功能**: 从测试仪表端口发送ARP请求,获取目标IP的MAC地址并保存映射列表

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| Host | str | ⚪ | 所请求的目的IP地址或者主机名称,默认为SutIp地址或者地址列表 | - |
| Retries | int | ⚪ | ARP请求失败重试次数 | - |
| Timer | int | ⚪ | 发送ARP请求的间隔,单位秒 | - |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 基本ARP请求
host1.SendArpRequest(Host='192.168.1.1')

# 带重试的ARP请求
host1.SendArpRequest(
    Host='192.168.1.1',
    Retries=3,
    Timer=2
)

# 批量ARP请求
host1.SendArpRequest(Host='192.168.1.1,192.168.1.2,192.168.1.3')
```

**作者**: wanglin 43730
**日期**: 2023-10-09

---

### 3. Ping

**方法功能**: 启动device的ping功能(同步模式),执行Ping测试并返回结果

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| Host | str | ⚪ | 所请求的目的IP地址或者主机名称,默认为SutIp地址或者地址列表 | - |
| Count | int | ⚪ | Ping请求次数 | - |
| Interval | int | ⚪ | 发送Ping请求的间隔,单位秒 | - |
| ApplyFlag | bool | ⚪ | 是否下发配置 | True |

**出口参数**: 成功返回Ping请求结果,失败返回False

**Python示例**:
```python
# 基本Ping测试
result = host1.Ping(Host='192.168.1.1', Count=10)

# 带间隔的Ping测试
result = host1.Ping(
    Host='192.168.1.1',
    Count=10,
    Interval=2
)

# 批量Ping测试
result = host1.Ping(
    Host='192.168.1.1,192.168.1.2',
    Count=5,
    Interval=1
)

# 不下发配置(仅配置)
result = host1.Ping(
    Host='192.168.1.1',
    Count=10,
    ApplyFlag=False
)
```

**作者**: wanglin 43730
**日期**: 2023-12-25

---

### 4. StartPing

**方法功能**: 启动device的ping功能(异步模式),在后台执行Ping测试

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| Host | str | ✅ | 所请求的目的IP地址或者主机名称 | - |
| Count | int | ✅ | Ping请求次数 | - |
| Interval | int | ✅ | 发送Ping请求的间隔,单位秒 | - |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 启动异步Ping
host1.StartPing(
    Host='192.168.1.1',
    Count=100,
    Interval=1
)

# 多个目标同时Ping
host1.StartPing(
    Host='192.168.1.1,192.168.1.2,192.168.1.3',
    Count=50,
    Interval=2
)
```

**作者**: wanglin 43730
**日期**: 2023-12-25

---

### 5. StopPing

**方法功能**: 停止device的ping功能,终止正在运行的Ping测试

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| Host | str | ✅ | 所请求的目的IP地址或者主机名称 | - |
| Count | int | ✅ | Ping请求次数 | - |
| Interval | int | ✅ | 发送Ping请求的间隔,单位秒 | - |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 停止Ping
host1.StopPing(
    Host='192.168.1.1',
    Count=100,
    Interval=1
)
```

**作者**: wanglin 43730
**日期**: 2023-12-25

---

### 6. GetPingStats

**方法功能**: 获取Ping统计结果

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| Count | int | ✅ | Ping请求次数 | - |

**出口参数**: 成功返回Ping请求结果,失败返回False

**Python示例**:
```python
# 获取Ping结果
result = host1.GetPingStats(Count=100)

# 解析结果
if result:
    print(f"Ping成功: {result}")
```

**作者**: wanglin 43730
**日期**: 2023-12-25

---

## 使用说明

### Host概述

Host类用于模拟网络主机的常用网络工具功能,主要包括:
- **ARP请求**: 解析IP地址对应的MAC地址
- **ICMP Ping**: 测试网络连通性和延迟
- **同步/异步模式**: 支持立即返回结果和后台执行两种模式

### 基本使用流程

1. **创建Host对象**: 通过Port.CreateHost()创建
2. **发送ARP请求**: 使用SendArpRequest解析MAC地址
3. **执行Ping测试**:
   - 同步模式: 使用Ping()方法立即获取结果
   - 异步模式: 使用StartPing()启动,GetPingStats()获取结果
4. **清理资源**: 使用clear_class_resource()清理

### 典型应用场景

```python
# 场景1: ARP解析
# 1. 发送ARP请求
host1.SendArpRequest(
    Host='192.168.1.1',
    Retries=3,
    Timer=2
)

# 场景2: 同步Ping测试
# 1. 执行Ping并获取结果
result = host1.Ping(
    Host='192.168.1.1',
    Count=10,
    Interval=1
)
# 2. 分析结果
if result:
    print(f"Ping测试完成: {result}")

# 场景3: 异步Ping测试
# 1. 启动Ping
host1.StartPing(
    Host='192.168.1.1',
    Count=100,
    Interval=1
)
# 2. 等待一段时间
time.sleep(60)
# 3. 获取结果
result = host1.GetPingStats(Count=100)
# 4. 停止Ping
host1.StopPing(
    Host='192.168.1.1',
    Count=100,
    Interval=1
)

# 场景4: 批量Ping测试
# 1. 启动批量Ping
host1.StartPing(
    Host='192.168.1.1,192.168.1.2,192.168.1.3',
    Count=50,
    Interval=2
)
# 2. 获取结果
result = host1.GetPingStats(Count=50)
```

### ARP请求

ARP请求用于解析IP地址对应的MAC地址:

```python
# 单个IP解析
host1.SendArpRequest(Host='192.168.1.1')

# 带重试的ARP请求
host1.SendArpRequest(
    Host='192.168.1.1',
    Retries=3,    # 重试3次
    Timer=2       # 间隔2秒
)

# 批量IP解析
host1.SendArpRequest(
    Host='192.168.1.1,192.168.1.2,192.168.1.3',
    Retries=5,
    Timer=1
)
```

### Ping同步模式

同步模式立即返回Ping结果:

```python
# 基本Ping
result = host1.Ping(
    Host='192.168.1.1',
    Count=10
)

# 带间隔的Ping
result = host1.Ping(
    Host='192.168.1.1',
    Count=10,
    Interval=2    # 每2秒发送一次
)

# 不下发配置(仅配置,不执行)
result = host1.Ping(
    Host='192.168.1.1',
    Count=10,
    ApplyFlag=False
)
```

### Ping异步模式

异步模式在后台执行Ping,需要手动获取结果:

```python
# 1. 启动异步Ping
host1.StartPing(
    Host='192.168.1.1',
    Count=100,
    Interval=1
)

# 2. 执行其他操作...
time.sleep(60)

# 3. 获取Ping结果
result = host1.GetPingStats(Count=100)

# 4. 停止Ping(可选)
host1.StopPing(
    Host='192.168.1.1',
    Count=100,
    Interval=1
)
```

### Ping结果分析

Ping结果包含以下信息:
- 发送的包数
- 接收的包数
- 丢包率
- 最小/最大/平均延迟
- TTL值

```python
result = host1.Ping(Host='192.168.1.1', Count=10)
# 结果格式示例:
# {
#     'sent': 10,
#     'received': 10,
#     'loss': 0,
#     'min_rtt': 1.2,
#     'max_rtt': 5.6,
#     'avg_rtt': 2.3
# }
```

### 批量Ping测试

支持同时Ping多个目标:

```python
# 多个目标用逗号分隔
host1.StartPing(
    Host='192.168.1.1,192.168.1.2,192.168.1.3',
    Count=50,
    Interval=2
)

result = host1.GetPingStats(Count=50)
```

---

## 注意事项

1. **Host参数**: SendArpRequest和Ping的Host参数支持单个IP或多个IP(逗号分隔)
2. **Count参数**: Ping的Count参数必须与GetPingStats的Count参数一致
3. **同步vs异步**:
   - 同步模式(Ping): 适合少量Ping请求,立即获取结果
   - 异步模式(StartPing): 适合大量或长时间Ping测试,不阻塞主流程
4. **ARP缓存**: SendArpRequest会将结果保存到映射列表中,供后续使用
5. **ApplyFlag**: Ping方法支持ApplyFlag参数,可以配置但不执行
6. **Retries参数**: SendArpRequest的Retries参数用于设置重试次数
7. **Timer参数**: SendArpRequest的Timer参数单位为秒
8. **Interval参数**: Ping的Interval参数单位为秒
9. **清理资源**: 使用完毕后建议调用clear_class_resource()清理
10. **StopPing参数**: StopPing的参数必须与StartPing的参数完全一致

---

## Ping与ARP对比

| 特性 | Ping | ARP |
|-----|------|-----|
| 协议 | ICMP | ARP |
| 功能 | 测试连通性 | 解析MAC地址 |
| 返回结果 | 延迟、丢包率 | MAC地址 |
| 同步模式 | ✅ 支持 | ✅ 支持 |
| 异步模式 | ✅ 支持 | ❌ 不支持 |
| 批量测试 | ✅ 支持 | ✅ 支持 |

---

## 常见问题排查

1. **ARP请求失败**:
   - 检查目标IP是否在同一网段
   - 确认网络连接正常
   - 增加Retries参数值

2. **Ping无响应**:
   - 确认目标IP可达
   - 检查防火墙设置
   - 验证ICMP是否被允许

3. **异步Ping无法获取结果**:
   - 确认Count参数一致
   - 等待足够的时间
   - 检查StartPing是否成功

4. **批量Ping失败**:
   - 确认IP格式正确(逗号分隔,无空格)
   - 检查所有目标IP是否可达
   - 减少并发数量

---

**文档版本**: 1.0
**最后更新**: 2023-12-25
**维护人员**: wanglin(43730)
