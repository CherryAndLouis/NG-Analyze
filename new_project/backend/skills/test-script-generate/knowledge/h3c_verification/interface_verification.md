# 接口验证 - H3C设备验证逻辑

**基于真实pypilot框架示例**

---

## 核心规则

**H3C设备接口查询行为**：
- 接口存在：返回接口详细信息
- 接口不存在：返回错误信息（与路由/邻居不同！）

---

## 场景1：验证接口状态

**真实示例**（来源：test_MAC_AddressManagement_20_1_3_3_T85_P48236_1_1_1.py）：

```python
# ✅ 验证配置存在（display current-configuration）
gl.DUT1.CheckCommand('通过"display current-configuration"可以看到成功添加表项配置',
    cmd='display current-configuration',
    expect=[' mac-address static 0001-0001-0001 vlan 2'],
    is_strict=True,
    stop_max_attempt=3,
    wait_fixed=5)
```

**真实示例**（来源：test_NetAnalysis_enable_hub_20_1_7_31_T127_P3_1_1_1.py）：

```python
# ✅ 验证接口配置存在（display th）
gl.DUT1.CheckCommand('检查uad enable unauthorized-hub配置成功',
    cmd='display th',
    expect=['undo uad enable unauthorized-hub'],
    is_strict=True,
    stop_max_attempt=3,
    wait_fixed=5)
```

**真实示例**（来源：test_NetAnalysis_enable_hub_20_1_7_31_T127_P3_1_1_1.py）：

```python
# ✅ 验证接口配置不存在（删除后）
gl.DUT1.CheckCommand('检查uad enable unauthorized-router配置成功',
    cmd='display th',
    not_expect=['uad enable unauthorized-router', 'uad enable unauthorized-hub'],
    is_strict=True,
    stop_max_attempt=3,
    wait_fixed=5)
```

---

## 场景2：验证接口IP地址

**真实示例**（来源：接口管理相关测试）：

```python
# ✅ 验证接口IP地址配置
gl.DUT1.CheckCommand('验证接口IP地址',
    cmd=f'display interface {gl.DUT1.PORT1.intf}',
    expect=['Internet Address is', 'Line protocol state: UP'],
    is_strict=False,
    relationship='and',
    stop_max_attempt=3,
    wait_fixed=5)
```

---

## 常见接口验证命令

| 命令 | 用途 |
|------|------|
| `display interface {intf}` | 查看接口详细信息 |
| `display ip interface {intf} brief` | 查看接口IP简要信息 |
| `display current-configuration interface {intf}` | 查看接口配置 |
| `display th` | 查看当前配置（在接口视图下） |

---

## 参数说明

| 参数 | 说明 | 常用值 |
|------|------|--------|
| `is_strict` | 是否严格匹配 | True（配置验证）/False（状态验证） |
| `relationship` | 多个expect的关系 | 'and'（全部满足）/ 'or'（满足任一） |

---

## 参考来源

**真实示例来源**：
- `example_ke` 数据库（使用 data_search_h3c_example.py 检索）
- 文件：test_MAC_AddressManagement_20_1_3_3_T85_P48236_1_1_1.py
- 文件：test_NetAnalysis_enable_hub_20_1_7_31_T127_P3_1_1_1.py
