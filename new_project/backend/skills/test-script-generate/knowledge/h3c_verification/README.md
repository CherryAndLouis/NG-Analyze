# H3C设备验证逻辑知识库

**基于真实pypilot框架示例 - 模块化检索**

---

## 📚 文档结构

本文档库采用模块化设计，按主题拆分，支持AI模型**按需检索**。

| 文档 | 行数 | 主题 |
|------|------|------|
| **common_verification.md** | ~100 | 通用验证逻辑 |
| **route_verification.md** | ~90 | 路由验证 |
| **neighbor_verification.md** | ~110 | 邻居验证（IS-IS/OSPF/BGP） |
| **interface_verification.md** | ~100 | 接口验证 |
| **expect_usage_rules.md** | ~230 | expect参数使用规范 |

**总计**：5个文件，约630行

---

## 🎯 核心规则

**H3C设备行为特性**：
- 路由/邻居/ACL不存在时：**不返回任何内容**
- 不返回 "No matching route found" 等消息
- 命令直接执行完毕，输出为空

**验证"不存在"的正确格式**：
```python
gl.DUT1.CheckCommand('检查FIB表项删除成功',
    cmd='display fib 0.0.0.0',
    not_expect=['0.0.0.0/0'],
    stop_max_attempt=2,
    wait_fixed=3)
```

---

## 📋 按需检索

AI模型应根据验证场景检索相应的文档：

| 验证场景 | 检索文档 |
|---------|---------|
| **路由验证**（IPv4/IPv6路由、FIB表） | `route_verification.md` |
| **邻居验证**（IS-IS/OSPF/BGP邻居） | `neighbor_verification.md` |
| **接口验证**（接口状态、配置） | `interface_verification.md` |
| **通用规则**（所有验证逻辑） | `common_verification.md` |
| **expect参数使用**（字符串/正则/表格/分组） | `expect_usage_rules.md` |

---

## 📊 验证场景分类

### 验证对象存在

```python
# ✅ 正确示例
gl.DUT1.CheckCommand('验证ISIS邻居状态为UP',
    cmd='display isis peer',
    expect=['State: Up'],
    not_expect=[],
    stop_max_attempt=15,
    wait_fixed=4)
```

### 验证对象不存在

```python
# ✅ 正确示例
gl.DUT1.CheckCommand('检查FIB表项删除成功',
    cmd='display fib 0.0.0.0',
    not_expect=['0.0.0.0/0'],
    stop_max_attempt=2,
    wait_fixed=3)
```

---

## 🚫 禁止做法

**❌ 错误**：在expect中包含 "not found" 类消息
```python
gl.DUT1.CheckCommand('验证路由不存在',
    cmd='display ip routing-table 192.168.1.0',
    expect=['No matching route found'],  # ← 错误！H3C不会返回
    not_expect=['192.168.1.0'])
```

---

## 📖 快速参考

### 路由验证命令

| 命令 | 用途 |
|------|------|
| `display ip routing-table` | 查看IPv4路由表 |
| `display ipv6 routing-table` | 查看IPv6路由表 |
| `display fib` | 查看FIB表 |

### 邻居验证命令

| 协议 | 命令 | 状态关键词 |
|------|------|-----------|
| IS-IS | `display isis peer` | `State: Up` |
| OSPF | `display ospf peer` | `Full` |
| BGP | `display bgp peer` | `Established` |

### 接口验证命令

| 命令 | 用途 |
|------|------|
| `display interface {intf}` | 查看接口详细信息 |
| `display ip interface {intf} brief` | 查看接口IP信息 |
| `display current-configuration` | 查看配置 |

---

## 📝 版本信息

**文档版本**：3.0（精简模块化版）
**创建日期**：2026-04-08
**基于**：真实pypilot框架示例
**特点**：模块化检索、精简实用

---

## 🔗 参考来源

**真实示例来源**：
- `example_ke` 数据库（使用 data_search_h3c_example.py 检索）
- 所有示例均来自真实的测试代码

**相关文档**：
- pypilot框架文档：`/home/h16540/project/pypilot/`
