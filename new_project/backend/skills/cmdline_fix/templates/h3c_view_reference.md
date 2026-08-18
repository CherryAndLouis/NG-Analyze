# H3C Comware 命令行视图完整参考

> 本文档收录 H3C Comware 系统所有常用命令行视图，用于命令行错误修复参考

---

## 1. 视图层级总览

```
用户视图 <H3C>
    │  提示符: <设备名>
    │  功能: 查看设备状态、文件管理、简单诊断
    │
    ▼ system-view
    │
系统视图 [H3C]
    │  提示符: [设备名]
    │  功能: 全局配置、进入各功能视图
    │
    ├────────────────────────────────────────────────────────────────┐
    │                                                                │
    ▼                                                                ▼
接口视图                                                          协议视图
[H3C-GE1/0/1]                                                [H3C-ospf-1]
    │                                                                │
    ├─ 以太网接口视图                                                ├─ OSPF 区域视图
    ├─ VLAN接口视图                                                  ├─ BGP 地址族视图
    ├─ LoopBack接口视图                                              ├─ RIP 视图
    ├─ NULL接口视图                                                  ├─ IS-IS 视图
    └─ 聚合接口视图                                                  └─ PIM 视图
                                                                     │
                                                                     ▼
其他功能视图                                                      详细子视图
[H3C-vlan10]                                                  [H3C-ospf-1-area-0.0.0.0]
    │                                                                │
    ├─ VLAN 视图                                                     ├─ OSPF 区域视图
    ├─ ACL 视图                                                      ├─ BGP IPv4/IPv6 地址族视图
    ├─ 用户线视图                                                    ├─ 路由策略视图
    ├─ QoS 视图                                                      └─ 地址族视图
    ├─ NAT 视图
    └─ MPLS 视图
```

---

## 2. 基础视图

### 2.1 用户视图

| 属性 | 值 |
|------|-----|
| **提示符** | `<H3C>` |
| **进入方式** | 登录设备后默认进入 |
| **主要功能** | display 查看命令、ping、tracert、文件管理、重启设备 |

**常用命令**：
```
display version          # 查看版本
display device           # 查看设备信息
display current-configuration  # 查看当前配置
ping 192.168.1.1         # Ping 测试
tracert 192.168.1.1      # 路由追踪
reboot                   # 重启设备
save                     # 保存配置
```

### 2.2 系统视图

| 属性 | 值 |
|------|-----|
| **提示符** | `[H3C]` |
| **进入方式** | 用户视图下执行 `system-view` |
| **退出方式** | `quit` 或 `return` (返回用户视图) |
| **主要功能** | 全局配置、进入各功能视图 |

**常用命令**：
```
H3C MySwitch         # 修改设备名
interface GE1/0/1        # 进入接口视图
vlan 10                  # 创建/进入 VLAN
ospf 1                   # 进入 OSPF 视图
bgp 65001                # 进入 BGP 视图
acl number 3000          # 创建 ACL
```

---

## 3. 接口视图

### 3.1 以太网接口视图

| 属性 | 值 |
|------|-----|
| **提示符** | `[H3C-GE1/0/1]` |
| **进入方式** | 系统视图下 `interface GigabitEthernet 1/0/1` |
| **主要功能** | 配置接口 IP、速率、双工、VLAN 等 |

**接口类型**：
| 接口名称 | 命令格式 | 说明 |
|---------|---------|------|
| 百兆以太网 | `interface Ethernet 1/0/1` | 100Mbps |
| 千兆以太网 | `interface GigabitEthernet 1/0/1` | 1Gbps |
| 万兆以太网 | `interface Ten-GigabitEthernet 1/0/1` | 10Gbps |
| 四万兆以太网 | `interface FortyGigE 1/0/1` | 40Gbps |
| 十万兆以太网 | `interface HundredGigE 1/0/1` | 100Gbps |

**常用命令**：
```
ip address 192.168.1.1 24        # 配置 IP 地址
ip address 192.168.1.1 255.255.255.0  # 配置 IP 地址(掩码格式)
description To-Core              # 接口描述
shutdown                         # 关闭接口
undo shutdown                    # 开启接口
speed 1000                       # 设置速率
duplex full                      # 设置全双工
port link-type access            # 设置 Access 模式
port link-type trunk             # 设置 Trunk 模式
port default vlan 10             # Access 端口加入 VLAN
port trunk allow-pass vlan 10 20 # Trunk 允许 VLAN
```

### 3.2 VLAN 接口视图 (Vlan-interface)

| 属性 | 值 |
|------|-----|
| **提示符** | `[H3C-Vlan-interface10]` |
| **进入方式** | 系统视图下 `interface Vlan-interface 10` |
| **主要功能** | 配置 VLAN 接口 IP 地址 |

### 3.3 LoopBack 接口视图

| 属性 | 值 |
|------|-----|
| **提示符** | `[H3C-LoopBack0]` |
| **进入方式** | 系统视图下 `interface LoopBack 0` |
| **主要功能** | 配置环回接口（用于 Router ID、管理） |

### 3.4 聚合接口视图

| 属性 | 值 |
|------|-----|
| **提示符** | `[H3C-Bridge-Aggregation1]` 或 `[H3C-Route-Aggregation1]` |
| **进入方式** | 系统视图下 `interface Bridge-Aggregation 1` |
| **主要功能** | 配置链路聚合 |

---

## 4. VLAN 视图

### 4.1 VLAN 配置视图

| 属性 | 值 |
|------|-----|
| **提示符** | `[H3C-vlan10]` |
| **进入方式** | 系统视图下 `vlan 10` |
| **主要功能** | 配置 VLAN 属性、添加端口 |

**常用命令**：
```
description Server-VLAN          # VLAN 描述
port GE1/0/1                     # 添加端口
port GE1/0/1 to GE1/0/10         # 批量添加端口
```

---

## 5. 路由协议视图

### 5.1 OSPF 视图

| 属性 | 值 |
|------|-----|
| **提示符** | `[H3C-ospf-1]` |
| **进入方式** | 系统视图下 `ospf 1` |
| **主要功能** | 配置 OSPF 全局参数 |

### 5.2 OSPF 区域视图

| 属性 | 值 |
|------|-----|
| **提示符** | `[H3C-ospf-1-area-0.0.0.0]` |
| **进入方式** | OSPF 视图下 `area 0` |
| **主要功能** | 配置 OSPF 区域参数 |

**常用命令**：
```
network 192.168.1.0 0.0.0.255    # 宣告网络
abr-summary 192.168.0.0 255.255.0.0  # 区域路由聚合
```

### 5.3 BGP 视图

| 属性 | 值 |
|------|-----|
| **提示符** | `[H3C-bgp]` |
| **进入方式** | 系统视图下 `bgp 65001` |
| **主要功能** | 配置 BGP 全局参数 |

### 5.4 BGP 地址族视图

| 属性 | 值 |
|------|-----|
| **提示符** | `[H3C-bgp-af-ipv4]` |
| **进入方式** | BGP 视图下 `address-family ipv4 unicast` |
| **主要功能** | 配置 BGP IPv4/IPv6 路由 |

### 5.5 RIP 视图

| 属性 | 值 |
|------|-----|
| **提示符** | `[H3C-rip-1]` |
| **进入方式** | 系统视图下 `rip 1` |
| **主要功能** | 配置 RIP 协议 |

### 5.6 IS-IS 视图

| 属性 | 值 |
|------|-----|
| **提示符** | `[H3C-isis-1]` |
| **进入方式** | 系统视图下 `isis 1` |
| **主要功能** | 配置 IS-IS 协议 |

### 5.7 静态路由 (系统视图)

```
ip route-static 0.0.0.0 0 192.168.1.1          # 默认路由
ip route-static 10.0.0.0 8 192.168.1.1         # 静态路由
ipv6 route-static :: 0 2001::1                  # IPv6 默认路由
```

---

## 6. 安全视图

### 6.1 ACL 视图

| 属性 | 值 |
|------|-----|
| **提示符** | `[H3C-acl-adv-3000]` 或 `[H3C-acl-basic-2000]` |
| **进入方式** | 系统视图下 `acl number 3000` |
| **主要功能** | 配置访问控制列表 |

**ACL 类型**：
| 类型 | 范围 | 说明 |
|------|------|------|
| 基本 ACL | 2000-2999 | 仅匹配源 IP |
| 高级 ACL | 3000-3999 | 匹配源/目的 IP、端口、协议 |
| 二层 ACL | 4000-4999 | 匹配 MAC 地址 |

### 6.2 用户线视图 (User Interface)

| 属性 | 值 |
|------|-----|
| **提示符** | `[H3C-ui-vty0-4]` 或 `[H3C-ui-console0]` |
| **进入方式** | 系统视图下 `user-interface vty 0 4` |
| **主要功能** | 配置远程登录 |

**用户线类型**：
| 类型 | 命令 | 说明 |
|------|------|------|
| Console | `user-interface console 0` | 控制台 |
| VTY | `user-interface vty 0 4` | 虚拟终端（Telnet/SSH） |
| AUX | `user-interface aux 0` | 辅助口 |

---

## 7. QoS 视图

### 7.1 流分类视图

| 属性 | 值 |
|------|-----|
| **提示符** | `[H3C-classifier-web]` |
| **进入方式** | 系统视图下 `traffic classifier web` |
| **主要功能** | 定义流量分类规则 |

### 7.2 流行为视图

| 属性 | 值 |
|------|-----|
| **提示符** | `[H3C-behavior-limit]` |
| **进入方式** | 系统视图下 `traffic behavior limit` |
| **主要功能** | 定义流量处理行为 |

### 7.3 流策略视图

| 属性 | 值 |
|------|-----|
| **提示符** | `[H3C-qospolicy-web]` |
| **进入方式** | 系统视图下 `qos policy web` |
| **主要功能** | 关联流分类和流行为 |

---

## 8. VPN 视图

### 8.1 VPN 实例视图

| 属性 | 值 |
|------|-----|
| **提示符** | `[H3C-vpn-instance-vpn1]` |
| **进入方式** | 系统视图下 `ip vpn-instance vpn1` |
| **主要功能** | 配置 VPN 实例 |

---

## 9. 组播视图

### 9.1 PIM 视图

| 属性 | 值 |
|------|-----|
| **提示符** | `[H3C-pim]` |
| **进入方式** | 系统视图下 `pim` |
| **主要功能** | 配置 PIM 组播协议 |

### 9.2 IGMP 视图

| 属性 | 值 |
|------|-----|
| **提示符** | `[H3C-igmp]` |
| **进入方式** | 系统视图下 `igmp` |
| **主要功能** | 配置 IGMP 组播协议 |

---

## 10. MPLS 视图

### 10.1 MPLS LDP 视图

| 属性 | 值 |
|------|-----|
| **提示符** | `[H3C-mpls-ldp]` |
| **进入方式** | 系统视图下 `mpls ldp` |
| **主要功能** | 配置 MPLS LDP 协议 |

---

## 11. NAT 视图

### 11.1 NAT 地址组视图

| 属性 | 值 |
|------|-----|
| **提示符** | `[H3C-nat-address-group-1]` |
| **进入方式** | 系统视图下 `nat address-group 1` |
| **主要功能** | 配置 NAT 地址池 |

---

## 12. 路由策略视图

| 属性 | 值 |
|------|-----|
| **提示符** | `[H3C-route-policy-rp1]` |
| **进入方式** | 系统视图下 `route-policy rp1 permit node 10` |
| **主要功能** | 配置路由策略 |

---

## 13. 其他视图

### 13.1 域视图 (Domain)

| 属性 | 值 |
|------|-----|
| **提示符** | `[H3C-domain-system]` |
| **进入方式** | 系统视图下 `domain system` |
| **主要功能** | 配置 AAA 域 |

### 13.2 PKI 域视图

| 属性 | 值 |
|------|-----|
| **提示符** | `[H3C-pki-domain-domain1]` |
| **进入方式** | 系统视图下 `pki domain domain1` |
| **主要功能** | 配置 PKI 证书域 |

### 13.3 端口组视图

| 属性 | 值 |
|------|-----|
| **提示符** | `[H3C-port-group-group1]` |
| **进入方式** | 系统视图下 `port-group manual group1` |
| **主要功能** | 批量配置端口 |

### 13.4 IRF 视图

| 属性 | 值 |
|------|-----|
| **提示符** | `[H3C-irf]` |
| **进入方式** | 系统视图下 `irf` |
| **主要功能** | 配置 IRF 堆叠 |

---

## 14. 视图切换命令速查

| 操作 | 命令 | 说明 |
|------|------|------|
| 进入系统视图 | `system-view` | 从用户视图进入 |
| 返回上一级 | `quit` | 逐级退出 |
| 直接返回用户视图 | `return` 或 `Ctrl+Z` | 从任意视图返回 |
| 查看当前视图命令 | `?` | 显示当前视图可用命令 |

---

## 15. 接口名称对照表

| 完整名称 | 简写 | 说明 |
|---------|------|------|
| `Ethernet` | ETH | 百兆以太网（❌ 简写不可用） |
| `GigabitEthernet` | GE | 千兆以太网（❌ 简写不可用） |
| `Ten-GigabitEthernet` | XGE | 万兆以太网（❌ 简写不可用） |
| `FortyGigE` | - | 四万兆以太网 |
| `HundredGigE` | - | 十万兆以太网 |
| `LoopBack` | - | 环回接口 |
| `NULL` | - | 空接口 |
| `Vlan-interface` | - | VLAN 接口 |
| `Bridge-Aggregation` | - | 二层聚合接口 |
| `Route-Aggregation` | - | 三层聚合接口 |

**注意**：H3C 设备命令行**不支持接口名称简写**，必须使用完整名称。

---

## 16. 常见错误修复

### 错误1: 在用户视图执行配置命令

```
<H3C>vlan 2
     ^
 % Unrecognized command found at '^' position.
```

**原因**: `vlan` 命令需要在系统视图下执行
**修复**: 先执行 `system-view` 进入系统视图

### 错误2: 在系统视图执行接口配置

```
[H3C]ip address 192.168.1.1 24
            ^
 % Unrecognized command found at '^' position.
```

**原因**: `ip address` 命令需要在接口视图下执行
**修复**: 先执行 `interface GigabitEthernet 1/0/1` 进入接口视图

### 错误3: 在 OSPF 视图执行区域配置

```
[H3C-ospf-1]network 192.168.1.0 0.0.0.255
                  ^
 % Unrecognized command found at '^' position.
```

**原因**: `network` 命令需要在 OSPF 区域视图下执行
**修复**: 先执行 `area 0` 进入区域视图

---

## 17. 命令与视图对照表

| 命令 | 所需视图 | 进入方式 |
|------|---------|---------|
| `vlan 10` | 系统视图 | `system-view` |
| `interface GE1/0/1` | 系统视图 | `system-view` |
| `ip address x.x.x.x` | 接口视图 | `interface GE1/0/1` |
| `port link-type access` | 接口视图 | `interface GE1/0/1` |
| `ospf 1` | 系统视图 | `system-view` |
| `network x.x.x.x` | OSPF 区域视图 | `ospf 1` → `area 0` |
| `bgp 65001` | 系统视图 | `system-view` |
| `peer x.x.x.x` | BGP 视图 | `bgp 65001` |
| `acl number 3000` | 系统视图 | `system-view` |
| `rule permit ip` | ACL 视图 | `acl number 3000` |
| `ip route-static` | 系统视图 | `system-view` |
| `shutdown` | 接口视图 | `interface GE1/0/1` |

---

## 18. 参考来源

- H3C ComwareV7 命令行视图介绍
- H3C 基础配置指导 CLI 配置
- H3C 三层技术 IP 路由配置指导
- H3C ACL 和 QoS 配置指导
