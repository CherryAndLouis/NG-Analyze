# 通用验证逻辑 - H3C设备

**基于真实pypilot框架示例**

---

## 核心原则

### 验证对象存在

使用 `expect` 参数：

```python
# ✅ 正确示例（来自真实代码）
gl.DUT1.CheckCommand('验证配置存在',
    cmd='display current-configuration',
    expect=[' mac-address static 0001-0001-0001 vlan 2'],
    is_strict=True,
    stop_max_attempt=3,
    wait_fixed=5)
```

### 验证对象不存在

使用 `not_expect` 参数：

```python
# ✅ 正确示例（来自真实代码）
gl.DUT1.CheckCommand('检查FIB表项删除成功',
    cmd='display fib 0.0.0.0',
    not_expect=['0.0.0.0/0'],
    stop_max_attempt=3,
    wait_fixed=5)
```

---

## H3C设备行为特性

**重要**：H3C设备在对象不存在时（路由、邻居、ACL等），**不返回 "No matching route found" 等消息**

- 命令直接执行完毕
- 输出为空或不包含该对象
- 因此，验证"不存在"时使用 `not_expect`，**不要**在 `expect` 中包含 "not found" 类消息

---

## 错误示例

**❌ 错误**：H3C不会返回这些消息
```python
gl.DUT1.CheckCommand('验证路由不存在',
    cmd='display ip routing-table 192.168.1.0',
    expect=['No matching route found'],  # ← 错误！
    not_expect=['192.168.1.0'])
```

---

## CheckCommand参数说明

| 参数 | 说明 | 常用值 |
|------|------|--------|
| `desc` | 验证描述 | 清晰描述要验证的内容 |
| `cmd` | 执行的命令 | display命令、配置命令等 |
| `expect` | 期望包含的内容 | 列表，验证存在时使用 |
| `not_expect` | 期望不包含的内容 | 列表，验证不存在时使用 |
| `is_strict` | 是否严格匹配 | True（配置）/False（状态） |
| `relationship` | 多个expect的关系 | 'and'/'or' |
| `stop_max_attempt` | 最大重试次数 | 2-15（根据场景） |
| `wait_fixed` | 等待时间（秒） | 2-5（根据场景） |
| `failed_assist` | 失败时的辅助命令 | 列表，用于调试 |

---

## 参数建议

| 验证类型 | stop_max_attempt | wait_fixed | 说明 |
|---------|-----------------|------------|------|
| 配置验证 | 3 | 2 | 快速验证 |
| 路由存在 | 3-5 | 2-3 | 路由计算较快 |
| 邻居存在 | 10-15 | 3-5 | 邻居建立慢 |
| 邻居不存在 | 3-5 | 2-3 | 邻居删除较快 |
| 接口状态 | 3 | 2 | 状态变化快 |

---

## 参考来源

**真实示例来源**：
- `example_ke` 数据库（使用 data_search_h3c_example.py 检索）
- 所有示例均来自真实的测试代码

**相关文档**：
- `route_verification.md` - 路由验证详细示例
- `neighbor_verification.md` - 邻居验证详细示例
- `interface_verification.md` - 接口验证详细示例
