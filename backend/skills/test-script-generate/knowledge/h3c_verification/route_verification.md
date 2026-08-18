# 路由验证 - H3C设备验证逻辑

**基于真实pypilot框架示例**

---

## 核心规则

**H3C设备路由查询行为**：
- 路由存在：返回路由详细信息
- 路由不存在：**不返回任何内容**（命令直接执行完毕）

---

## 场景1：验证路由存在

**真实示例**（来源：test_StaticRoute_DefaultRoute.py）：

```python
# ✅ 验证FIB表项添加成功
gl.DUT1.CheckCommand('检查FIB表项添加成功',
    cmd='display fib',
    expect=['0.0.0.0/0 1.1.1.99 USGR Vlan10'],
    stop_max_attempt=3,
    wait_fixed=5,
    failed_assist=['display fib'])
```

**关键点**：
- 使用 `expect` 参数，期望包含路由信息
- 使用 `failed_assist` 提供辅助命令用于调试

---

## 场景2：验证路由不存在

**真实示例**（来源：test_StaticRoute_DefaultRoute.py）：

```python
# ✅ 验证FIB表项删除成功
gl.DUT1.CheckCommand('检查FIB表项删除成功',
    cmd='display fib 0.0.0.0',
    not_expect=['0.0.0.0/0'],
    stop_max_attempt=3,
    wait_fixed=5,
    failed_assist=['display fib'])
```

**真实示例**（来源：test_StaticRoute_DefaultRoute.py）：

```python
# ✅ 验证VN表项删除成功（多个not_expect）
gl.DUT1.CheckCommand('检查VN表项删除成功',
    cmd=f'ctrl+z\nsystem-view\nprobe\ndisplay system internal fib vn index {vn_index1} {gl.DUT1.PORT1.slot}',
    not_expect=[
        'Nexthop: 1.1.1.99',
        'LclAddr: 1.1.1.100',
        f'IfIdx: {if_index1}',
    ],
    stop_max_attempt=3,
    wait_fixed=5,
    failed_assist=[f'ctrl+z\nsystem-view\nprobe\ndisplay system internal fib vn index {vn_index1} {gl.DUT1.PORT1.slot}'])
```

**关键点**：
- 使用 `not_expect` 参数，验证不包含路由信息
- **不要**在 `expect` 中包含 "No matching route found" 等消息
- 可以使用多个 `not_expect` 验证多个内容

---

## 常见路由验证命令

| 命令 | 用途 |
|------|------|
| `display ip routing-table` | 查看IPv4路由表 |
| `display ipv6 routing-table` | 查看IPv6路由表 |
| `display fib` | 查看FIB表 |
| `display fib {ip}` | 查看指定IP的FIB表项 |

---

## 参考来源

**真实示例来源**：
- `example_ke` 数据库（使用 data_search_h3c_example.py 检索）
- 文件：test_StaticRoute_DefaultRoute.py
