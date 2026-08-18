# Router控制API示例（从云端KE提取）

**来源**: 从云端design_ke完整KE文档中提取
**API**: StartRouter, StopRouter, DestroyRouter
**适用场景**: 所有协议Router和用户模拟的清理

---

## 1. Router启动、停止、销毁

### 基本模板

\`\`\`python
# 启动Router
gl.{DEVICE_TYPE}.{PORT}.StartRouter(
    RouterList=['{ROUTER_NAME}'],
    ApplyFlag=True
)

# 停止Router
gl.{DEVICE_TYPE}.{PORT}.StopRouter(
    RouterList=['{ROUTER_NAME}']
)

# 销毁Router
gl.{DEVICE_TYPE}.{PORT}.DestroyRouter(
    RouterName=['{ROUTER_NAME}']
)
\`\`\`

### 完整示例（BGP Router）

\`\`\`python
# 启动BGP Router
gl.TM.PORT1.StartRouter(
    RouterList=['ebgp_v4'],
    ApplyFlag=True
)

# 验证邻居建立
gl.DUT1.CheckCommand(
    '检查BGP邻居',
    cmd='display bgp peer',
    expect=['Established']
)

# 停止BGP Router
gl.TM.PORT1.StopRouter(
    RouterList=['ebgp_v4']
)

# 销毁BGP Router
gl.TM.PORT1.DestroyRouter(
    RouterName=['ebgp_v4']
)
\`\`\`

### 清理模板（teardown_class）

\`\`\`python
def teardown_class(cls):
    """清理Router"""
    # 方法1: 逐个清理
    for router_name in ['router1', 'router2']:
        gl.TM.PORT1.StopRouter(RouterList=[router_name])
        gl.TM.PORT1.DestroyRouter(RouterName=[router_name])
    
    # 方法2: 批量清理
    gl.TM.PORT1.StopRouter()
    gl.TM.PORT1.DestroyRouter()
\`\`\`

---

## 2. 设备类型映射

| Router类型 | 设备类型 | 示例 |
|-----------|---------|------|
| BGP Router | TM | gl.TM.PORT1 |
| OSPF Router | TM | gl.TM.PORT1 |
| DHCP Client | TC | gl.TC.PORT1 |
| PPPoE Client | STM | gl.STM.PORT1 |
| 802.1X Client | STM | gl.STM.PORT1 |
| Portal Client | STM | gl.STM.PORT1 |

---

## 3. 注意事项

### 启动顺序
1. CreateRouter - 创建Router
2. SetSession / Config - 配置参数
3. Enable - 使能Router（部分协议需要）
4. **StartRouter** - 启动Router ⭐

### 停止顺序
1. **StopRouter** - 停止Router ⭐
2. DestroyRouter - 销毁Router ⭐

### 错误避免
❌ 不要跳过StopRouter直接DestroyRouter
❌ 不要在StopRouter之前DestroyRouter
✅ 严格按照停止→销毁的顺序

---

**提取时间**: 2026-03-30
**文件大小**: 约2KB
