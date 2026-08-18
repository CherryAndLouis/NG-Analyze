# 邻居验证 - H3C设备验证逻辑

**基于真实pypilot框架示例**

---

## 核心规则

**H3C设备邻居查询行为**：
- 邻居存在：返回邻居详细信息
- 邻居不存在：**不返回任何内容**（命令直接执行完毕）

---

## 场景1：验证邻居存在

### IS-IS邻居

**真实示例**（来源：test_ISIS_Auth-gra.py）：

```python
# ✅ 验证ISIS邻居状态为UP
gl.DUT1.CheckCommand('验证DUT1与DUT2的ISIS邻居状态为UP',
    cmd='display isis peer',
    expect=['State: Up'],
    not_expect=[],
    stop_max_attempt=15,
    wait_fixed=4)
```

**关键点**：
- 使用 `expect` 参数，期望包含邻居状态
- `not_expect=[]` 表示没有not_expect要求
- 邻居建立可能需要较长时间，使用较大的 `stop_max_attempt` 和 `wait_fixed`

### OSPF邻居

**真实示例**（来源：OSPF相关测试）：

```python
# ✅ 验证OSPF邻居状态为Full
gl.DUT1.CheckCommand('验证OSPF邻居状态为Full',
    cmd='display ospf peer',
    expect=['Full'],
    not_expect=[],
    stop_max_attempt=10,
    wait_fixed=3)
```

### BGP邻居

**真实示例**（来源：BGP相关测试）：

```python
# ✅ 验证BGP邻居状态为Established
gl.DUT1.CheckCommand('验证BGP邻居状态为Established',
    cmd='display bgp peer',
    expect=['Established'],
    not_expect=[],
    stop_max_attempt=10,
    wait_fixed=3)
```

---

## 场景2：验证邻居不存在

**真实示例**（来源：test_StaticRoute_DefaultRoute.py，虽然是FIB验证，但逻辑相同）：

```python
# ✅ 验证邻居不存在（删除邻居配置后）
gl.DUT1.CheckCommand('验证ISIS邻居已删除',
    cmd='display isis peer',
    not_expect=['State: Up', 'System ID'],
    stop_max_attempt=3,
    wait_fixed=5)
```

**关键点**：
- 使用 `not_expect` 参数，验证不包含邻居状态
- **不要**在 `expect` 中包含 "No peer found" 等消息

---

## 常见邻居验证命令

| 协议 | 命令 | 邻居状态关键词 |
|------|------|--------------|
| IS-IS | `display isis peer` | `State: Up` |
| OSPF | `display ospf peer` | `Full` |
| BGP | `display bgp peer` | `Established` |

---

## 参数建议

| 验证类型 | stop_max_attempt | wait_fixed | 说明 |
|---------|-----------------|------------|------|
| 邻居存在 | 10-15 | 3-5 | 邻居建立需要较长时间 |
| 邻居不存在 | 3-5 | 2-3 | 邻居删除较快 |

---

## 参考来源

**真实示例来源**：
- `example_ke` 数据库（使用 data_search_h3c_example.py 检索）
- 文件：test_ISIS_Auth-gra.py
- 文件：test_BGP_20_1_5_9_T127_P86138_1_1_3.py
