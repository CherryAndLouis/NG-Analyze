# H3C网络设备验证命令映射手册

**版本**: v3.0
**更新时间**: 2025-04-16
**基于**: H3C官方press资料

本手册提供了H3C网络设备各功能模块的验证命令和关键字段，所有内容均来自H3C官方文档。

文件结构按照press资料的6大分类组织：IP、LAN、ROUTE、WAN、SEC、SUPPORT

---

## IP (7个模块)

### 7. MAC地址表配置

**验证层次**: 配置验证 → 表项验证 → 流量验证

**资料来源**: `/home/h16540/project/press资料/IP/01-MAC地址表/`

**验证命令**:

**MAC地址表相关**:
- `display mac-address [mac-address [vlan vlan-id] | [ [dynamic | static] [interface interface-type interface-number] | blackhole | multiport ] [vlan vlan-id] [count] | nickname nickname]` - 显示MAC地址表信息
- `display mac-address aging-time` - 显示MAC地址表动态表项的老化时间
- `display mac-address mac-learning [interface interface-type interface-number]` - 显示MAC地址学习功能的开启状态
- `display mac-address mac-move [slot slot-number [cpu cpu-number]]` - 显示设备启动后的MAC地址迁移记录
- `display mac-address statistics` - 显示MAC地址表的统计信息
- `display mac-address hash-conflict-record` - 显示MAC地址Hash冲突记录

**典型验证流程**:

```bash
# 第1层：配置验证
display mac-address aging-time  # 查看MAC地址表老化时间
  # 关键字段：
  # - MAC address aging time: MAC地址表动态表项的老化时间（单位：秒）
  # 来源: MAC地址表命令.md 第271-305行

display mac-address mac-learning  # 查看MAC地址学习状态
  # 关键字段：
  # - Global MAC address learning status: 全局的MAC地址学习状态（Enabled为开启，Disabled为禁止）
  # - Port: 接口名称
  # - Learning Status: 接口的MAC地址学习状态（Enabled为开启，Disabled为禁止）
  # 来源: MAC地址表命令.md 第459-519行

# 第2层：表项验证
display mac-address  # 查看所有MAC地址表项
  # 关键字段：
  # - MAC Address: MAC地址
  # - VLAN ID: MAC地址对应接口所属的VLAN
  # - State: MAC地址表项的状态（Static/Learned/Blackhole/Multiport/OpenFlow/Security）
  # - Port/Nickname: MAC地址对应的接口名称或Nickname
  # - Aging: 老化时间（Y表示该表项会被老化，N表示不会被老化）
  # 来源: MAC地址表命令.md 第134-270行

display mac-address vlan 100  # 查看指定VLAN的MAC地址表项
  # 关键字段：同上
  # 来源: MAC地址表命令.md 第134-270行

display mac-address interface HundredGigE 1/0/1  # 查看指定接口的MAC地址表项
  # 关键字段：同上
  # 来源: MAC地址表命令.md 第134-270行

display mac-address statistics  # 查看MAC地址表统计信息
  # 关键字段：
  # - Dynamic Unicast Address (Learned) Count: 报文触发添加的动态单播MAC地址统计
  # - Static Unicast Address (User-defined) Count: 用户添加的静态单播MAC地址统计
  # - Static Unicast Address (System-defined) Count: 系统添加的静态单播MAC地址统计
  # - Total Unicast MAC Addresses In Use: 单播MAC地址统计
  # - Total Unicast MAC Addresses Available: 单播MAC地址规格
  # - Multicast and Multiport MAC Address Count: 组播和多端口单播MAC地址统计
  # - Total Multicast and Multiport MAC Addresses Available: 组播和多端口单播MAC地址规格
  # 来源: MAC地址表命令.md 第645-724行

display mac-address mac-move  # 查看MAC地址迁移记录
  # 关键字段：
  # - MAC address: MAC地址
  # - VLAN: MAC地址对应接口所属的VLAN
  # - Current port: MAC地址迁移新接口
  # - Source port: MAC地址迁移源接口
  # - Last time: 发生MAC地址迁移的最近一次时间
  # - Times: MAC地址发生迁移的次数
  # 来源: MAC地址表命令.md 第520-644行

display mac-address hash-conflict-record  # 查看MAC地址Hash冲突记录
  # 关键字段：
  # - MAC address: MAC地址
  # - VLAN ID: VLAN标识
  # - Hash conflict count: MAC地址Hash冲突记录功能开启后，同一MAC地址及其对应的VLAN出现Hash冲突的次数
  # - Timestamp: 最近一次发生MAC地址Hash冲突的时间
  # 来源: MAC地址表命令.md 第353-458行

# 第4层：流量验证
# 使用测试仪发送流量，验证MAC地址学习功能
# 步骤1：从测试仪发送流量到DUT
#   期望：DUT学习到源MAC地址
# 步骤2：验证MAC地址表
#   期望：display mac-address显示学习到的MAC地址
```

### 13. DHCP配置

**验证层次**: 配置验证 → 地址分配验证 → 统计验证 → 流量验证

**资料来源**: `/home/h16540/project/press资料/IP/03-DHCP/`

**验证命令**:

**DHCP服务器相关**:
- `display dhcp server pool [pool-name | all | vpn-instance vpn-instance-name] [subnet-alloc]` - 显示DHCP地址池信息
- `display dhcp server ip-in-use [ [dp-address ip-address | ip ip-address | subnet network-address mask-length | vxlan vxlan-id] [vpn-instance vpn-instance-name] | pool pool-name]` - 显示DHCP服务器地址绑定信息
- `display dhcp server expired [ [dp-address ip-address | ip ip-address] [vpn-instance vpn-instance-name] | pool pool-name]` - 显示租约过期的IP地址信息
- `display dhcp server conflict [ [dp-address ip-address | ip ip-address] [vpn-instance vpn-instance-name] | pool pool-name]` - 显示DHCP服务器的IP地址冲突信息
- `display dhcp server free-ip [ [dp-address ip-address | ip ip-address] [vpn-instance vpn-instance-name] | pool pool-name]` - 显示DHCP地址池中可用IP地址信息
- `display dhcp server statistics [pool pool-name | vpn-instance vpn-instance-name]` - 显示DHCP服务器的统计信息
- `display dhcp server database` - 显示DHCP服务器数据库相关信息

**DHCP中继相关**:
- `display dhcp relay information [interface interface-type interface-number]` - 显示DHCP中继上所配置的服务器地址信息
- `display dhcp relay client-information [interface interface-type interface-number]` - 显示DHCP中继的用户地址表项信息
- `display dhcp relay server-address [interface interface-type interface-number]` - 显示DHCP中继上配置的DHCP服务器地址
- `display dhcp relay statistics [interface interface-type interface-number]` - 显示DHCP中继的统计信息
- `display dhcp relay check mac-address` - 显示DHCP中继的MAC地址检查功能配置信息
- `display dhcp relay m-lag-status` - 显示DHCP中继的M-LAG状态信息

**DHCP客户端相关**:
- `display dhcp client [interface interface-type interface-number] [verbose]` - 显示DHCP客户端相关信息
- `display bootp client [interface interface-type interface-number]` - 显示BOOTP客户端相关信息

**DHCP公共命令**:
- `display dhcp flood-protection [mac-address mac-address [interface interface-type interface-number | vsi vsi-name] | state {check | restrain} [verbose] | statistics | verbose]` - 显示DHCP报文攻击防御功能的相关信息

**典型验证流程**:

```bash
# 第1层：配置验证
display dhcp server pool  # 查看DHCP地址池配置
  # 关键字段：
  # - Pool name: 地址池名称
  # - Network: 地址池的网络地址和掩码
  # - Gateway-list: 网关地址列表
  # - DNS-list: DNS服务器地址列表
  # - expired: 租约过期时间（天/小时/分钟/秒）
  # 来源: DHCP命令.md 第3693-4008行

display dhcp flood-protection  # 查看DHCP攻击防御配置
  # 关键字段：
  # - MAC address: DHCP客户端的MAC地址
  # - Interface: 接口名称
  # - State check: 状态检查信息
  # - State restrain: 状态抑制信息
  # 来源: DHCP命令.md 第871-3157行

# 第2层：地址分配验证
display dhcp server ip-in-use  # 查看DHCP地址绑定信息
  # 关键字段：
  # - IP address: 分配的IP地址
  # - MAC address: 客户端MAC地址
  # - Lease: 租约剩余时间（秒）
  # - Type: 绑定类型（Static/Manual/Auto/Bootp）
  # - Pool: 地址池名称
  # - VPN instance: VPN实例名称
  # 来源: DHCP命令.md 第3550-3692行

display dhcp server pool pool0  # 查看指定地址池的详细信息
  # 关键字段：
  # - Pool name: 地址池名称
  # - Network: 网络地址和掩码
  # - address range: 可动态分配的地址范围
  # - forbidden-ip: 禁止分配的IP地址
  # 来源: DHCP命令.md 第3693-4008行

display dhcp server expired  # 查看过期的IP地址
  # 关键字段：
  # - IP address: 过期的IP地址
  # - MAC address: 客户端MAC地址
  # - Lease expire time: 租约过期时间
  # 来源: DHCP命令.md 第3296-3464行

display dhcp server conflict  # 查看IP地址冲突信息
  # 关键字段：
  # - IP address: 冲突的IP地址
  # - Detection time: 检测到冲突的时间
  # 来源: DHCP命令.md 第3158-3231行

# 第3层：统计验证
display dhcp server statistics  # 查看DHCP服务器统计信息
  # 关键字段：
  # - Total address pools: 地址池总数
  # - Binding count: 绑定地址总数
  # - Expired count: 过期地址数
  # - Conflict count: 冲突地址数
  # - Offer count: DHCP Offer报文发送数
  # - Ack count: DHCP ACK报文发送数
  # - NAK count: DHCP NAK报文发送数
  # 来源: DHCP命令.md 第4009-7727行

display dhcp relay statistics  # 查看DHCP中继统计信息
  # 关键字段：
  # - Interface: 接口名称
  # - Received packets: 接收的报文总数
  # - Relayed packets: 中继转发的报文数
  # - Discarded packets: 丢弃的报文数
  # 来源: DHCP命令.md 第8342-9120行

# 第3层：流量验证（使用测试仪）
# 使用测试仪模拟DHCP客户端，验证DHCP服务器功能
# 步骤1：测试仪发送DHCP Discover报文
#   期望：收到DHCP Offer报文，包含IP地址租约提供
# 步骤2：测试仪发送DHCP Request报文
#   期望：收到DHCP ACK报文，确认IP地址分配
# 步骤3：验证IP地址分配成功
#   命令：display dhcp server ip-in-use
#   期望：显示测试仪获得的IP地址绑定信息
```
### 6. NQA配置

**验证层次**: 配置验证 → 测试结果验证 → 统计验证 → 历史记录验证

**资料来源**: `/home/h16540/project/press资料/IP/03-NQA/`

**验证命令**:

**NQA测试组配置相关**:
- `display nqa schedule [ admin-name operation-tag ]` - 显示NQA测试组调度信息
- `display current-configuration | include nqa` - 显示NQA相关配置

**NQA测试结果相关**:
- `display nqa result [ admin-name operation-tag ]` - 显示最近一次NQA测试结果
- `display nqa statistics [ admin-name operation-tag ]` - 显示NQA测试统计信息
- `display nqa reaction counters [ admin-name operation-tag [ item-number ] ]` - 显示阈值告警监测结果

**NQA历史记录相关**:
- `display nqa history [ admin-name operation-tag ]` - 显示NQA测试历史记录

**典型验证流程**:

```bash
# 第1层：配置验证
display nqa schedule admin test  # 查看NQA测试组调度配置
  # 关键字段：
  # - Admin Name: NQA测试组的管理员名称
  # - Operation Tag: 测试操作的标签
  # - Test Type: 测试类型（ICMP-echo/TCP/DNS/DHCP等）
  # - Destination: 目的地址/端口
  # - Status: 测试组状态（active/inactive）
  # 来源: NQA配置.md 第5244-5263行

# 第2层：测试结果验证
display nqa result admin test  # 查看最近一次NQA测试结果
  # 关键字段：
  # - Send operation times: 发送探测次数
  # - Receive response times: 接收响应次数
  # - Min/Max/Average round trip time: 最小/最大/平均往返时间
  # - Packet loss ratio: 丢包率（%）
  # - Failures due to timeout: 超时失败次数
  # - Last succeeded probe time: 最后一次成功的探测时间
  # 来源: NQA命令.md 第1682-2357行

# 第3层：统计验证
display nqa statistics admin test  # 查看NQA测试统计信息
  # 关键字段：
  # - NO.: 统计周期编号
  # - Start time: 统计开始时间
  # - Life time: 统计持续时间
  # - Send operation times: 发送探测次数
  # - Min/Max/Average round trip time: 最小/最大/平均往返时间
  # - Packet loss ratio: 丢包率（%）
  # - Square-Sum of round trip time: 往返时间平方和
  # 来源: NQA命令.md 第2358-3136行

display nqa reaction counters admin test  # 查看阈值告警监测结果
  # 关键字段：
  # - Index: 阈值告警组编号
  # - Checked Element: 监测对象
  # - Threshold Type: 阈值类型
  # - Checked Num: 监测次数
  # - Over-threshold Num: 超过阈值的次数
  # 来源: NQA命令.md 第1568-1681行

# 第4层：历史记录验证
display nqa history admin test  # 查看NQA测试历史记录
  # 关键字段：
  # - Index: 历史记录索引
  # - Response: 响应时间（毫秒）
  # - Hop IP: 跳数IP地址（tracert类型）
  # - TTL: TTL值（tracert类型）
  # - Status: 测试状态（Succeeded/Failed）
  # - Time: 测试时间
  # 来源: NQA命令.md 第1442-1567行

# ⚠️ 重要：NQA不需要外部测试仪！
# NQA（Network Quality Analyzer）是H3C设备内置的网络质量分析工具
# 使用NQA Client主动发送探测报文，验证网络质量和可达性
# 验证方法示例：
#   system-view
#   nqa entry admin test
#   type icmp-echo
#   destination ip 10.2.2.2
#   probe count 10
#   probe timeout 500
#   frequency 5000
#   quit
#   nqa schedule admin test start-time now lifetime forever
#   display nqa result admin test  # 验证测试结果
```

### 8. Portal配置

**验证层次**: 配置验证 → 用户状态验证 → 统计验证 → 流量验证

**资料来源**: `/home/h16540/project/press资料/IP/04-Portal/`

**验证命令**:

**Portal用户和认证相关**:
- `display portal {ap ap-name [radio radio-id] | interface interface-type interface-number}` - 显示Portal配置信息和Portal运行状态信息
- `display portal auth-error-record [interface interface-type interface-number]` - 显示Portal认证错误记录
- `display portal auth-fail-record [interface interface-type interface-number]` - 显示Portal认证失败记录
- `display portal logout-record [interface interface-type interface-number]` - 显示Portal用户下线记录
- `display portal local-binding mac-address mac-address` - 显示本地Portal用户的MAC地址绑定信息

**Portal MAC触发认证相关**:
- `display portal mac-trigger user [interface interface-type interface-number]` - 显示MAC触发认证的Portal用户信息
- `display portal mac-trigger-server [interface interface-type interface-number]` - 显示接口下MAC触发认证服务器配置信息

**Portal报文统计相关**:
- `display portal packet statistics [interface interface-type interface-number]` - 显示Portal报文统计信息
- `display portal captive-bypass statistics [interface interface-type interface-number]` -显示Portal免认证绕行统计信息
- `display portal permit-rule statistics [interface interface-type interface-number]` - 显示Portal允许规则统计信息

**Portal扩展认证服务器相关**:
- `display portal extend-auth-server [interface interface-type interface-number]` - 显示Portal扩展认证服务器配置信息

**Portal其他命令**:
- `display portal critical-microsegment user [interface interface-type interface-number]` - 显示关键微隔离用户信息
- `display portal dns free-rule-host [interface interface-type interface-number]` - 显示DNS免费规则主机信息
- `display portal dns redirect-rule-host [interface interface-type interface-number]` - 显示DNS重定向规则主机信息
- `display portal roaming-center statistics packet [ap ap-name]` - 显示Portal漫游中心报文统计信息

**典型验证流程**:

```bash
# 第1层：配置验证
display portal interface gigabitethernet 1/0/1  # 查看接口Portal配置信息
  # 关键字段：
  # - Portal status: Portal认证状态（Enabled/Disabled）
  # - Portal authentication method: Portal认证方式（Layer2/Layer3）
  # - Portal Web server: Portal Web服务器名称及状态
  # - Authentication domain: 认证域
  # - Pre-auth domain: 认证前域
  # - Max portal users: 最大Portal用户数
  # 来源: Portal命令.md 第1736-2620行

# 第2层：用户状态验证
display portal mac-trigger user  # 查看MAC触发认证用户信息
  # 关键字段：
  # - MAC address: 用户MAC地址
  # - Interface: 接口名称
  # - VLAN: VLAN ID
  # - State: 用户状态（Online/Offline）
  # - Auth time: 认证时间
  # 来源: Portal命令.md 第4272-4431行

display portal auth-error-record  # 查看Portal认证错误记录
  # 关键字段：
  # - User name: 用户名
  # - MAC address: MAC地址
  # - IP address: IP地址
  # - Interface: 接口名称
  # - Error code: 错误码
  # - Error message: 错误信息
  # - Time: 发生时间
  # 来源: Portal命令.md 第2621-3013行

# 第3层：统计验证
display portal packet statistics  # 查看Portal报文统计信息
  # 关键字段：
  # - Sent packets: 发送的报文总数
  # - Received packets: 接收的报文总数
  # - Sent dropped: 发送丢弃的报文数
  # - Received dropped: 接收丢弃的报文数
  # - Sent unknown: 发送的未知协议报文数
  # 来源: Portal命令.md 第4646-5006行

# 第4层：流量验证
# 使用测试仪模拟Portal认证流程
# 步骤1：测试仪模拟Portal认证请求
#   期望：Portal认证请求发送成功
# 步骤2：验证Portal用户状态
#   期望：display portal user显示用户Online状态
```
### 3. IPsec配置

**验证层次**: 配置验证 → 策略验证 → 隧道验证 → SA验证 → 流量验证

**资料来源**: `/home/h16540/project/press资料/IP/06-IPsec/`

**验证命令**:

**IPsec策略相关**:
- `display ipsec [ { ipsec-policy | ipv6-policy } policy-name [ ] ]` - 显示IPsec策略信息
- `display ipsec { ipsec-policy | ipv6-policy }` - 显示所有IPsec策略

**IPsec提案相关**:
- `display ipsec { transform-set | ipv6-transform-set } [ transform-set-name ]` - 显示IPsec提案信息

**IPsec SA相关**:
- `display ipsec sa [ { ipsec-policy | ipv6-policy } policy-name [ ] ]` - 显示IPsec SA信息
- `display ipsec sa brief` - 显示IPsec SA简要信息
- `display ipsec ipv6 sa brief` - 显示IPv6 IPsec SA简要信息

**IPsec隧道相关**:
- `display ipsec tunnel [ [ tunnel-id ] | [ brief ] ]` - 显示IPsec隧道信息
- `display ipsec tunnel-policy tunnel-policy-name` - 显示IPsec隧道策略

**典型验证流程**:

```bash
# 第1层：配置验证
display ipsec ipsec-policy  # 查看所有IPsec策略
  # 关键字段：
  # - IPsec policy name: IPsec策略名称
  # - ACL number: 关联的ACL编号
  # - Proposal name: 提案名称
  # 来源: IPsec命令.md

display ipsec transform-set  # 查看IPsec提案
  # 关键字段：
  # - Transform set: 提案名称
  # - Encapsulation mode: 封装模式（Tunnel/Transport）
  # - Transform: 加密和认证算法
  # 来源: IPsec命令.md

# 第2层：SA验证
display ipsec sa  # 查看IPsec SA信息
  # 关键字段：
  # - Policy name: 策略名称
  # - Local address: 本地地址
  # - Remote address: 对端地址
  # - SPI: 安全参数索引
  # - Inbound SPI: 入方向SPI
  # - Outbound SPI: 出方向SPI
  # 来源: IPsec命令.md

display ipsec sa brief  # 查看SA简要信息
  # 关键字段：
  # - Policy name: 策略名称
  # - Local: 本地地址
  # - Remote: 对端地址
  # - State: SA状态
  # 来源: IPsec命令.md

# 第3层：隧道验证
display ipsec tunnel  # 查看IPsec隧道信息
  # 关键字段：
  # - Tunnel ID: 隧道ID
  # - Source: 源地址
  # - Destination: 目的地址
  # - State: 隧道状态（Up/Down）
  # 来源: IPsec命令.md

# 第4层：流量验证
# 使用测试仪发送IPsec加密流量，验证IPsec隧道功能
# 步骤1：从测试仪发送需要IPsec加密的流量
#   期望：发送1000帧需要加密的流量
# 步骤2：在测试仪接收端验证流量解密
#   期望：流量被正确解密，内容与原始流量一致
# 步骤3：验证IPsec隧道封装
#   期望：检查IPsec隧道封装正确，ESP/AH头存在
```

### 4. SSH配置

**验证层次**: 配置验证 → 连接验证 → 会话验证

**资料来源**: `/home/h16540/project/press资料/IP/07-SSH/`

**验证命令**:

**SSH服务相关**:
- `display ssh server status` - 显示SSH服务器状态
- `display ssh server session [ client-ipv4 ipv4-address | client-ipv6 ipv6-address | id session-id ]` - 显示SSH客户端会话信息
- `display ssh user [ username ]` - 显示SSH用户信息

**SSH密钥相关**:
- `display ssh server key [ { dsa | ecdsa | rsa } ]` - 显示SSH服务器密钥信息

**典型验证流程**:

```bash
# 第1层：配置验证
display ssh server status  # 查看SSH服务器状态
  # 关键字段：
  # - SSH server status: SSH服务状态（Enable/Disable）
  # - SSH port: SSH监听端口（默认22）
  # 来源: SSH命令.md

display ssh server key  # 查看SSH服务器密钥
  # 关键字段：
  # - Host key type: 主机密钥类型（RSA/DSA/ECDSA）
  # - Key bits: 密钥位数
  # 来源: SSH命令.md

# 第2层：会话验证
display ssh server session  # 查看SSH会话信息
  # 关键字段：
  # - Session ID: 会话ID
  # - Client IP: 客户端IP地址
  # - Version: SSH版本
  # - State: 会话状态
  # 来源: SSH命令.md

display ssh user  # 查看SSH用户信息
  # 关键字段：
  # - Username: 用户名
  # - Authentication type: 认证类型（password/publickey）
  # - Service type: 服务类型（SFTP/STelnet）
  # 来源: SSH命令.md

# 第3层：连接验证
# 通过SSH客户端连接验证
```

### 5. NetAnalysis配置

**验证层次**: 配置验证 → 流量统计验证 → 分析结果验证

**资料来源**: `/home/h16540/project/press资料/IP/22-NetAnalysis/`

**验证命令**:

**NetAnalysis统计相关**:
- `display netanalysis statistics [ interface interface-type interface-number ]` - 显示NetAnalysis统计信息
- `display netanalysis traffic [ interface interface-type interface-number ]` - 显示NetAnalysis流量信息

**典型验证流程**:

```bash
# 第1层：配置验证
display netanalysis statistics  # 查看NetAnalysis统计信息
  # 关键字段：
  # - Status: NetAnalysis状态
  # - Interface: 接口名称
  # 来源: NetAnalysis命令.md

# 第2层：流量验证
display netanalysis traffic  # 查看NetAnalysis流量信息
  # 关键字段：
  # - Interface: 接口名称
  # - Input packets: 输入包数
  # - Output packets: 输出包数
  # 来源: NetAnalysis命令.md
```

## LAN (9个模块)

### 38. AAA配置

**验证层次**: 配置验证 → 用户状态验证 → 认证统计验证 → 流量验证

**资料来源**: `/home/h16540/project/press资料/LAN/01-AAA/`

**验证命令**:

**AAA用户相关**:
- `display local-user [user-name [class {guest | manager | operator}] | domain domain-name | service-type {ftp | http | https | ike | lan-access | netconf | portal | ppp | ssh | telnet | terminal}]` - 显示本地用户配置信息和在线用户信息
- `display local-user access-count` - 显示当前接入用户数统计信息
- `display user-group [group-name]` - 显示用户组配置信息
- `display max-user history` - 显示最大历史用户数信息

**AAA域相关**:
- `display domain [domain-name]` - 显示所有域或指定域的配置信息

**AAA认证授权相关**:
- `display aaa author-profile [profile-name]` - 显示授权规则模板配置信息
- `display aaa authorization-cache [user-name]` - 显示授权缓存信息

**AAA RADIUS相关**:
- `display radius scheme [scheme-name]` - 显示RADIUS方案配置信息
- `display radius statistics [scheme scheme-name]` - 显示RADIUS协议相关统计信息
- `display radius server-load statistics [scheme scheme-name]` - 显示RADIUS服务器负载统计信息
- `display stop-accounting-buffer [radius-scheme scheme-name]` - 显示RADIUS停止计费缓冲信息

**AAA HWTACACS相关**:
- `display hwtacacs scheme [scheme-name]` - 显示HWTACACS方案配置信息

**AAA在线/离线记录相关**:
- `display aaa online-fail-record [domain domain-name | user user-name]` - 显示用户上线失败记录
- `display aaa offline-record [domain domain-name | user user-name]` - 显示用户下线记录
- `display aaa abnormal-offline-record [domain domain-name | user user-name]` - 显示用户异常下线记录
- `display aaa normal-offline-record [domain domain-name | user user-name]` - 显示用户正常下线记录

**AAA其他命令**:
- `display mubm record [user user-name]` - 显示多用户绑定多用户记录信息
- `display local-guest waiting-approval` - 显示本地待审批用户信息

**典型验证流程**:

```bash
# 第1层：配置验证
display domain  # 查看AAA域配置
  # 关键字段：
  # - Domain: 域名称
  # - State: 域状态（Active/Block）
  # - Authentication scheme: 认证方案
  # - Authorization scheme: 授权方案
  # - Accounting scheme: 计费方案
  # 来源: AAA命令.md 第7523-8029行

display radius scheme  # 查看RADIUS方案配置
  # 关键字段：
  # - Scheme name: RADIUS方案名称
  # - Primary authentication server: 主认证服务器IP地址
  # - Primary accounting server: 主计费服务器IP地址
  # - Shared key: 共享密钥
  # - VPN instance: VPN实例名称
  # 来源: AAA命令.md 第15848-16385行

# 第2层：用户状态验证
display local-user  # 查看本地用户信息
  # 关键字段：
  # - User name: 用户名
  # - State: 用户状态（Active/Block）
  # - Service type: 业务类型
  # - Access limit: 最大接入用户数
  # - Current online user: 当前在线用户数
  # 来源: AAA命令.md 第10469-10937行

display local-user access-count  # 查看当前接入用户数统计
  # 关键字段：
  # - Total users: 总用户数
  # - Current online users: 当前在线用户数
  # 来源: AAA命令.md 第10938-11050行

# 第3层：认证统计验证
display radius statistics  # 查看RADIUS统计信息
  # 关键字段：
  # - Authentication requests: 认证请求数
  # - Authentication responses: 认证响应数
  # - Authentication success: 认证成功数
  # - Authentication failure: 认证失败数
  # - Accounting requests: 计费请求数
  # - Accounting responses: 计费响应数
  # 来源: AAA命令.md 第16477-16586行

display aaa online-fail-record  # 查看用户上线失败记录
  # 关键字段：
  # - User name: 用户名
  # - Domain: 域名称
  # - Failure reason: 失败原因
  # - Time: 失败时间
  # 来源: AAA命令.md 第7176-7522行

# 第4层：流量验证
# 使用测试仪发送流量，验证AAA认证功能
# 步骤1：测试仪模拟AAA认证请求
#   期望：AAA认证成功
# 步骤2：验证用户状态
#   期望：display aaa user显示用户Online状态

```
### 5. NAT配置

**验证层次**: 配置验证 → 会话验证 → 统计验证 → 流量验证

**资料来源**: `/home/h16540/project/press资料/LAN/01-NAT/`

**验证命令**:

**NAT会话相关**:
- `display nat session [ipv4-pool ipv4-pool-name | vpn-instance vpn-instance-name]` - 显示NAT会话信息
- `display nat statistics` - 显示NAT统计信息

**NAT地址池相关**:
- `display nat address-group [group-id]` - 显示NAT地址组信息

**NAT outbound相关**:
- `display nat outbound [interface interface-type interface-number]` - 显示NAT outbound配置信息
- `display nat outbound port-block-group [group-id]` - 显示NAT端口块组信息

**NAT server相关**:
- `display nat server [ipv4-pool ipv4-pool-name]` - 显示NAT内部服务器信息

**NAT其他命令**:
- `display nat all` - 显示所有NAT配置信息
- `display nat dns-map` - 显示NAT DNS mapping信息
- `display nat eim` - 显示NAT EIM信息
- `display nat inbound [interface interface-type interface-number]` - 显示NAT inbound配置信息
- `display nat no-pat` - 显示NAT no-pat配置信息
- `display nat port-block [ipv4-pool ipv4-pool-name]` - 显示NAT端口块信息
- `display nat log` - 显示NAT日志信息

**典型验证流程**:

```bash
# 第1层：配置验证
display nat all  # 查看所有NAT配置
  # 关键字段：
  # - NAT outbound information: NAT outbound配置信息
  # - NAT server information: NAT server配置信息
  # - NAT address group information: 地址组信息
  # 来源: NAT命令.md 第403-1277行

# 第2层：会话验证
display nat session  # 查看NAT会话信息
  # 关键字段：
  # - Source address: 源地址
  # - Source port: 源端口
  # - Destination address: 目的地址
  # - Destination port: 目的端口
  # - VPN instance: VPN实例
  # - Protocol: 协议类型
  # - State: 会话状态
  # 来源: NAT命令.md 第1404-1646行

# 第3层：统计验证
display nat statistics  # 查看NAT统计信息
  # 关键字段：
  # - Total sessions: 总会话数
  # - Active sessions: 活动会话数
  # - Created sessions: 已创建会话数
  # - Destroyed sessions: 已销毁会话数
  # 来源: NAT命令.md 第1647-2298行

# 第3层：流量验证（触发会话）
# 使用测试仪发送流量触发NAT会话建立
# 步骤1：从测试仪发送流量到NAT全局地址
#   期望：触发NAT会话建立
# 步骤2：检查NAT会话表
#   期望：display nat session显示新建立的会话

```
### 39. 802.1X配置

**验证层次**: 配置验证 → 会话验证 → 统计验证 → 流量验证

**资料来源**: `/home/h16540/project/press资料/LAN/02-802.1X/`

**验证命令**:

**802.1X配置和状态相关**:
- `display dot1x [sessions | statistics] [ap ap-name [radio radio-id] | interface interface-type interface-number]` - 显示802.1X的相关信息
- `display dot1x connection [interface interface-type interface-number]` - 显示802.1X的连接信息

**802.1X用户相关**:
- `display dot1x mac-address mac-address [interface interface-type interface-number]` - 显示指定MAC地址的802.1X用户信息
- `display dot1x unicast-trigger quiet-mac [interface interface-type interface-number]` - 显示802.1X单播触发静默MAC地址信息

**典型验证流程**:

```bash
# 第1层：配置验证
display dot1x  # 查看802.1X全局配置信息
  # 关键字段：
  # - 802.1X authentication: 802.1X认证状态（Enabled/Disabled）
  # - EAP authentication: EAP认证状态
  # - Max-tx period: 最大请求发送周期（秒）
  # - Handshake period: 握手周期（秒）
  # - Reauth period: 重新认证周期（秒）
  # 来源: 802.1X命令.md 第209-763行

# 第2层：会话验证
display dot1x sessions  # 查看802.1X会话连接信息
  # 关键字段：
  # - User name: 用户名
  # - MAC address: MAC地址
  # - Interface: 接口名称
  # - Auth state: 认证状态
  # - Auth method: 认证方式（EAP/CHAP/PAP）
  # 来源: 802.1X命令.md 第209-763行

display dot1x connection  # 查看802.1X连接详细信息
  # 关键字段：
  # - Username: 用户名
  # - MAC address: MAC地址
  # - Port: 接口名称
  # - Authentication state: 认证状态
  # - VLAN: VLAN ID
  # 来源: 802.1X命令.md 第764-1519行

# 第3层：统计验证
display dot1x statistics  # 查看802.1X统计信息
  # 关键字段：
  # - Total users: 总用户数
  # - Auth success users: 认证成功用户数
  # - Auth fail users: 认证失败用户数
  # - Online users: 在线用户数
  # 来源: 802.1X命令.md 第209-763行

# 第5层：流量验证
# 使用测试仪发送802.1X认证流量，验证802.1X功能
# 步骤1：从测试仪发送802.1X认证报文
#   期望：发送EAPOL-Start报文
# 步骤2：验证认证成功
#   期望：display dot1x sessions显示认证成功

```
### 45. 以太网链路聚合配置

**验证层次**: 配置验证 → 成员端口验证 → 负载分担验证 → 流量验证

**资料来源**: `/home/h16540/project/press资料/LAN/02-以太网链路聚合/`

**验证命令**:

**链路聚合配置相关**:
- `display link-aggregation summary` - 显示所有聚合组的简要信息
- `display link-aggregation verbose [channel-id]` - 显示聚合组的详细信息
- `display link-aggregation member-port [channel-id]` - 显示聚合组中成员端口的信息
- `display link-aggregation load-sharing mode` - 显示聚合链路的负载分担模式
- `display link-aggregation load-sharing path` - 显示聚合链路的负载分担路径
- `display link-aggregation capability` - 显示设备链路聚合的能力
- `display link-aggregation troubleshooting [channel-id]` - 显示链路聚合的故障诊断信息

**LACP相关**:
- `display lacp system-id` - 显示LACP的系统ID

**接口相关**:
- `display interface [interface-type interface-number]` - 显示接口信息

**典型验证流程**:

```bash
# 第1层：配置验证
display link-aggregation summary  # 查看所有聚合组简要信息
  # 关键字段：
  # - Aggregate Interface: 聚合接口名称
  # - Loadsharing Type: 负载分担类型
  # - Selected Ports: 选中端口数
  # - Unselected Ports: 未选中端口数
  # 来源: 以太网链路聚合命令.md 第1288-1386行

display link-aggregation verbose  # 查看聚合组详细信息
  # 关键字段：
  # - Aggregate Interface: 聚合接口名称
  # - System ID: 系统ID（优先级+MAC地址）
  # - Local: 本端信息
  # - Remote: 对端信息
  # - Member ports: 成员端口信息
  # 来源: 以太网链路聚合命令.md 第1669行开始

# 第2层：成员端口验证
display link-aggregation member-port  # 查看成员端口信息
  # 关键字段：
  # - Aggregate Interface: 聚合接口
  # - Member Port: 成员端口名称
  # - Port State: 端口状态（Selected/Unselected）
  # - Port Status: 端口状态
  # 来源: 以太网链路聚合命令.md 第1134-1287行

# 第3层：负载分担验证
display link-aggregation load-sharing mode  # 查看负载分担模式
  # 关键字段：
  # - Loadsharing mode: 负载分担模式
  # - Loadsharing type: 负载分担类型（src-dst-ip/src-dst-mac等）
  # 来源: 以太网链路聚合命令.md 第733-950行

display lacp system-id  # 查看LACP系统ID
  # 关键字段：
  # - System ID: 系统ID（包含优先级和系统MAC地址）
  # 来源: 以太网链路聚合命令.md 第606-655行

# 第4层：流量验证
# 使用测试仪发送流量，验证链路聚合功能
# 步骤1：从测试仪发送流量到聚合组
#   期望：流量均匀分布到成员端口
# 步骤2：验证成员端口统计
#   期望：各成员端口负载均衡

```
### 44. M-LAG配置

**验证层次**: 配置验证 → 状态验证 → 一致性验证 → 流量验证

**资料来源**: `/home/h16540/project/press资料/LAN/03-M-LAG/`

**验证命令**:

**M-LAG配置和状态相关**:
- `display m-lag summary` - 显示M-LAG的概要信息
- `display m-lag verbose` - 显示M-LAG的详细信息
- `display m-lag system` - 显示M-LAG系统信息
- `display m-lag role` - 显示M-LAG设备的角色信息
- `display m-lag keepalive` - 显示M-LAG keepalive连接信息
- `display m-lag mad verbose` - 显示M-LAG MAD的详细信息
- `display m-lag uplink-port information` - 显示M-LAG上行口信息
- `display m-lag virtual-ip` - 显示M-LAG虚拟IP地址信息

**M-LAG一致性相关**:
- `display m-lag consistency` - 显示M-LAG配置一致性信息
- `display m-lag consistency-check status` - 显示M-LAG一致性检查状态信息

**M-LAG其他命令**:
- `display m-lag drcp statistics` - 显示M-LAG DRCP统计信息
- `display m-lag troubleshooting` - 显示M-LAG故障诊断信息

**典型验证流程**:

```bash
# 第1层：配置验证
display m-lag summary  # 查看M-LAG概要信息
  # 关键字段：
  # - M-LAG system ID: M-LAG系统ID
  # - M-LAG role: M-LAG角色（Master/Slave/None）
  # - M-LAG state: M-LAG状态
  # - Keepalive status: Keepalive连接状态
  # - DRCP status: DRCP状态
  # 来源: M-LAG命令.md 第1662-1781行

display m-lag system  # 查看M-LAG系统信息
  # 关键字段：
  # - M-LAG system ID: M-LAG系统ID
  # - M-LAG system priority: M-LAG系统优先级
  # - Peer M-LAG system ID: 对端M-LAG系统ID
  # - Source IP: 源IP地址
  # - Destination IP: 目的IP地址
  # 来源: M-LAG命令.md 第1782-1922行

# 第2层：状态验证
display m-lag role  # 查看M-LAG角色信息
  # 关键字段：
  # - M-LAG role: M-LAG角色
  # - M-LAG system priority: M-LAG系统优先级
  # - Running status: 运行状态
  # 来源: M-LAG命令.md 第1487-1661行

display m-lag keepalive  # 查看M-LAG keepalive信息
  # 关键字段：
  # - Keepalive state: Keepalive状态
  # - Keepalive source IP: Keepalive源IP
  # - Keepalive destination IP: Keepalive目的IP
  # - Keepalive packet statistics: Keepalive报文统计
  # 来源: M-LAG命令.md 第1149-1322行

# 第3层：一致性验证
display m-lag consistency  # 查看M-LAG配置一致性
  # 关键字段：
  # - Configuration item: 配置项
  # - Local configuration: 本端配置
  # - Peer configuration: 对端配置
  # - Consistency status: 一致性状态
  # 来源: M-LAG命令.md 第152-870行

display m-lag drcp statistics  # 查看DRCP统计信息
  # 关键字段：
  # - DRCP sent packets: DRCP发送报文数
  # - DRCP received packets: DRCP接收报文数
  # - DRCP error packets: DRCP错误报文数
  # 来源: M-LAG命令.md 第1009-1148行

# 第4层：流量验证
# 使用测试仪发送流量，验证M-LAG功能
# 步骤1：从测试仪发送流量到M-LAG组
#   期望：流量正常转发
# 步骤2：模拟链路故障
#   期望：流量快速切换到备用链路

```
### 40. MAC地址认证配置

**验证层次**: 配置验证 → 用户状态验证 → 统计验证 → 流量验证

**资料来源**: `/home/h16540/project/press资料/LAN/03-MAC地址认证/`

**验证命令**:

**MAC认证配置和状态相关**:
- `display mac-authentication [interface interface-type interface-number]` - 显示MAC地址认证的配置信息和运行状态信息
- `display mac-authentication connection [interface interface-type interface-number]` - 显示MAC地址认证的连接信息
- `display mac-authentication mac-address mac-address [interface interface-type interface-number]` - 显示指定MAC地址的MAC地址认证用户信息
- `display mac-authentication user-recovery-profile [profile-name]` - 显示MAC地址认证用户恢复配置文件信息

**典型验证流程**:

```bash
# 第1层：配置验证
display mac-authentication  # 查看MAC地址认证全局配置
  # 关键字段：
  # - MAC address authentication status: MAC地址认证状态（Enabled/Disabled）
  # - Auth period: 认证周期（秒）
  # - Offline detect period: 离线检测周期（秒）
  # - Quiet period: 静默周期（秒）
  # 来源: MAC地址认证命令.md 第174-619行

# 第2层：用户状态验证
display mac-authentication connection  # 查看MAC地址认证连接信息
  # 关键字段：
  # - MAC address: MAC地址
  # - Interface: 接口名称
  # - Auth state: 认证状态
  # - Auth time: 认证时间
  # - VLAN: VLAN ID
  # 来源: MAC地址认证命令.md 第620-1360行

display mac-authentication mac-address  # 查看指定MAC地址用户信息
  # 关键字段：
  # - MAC address: MAC地址
  # - Interface: 接口名称
  # - Auth state: 认证状态
  # - Online duration: 在线时长
  # 来源: MAC地址认证命令.md 第1361-1508行

# 第3层：统计验证
display mac-authentication statistics  # 查看MAC地址认证统计信息
  # 关键字段：
  # - Total users: 总用户数
  # - Online users: 在线用户数
  # - Auth success: 认证成功次数
  # - Auth fail: 认证失败次数
  # 来源: MAC地址认证命令.md

# 第4层：流量验证
# 使用测试仪发送流量，验证MAC地址认证功能
# 步骤1：测试仪发送未认证MAC地址的流量
#   期望：触发MAC地址认证
# 步骤2：验证MAC地址认证用户状态
#   期望：display mac-authentication interface显示认证成功

```
### 41. Web认证配置

**验证层次**: 配置验证 → 用户状态验证 → 服务器验证 → 流量验证

**资料来源**: `/home/h16540/project/press资料/LAN/05-Web认证/`

**验证命令**:

**Web认证配置和状态相关**:
- `display web-auth [interface interface-type interface-number]` - 显示接口上Web认证的配置信息和运行状态信息
- `display web-auth user [interface interface-type interface-number]` - 显示Web认证的用户信息

**Web认证服务器相关**:
- `display web-auth server [interface interface-type interface-number]` - 显示Web认证服务器配置信息

**Web认证免费IP相关**:
- `display web-auth free-ip` - 显示Web认证免费IP地址信息

**典型验证流程**:

```bash
# 第1层：配置验证
display web-auth  # 查看Web认证全局配置信息
  # 关键字段：
  # - HTTP proxy port numbers: HTTP代理端口号
  # - HTTPS proxy port numbers: HTTPS代理端口号
  # - Total online web-auth users: 在线Web认证用户总数
  # 来源: Web认证命令.md 第91-306行

display web-auth interface gigabitethernet 1/0/1  # 查看指定接口Web认证配置
  # 关键字段：
  # - Port role: 端口角色（Authenticator）
  # - Web-auth domain: Web认证域
  # - Auth-Fail VLAN: 认证失败VLAN
  # - Max online users: 最大在线用户数
  # - Web-auth enable: Web认证使能状态
  # - Host mode: 主机模式（Single-VLAN/Multiple-VLAN）
  # 来源: Web认证命令.md 第91-306行

# 第2层：用户状态验证
display web-auth user  # 查看Web认证用户信息
  # 关键字段：
  # - User index: 用户索引
  # - MAC address: MAC地址
  # - IP address: IP地址
  # - Interface: 接口名称
  # - VLAN: VLAN ID
  # - State: 用户状态（Online/Offline）
  # - Auth time: 认证时间
  # 来源: Web认证命令.md 第523行开始

# 第3层：服务器验证
display web-auth server  # 查看Web认证服务器配置
  # 关键字段：
  # - Primary Web server: 主Web服务器
  # - Secondary Web server: 备用Web服务器
  # - Server IP: 服务器IP地址
  # - Server port: 服务器端口号
  # 来源: Web认证命令.md 第346-522行

# 第4层：流量验证
# 使用测试仪发送流量，验证Web认证功能
# 步骤1：测试仪发送HTTP请求触发Web认证
#   期望：HTTP请求被重定向到Web认证页面
# 步骤2：验证Web认证用户状态
#   期望：display web-auth user显示认证成功
```
### 43. 端口安全配置

**验证层次**: 配置验证 → 用户状态验证 → MAC地址验证 → 流量验证

**资料来源**: `/home/h16540/project/press资料/LAN/07-端口安全/`

**验证命令**:

**端口安全配置和状态相关**:
- `display port-security [interface interface-type interface-number]` - 显示端口安全的配置信息、运行情况和统计信息
- `display port-security statistics [interface interface-type interface-number]` - 显示端口安全的统计信息

**端口安全用户相关**:
- `display port-security access-user [interface interface-type interface-number]` - 显示端口安全的接入用户信息
- `display port-security static-user [interface interface-type interface-number]` -显示端口安全的静态用户信息
- `display port-security static-user connection [interface interface-type interface-number]` - 显示端口安全的静态用户连接信息

**端口安全MAC地址相关**:
- `display port-security mac-address security [interface interface-type interface-number]` - 显示端口安全的Security MAC地址信息
- `display port-security mac-address block [interface interface-type interface-number]` - 显示端口安全的Block MAC地址信息
- `display port-security mac-address m-lag sync-from-peer [interface interface-type interface-number]` - 显示端口安全从对端同步的MAC地址信息
- `display port-security mac-address m-lag sync-to-peer [interface interface-type interface-number]` - 显示端口安全向对端同步的MAC地址信息

**典型验证流程**:

```bash
# 第1层：配置验证
display port-security  # 查看端口安全全局配置
  # 关键字段：
  # - Port security: 端口安全使能状态（Enabled/Disabled）
  # - AutoLearn aging time: 自动学习老化时间（分钟）
  # - Disableport timeout: 禁用端口超时时间（秒）
  # - Blockmac timeout: 阻塞MAC超时时间（秒）
  # - MAC move: MAC移动处理方式
  # 来源: 端口安全命令.md 第182-578行

# 第2层：用户状态验证
display port-security access-user  # 查看端口安全接入用户信息
  # 关键字段：
  # - User index: 用户索引
  # - MAC address: MAC地址
  # - IP address: IP地址
  # - Interface: 接口名称
  # - VLAN: VLAN ID
  # - Type: 用户类型（Static/Dynamic/Security）
  # - State: 用户状态
  # 来源: 端口安全命令.md 第579-836行

display port-security static-user  # 查看端口安全静态用户信息
  # 关键字段：
  # - VLAN ID: VLAN ID
  # - MAC address: MAC地址
  # - Interface: 接口名称
  # - State: 用户状态
  # 来源: 端口安全命令.md 第1231-1393行

# 第3层：MAC地址验证
display port-security mac-address security  # 查看Security MAC地址
  # 关键字段：
  # - MAC address: MAC地址
  # - Interface: 接口名称
  # - VLAN: VLAN ID
  # - Type: MAC地址类型
  # 来源: 端口安全命令.md 第1140-1230行

display port-security mac-address block  # 查看Block MAC地址
  # 关键字段：
  # - MAC address: MAC地址
  # - Interface: 接口名称
  # - VLAN: VLAN ID
  # - Remaining time: 剩余阻塞时间
  # 来源: 端口安全命令.md 第837-932行

display port-security statistics  # 查看端口安全统计信息
  # 关键字段：
  # - Total users: 总用户数
  # - Static users: 静态用户数
  # - Dynamic users: 动态用户数
  # - Security users: 安全用户数
  # - Blocked users: 阻塞用户数
  # 来源: 端口安全命令.md 第1778行开始

# 第4层：流量验证
# 使用测试仪发送流量，验证端口安全功能
# 步骤1：测试仪发送未学习MAC地址的流量
#   期望：触发端口安全MAC地址学习
# 步骤2：验证端口安全用户状态
#   期望：display port-security access-user显示用户已添加

```
### 42. 802.1X Client配置

**验证层次**: 配置验证 → 认证状态验证 → 流量验证

**资料来源**: `/home/h16540/project/press资料/LAN/16-802.1X Client/`

**验证命令**:

**802.1X Client相关**:
- `display dot1x supplicant [interface interface-type interface-number]` - 显示802.1X Client认证信息

**典型验证流程**:

```bash
# 第1层：配置验证
display dot1x supplicant  # 查看802.1X Client配置信息
  # 关键字段：
  # - User name: 用户名
  # - EAP method: 认证类型（MD5/PEAP-GTC/PEAP-MSCHAPv2/TTLS-GTC/TTLS-MSCHAPv2）
  # - Dot1x supplicant: 802.1X Client功能状态（Enabled/Disabled）
  # - Anonymous identifier: 匿名认证用户名
  # - SSL client policy: SSL客户端策略
  # 来源: 802.1X Client命令.md 第39行开始

# 第2层：认证状态验证
display dot1x supplicant interface gigabitethernet 1/0/1  # 查看指定接口认证信息
  # 关键字段：
  # - FSM state: 802.1X Client认证状态
  #   - Init: 初始状态
  #   - Connecting: 正在连接状态
  #   - Authenticating: 正在认证状态
  #   - Authenticated: 认证成功状态
  #   - Held: 静默状态
  # - EAPOL-Start packets: 发送的EAPOL-Start报文个数
  # 来源: 802.1X Client命令.md 第39行开始

# 第3层：流量验证
# 使用802.1X Client发送EAPOL报文，验证认证功能
# 步骤1：802.1X Client发送EAPOL-Start报文
#   期望：触发802.1X认证流程
# 步骤2：验证802.1X Client认证状态
#   期望：display dot1x supplicant显示认证成功
```

## ROUTE (26个模块)

### 26. EVPN概述配置
26. EVPN概述配置

**验证层次**: 配置验证 → MAC路由验证 → EVPN实例验证 → 流量验证

**资料来源**: `/home/h16540/project/press资料/ROUTE/01-EVPN概述/`

**验证命令**:

**EVPN BGP相关**:
- `display bgp l2vpn evpn [ipv6] [vpn-instance vpn-instance-name]` - 显示BGP EVPN路由信息

**EVPN MAC路由相关**:
- `display evpn route mac [mpls | srv6 | vxlan] [local | remote] [vsi vsi-name] [mac-address mac-address] [count]` - 显示EVPN的MAC地址信息
- `display evpn route mac-mobility [mpls | srv6 | vxlan] [vsi vsi-name] [mac-address mac-address]` - 显示EVPN的MAC地址移动信息

**EVPN ARP路由相关**:
- `display evpn route arp [mpls | srv6 | vxlan] [local | remote] [vsi vsi-name] [ipv4-address] [count]` - 显示EVPN的ARP路由信息
- `display evpn route arp suppression [vsi vsi-name] [ipv4-address]` - 显示EVPN ARP抑制表项信息
- `display evpn route arp-mobility [mpls | srv6 | vxlan] [vsi vsi-name] [ipv4-address]` - 显示EVPN ARP地址移动信息

**EVPN ND路由相关**:
- `display evpn route nd [vxlan] [local | remote] [vsi vsi-name] [ipv6-address] [count]` - 显示EVPN的ND路由信息
- `display evpn route nd suppression [vsi vsi-name] [ipv6-address]` - 显示EVPN ND抑制表项信息
- `display evpn route nd-mobility [vxlan] [vsi vsi-name] [ipv6-address]` - 显示EVPN ND地址移动信息

**EVPN实例相关**:
- `display evpn instance [instance-id]` - 显示EVPN实例信息

**EVPN ES相关**:
- `display evpn es [esi esi-value]` - 显示EVPN ES（Ethernet Segment）信息

**EVPN其他命令**:
- `display evpn auto-discovery [mpls | srv6 | vxlan] [vsi vsi-name]` - 显示EVPN自动发现信息
- `display evpn df-election [esi esi-value]` - 显示EVPN DF（Designated Forwarder）选举信息
- `display evpn m-lag synchronized-mac [vsi vsi-name]` - 显示EVPN M-LAG同步MAC信息
- `display evpn routing-table [vpn-instance vpn-instance-name]` - 显示EVPN路由表信息
- `display bgp route-target evpn` - 显示BGP EVPN的Route Target信息

**典型验证流程**:

```bash
# 第1层：配置验证
display bgp l2vpn evpn  # 查看BGP EVPN路由信息
  # 关键字段：
  # - BGP router identifier: BGP路由器ID
  # - BGP local AS number: 本地AS号
  # - Route Distinguisher: 路由区分符
  # - Import Route Target: 入方向Route Target
  # - Export Route Target: 出方向Route Target
  # 来源: EVPN命令.md 第1163-2745行

# 第2层：MAC路由验证
display evpn route mac  # 查看EVPN MAC地址信息
  # 关键字段：
  # - VSI name: VSI名称
  # - MAC address: MAC地址
  # - Link ID/Name: 链路ID/名称
  # - Flags: 标志位（D-Dynamic/B-BGP/L-Local active等）
  # - Encap: 封装类型（VXLAN/MPLS/SRv6）
  # - Next hop: 下一跳地址
  # 来源: EVPN命令.md 第5107-5313行

display evpn route mac-mobility  # 查看MAC地址移动信息
  # 关键字段：
  # - MAC address: MAC地址
  # - Sequence number: 序列号
  # - Move time: 移动时间
  # 来源: EVPN命令.md 第5314-5469行

# 第3层：EVPN实例验证
display evpn instance  # 查看EVPN实例信息
  # 关键字段：
  # - EVPN instance ID: EVPN实例ID
  # - VSI name: VSI名称
  # - RD: 路由区分符
  # - Import Route Target: 入方向Route Target
  # 来源: EVPN命令.md 第4086-4439行

display evpn es  # 查看ES信息
  # 关键字段：
  # - ESI: ES标识符
  # - ESI Type: ESI类型
  # - DF Status: DF状态
  # 来源: EVPN命令.md 第3477-4085行

# 第3层：流量验证
# 使用测试仪发送流量，验证EVPN基本功能
# 步骤1：从测试仪发送EVPN流量
#   期望：发送1000帧
# 步骤2：验证EVPN实例建立
#   期望：display evpn vpn-instance显示EVPN实例已建立

```
### 53. IP路由基础配置
53. IP路由基础配置

**验证层次**: 配置验证 → 路由表验证 → FIB验证 → 流量验证

**资料来源**: `/home/h16540/project/press资料/ROUTE/01-IP路由基础/`

**验证命令**:

**IP路由表相关**:
- `display ip routing-table [ipv4-address] [mask-length | mask] [longer-match]` - 显示IP路由表信息
- `display ip routing-table [vpn-instance vpn-instance-name]` - 显示指定VPN实例的IP路由表信息
- `display ip routing-table protocol protocol [vpn-instance vpn-instance-name]` - 显示指定路由协议的路由信息

**FIB相关**:
- `display fib [vpn-instance vpn-instance-name]` - 显示FIB转发信息表

**路由表统计相关**:
- `display ip routing-table statistics [vpn-instance vpn-instance-name]` - 显示IP路由表统计信息

**典型验证流程**:

```bash
# 第1层：路由表验证
display ip routing-table  # 查看IP路由表
  # 关键字段：
  # - Destination: 目的网络地址
  # - Mask: 掩码长度
  # - Protocol: 路由协议（Direct/Static/OSPF/BGP等）
  # - NextHop: 下一跳地址
  # - Interface: 出接口
  # 来源: IP路由基础命令.md

display ip routing-table protocol ospf  # 查看OSPF路由
  # 关键字段：
  # - Destination: 目的网络地址
  # - NextHop: 下一跳地址
  # 来源: IP路由基础命令.md

# 第2层：FIB验证
display fib | include "10.1.1.0"  # 验证路由下发到FIB
  # 来源: IP路由基础命令.md

# 第5层：流量验证
# 使用测试仪发送流量，验证IP路由功能
# 步骤1：从测试仪发送IP流量
#   期望：发送1000帧
# 步骤2：验证路由学习和转发
#   期望：路由已学习，流量正常转发

```
### 16. SR-MPLS配置
16. SR-MPLS配置

**验证层次**: 配置验证 → 标签验证 → 隧道验证 → 流量验证

**资料来源**: `/home/h16540/project/press资料/ROUTE/01-SR-MPLS/`

**验证命令**:

**SR-MPLS标签相关**:
- `display mpls static-sr-mpls adjacency` - 显示SR-MPLS邻接表信息
- `display mpls static-sr-mpls ipv6 adjacency` - 显示IPv6 SR-MPLS邻接表信息
- `display mpls static-sr-mpls prefix` - 显示SR-MPLS前缀标签信息
- `display mpls static-sr-mpls ipv6 prefix` - 显示IPv6 SR-MPLS前缀标签信息
- `display mpls static-sr-mpls lsp` - 显示SR-MPLS LSP信息

**SR-MPLS隧道相关**:
- `display mpls te segment-routing tunnel [tunnel number]` - 显示SR-MPLS TE隧道信息
- `display mpls te segment-routing tunnel path [tunnel number]` - 显示SR-MPLS TE隧道路径信息

**典型验证流程**:

```bash
# 第1层：配置验证
display mpls static-sr-mpls prefix  # 查看SR-MPLS前缀标签
  # 关键字段：
  # - Prefix: 前缀地址
  # - MaskLength: 掩码长度
  # - Label: SR-MPLS标签
  # - In-Label: 入标签
  # 来源: SR-MPLS命令.md

display mpls static-sr-mpls adjacency  # 查看SR-MPLS邻接表
  # 关键字段：
  # - Adjacency Type: 邻接类型
  # - Label: 邻接标签
  # - Next Hop: 下一跳
  # - Out-Interface: 出接口
  # 来源: SR-MPLS命令.md

# 第2层：标签验证
display mpls static-sr-mpls lsp  # 查看SR-MPLS LSP
  # 关键字段：
  # - FEC: 转发等价类
  # - InLabel: 入标签
  # - OutLabel: 出标签
  # - NextHop: 下一跳
  # 来源: SR-MPLS命令.md

# 第3层：隧道验证
display mpls te segment-routing tunnel  # 查看SR-MPLS TE隧道
  # 关键字段：
  # - Tunnel Name: 隧道名称
  # - State: 隧道状态（Up期望）
  # - Color: 颜色属性
  # - Endpoint: 端点地址
  # 来源: SR-MPLS TE Policy命令.md

display mpls te segment-routing tunnel path  # 查看隧道详细路径
  # 关键字段：
  # - Segment List: 段列表
  # - Out-Interface: 出接口
  # - Next Hop: 下一跳
  # - Label: 标签栈
  # 来源: SR-MPLS TE Policy命令.md

# 第4层：流量验证
# 使用测试仪发送流量，验证SR-MPLS转发功能
# 步骤1：从测试仪发送IP流量
#   期望：发送1000帧
# 步骤2：验证SR-MPLS标签转发
#   期望：流量按照SR-MPLS标签栈正确转发
```

### 48. EVPN VXLAN配置
48. EVPN VXLAN配置

**验证层次**: 配置验证 → EVPN实例验证 → VSI验证 → 隧道验证 → MAC地址验证 → 流量验证

**资料来源**: `/home/h16540/project/press资料/ROUTE/02-EVPN VXLAN/`

**验证命令**:

**EVPN实例相关**:
- `display evpn vpn-instance [ vpn-instance-id ]` - 显示EVPN实例信息
- `display evpn vpn-instance vpn-instance-id [ verbose ]` - 显示EVPN实例详细信息

**VSI相关**:
- `display l2vpn vsi [ vsi-name vsi-name ] [ verbose ]` - 显示VSI信息
- `display l2vpn service-instance [ interface interface-type interface-number ] [ service-instance instance-id ]` - 显示以太网服务实例信息

**VXLAN隧道相关**:
- `display vxlan tunnel [ vxlan-id vxlan-id ]` - 显示VXLAN隧道信息
- `display vxlan vni-peer [ vni vni-value ]` - 显示VNI对等体信息

**VNI相关**:
- `display vxlan vni [ vni vni-value ] [ verbose ]` - 显示VNI信息

**BGP EVPN相关**:
- `display bgp l2vpn evpn peer [ ipv4-address [ verbose ] ]` - 显示BGP EVPN对等体信息
- `display bgp l2vpn evpn routing-table` - 显示BGP EVPN路由表

**MAC地址相关**:
- `display mac-address [ mac-address ] [ vlan vlan-id | vsi vsi-name ]` - 显示MAC地址表
- `display mac-address vsi vsi-name` - 显示VSI的MAC地址表

**典型验证流程**:

```bash
# 第1层：EVPN实例验证
display evpn vpn-instance  # 查看EVPN实例信息
  # 关键字段：
  # - VPN Instance ID: EVPN实例标识符
  # - VXLAN ID: VXLAN标识符（VNI）
  # - RD: 路由标识符（Route Distinguisher）
  # - Export VPN Target: 导出的VPN Target属性
  # - Import VPN Target: 导入的VPN Target属性
  # 来源: EVPN命令.md

display evpn vpn-instance 1 verbose  # 查看EVPN实例详细信息
  # 关键字段：
  # - VPN Instance ID: EVPN实例ID
  # - VXLAN ID: VNI值
  # - RD: 路由标识符
  # - VSI Name: 关联的VSI名称
  # - Export Target: 导出RT列表
  # - Import Target: 导入RT列表
  # 来源: EVPN命令.md

# 第2层：VSI验证
display l2vpn vsi  # 查看VSI信息
  # 关键字段：
  # - VSI Name: VSI名称
  # - VSI ID: VSI标识符
  # - VSI State: VSI状态（Up/Down）
  # - Binding Mode: 绑定模式（VXLAN）
  # - VXLAN ID: VNI值
  # 来源: L2VPN命令.md

display l2vpn vsi VSI1 verbose  # 查看VSI详细信息
  # 关键字段：
  # - VSI Name: VSI名称
  # - VSI ID: VSI标识
  # - VSI State: VSI状态
  # - VXLAN: VXLAN信息
  #   - VXLAN ID: VNI
  #   - VSI Description: VSI描述
  # 来源: L2VPN命令.md

# 第3层：隧道验证
display vxlan tunnel  # 查看VXLAN隧道信息
  # 关键字段：
  # - VXLAN Tunnel ID: VXLAN隧道标识符
  # - Source VTEP IP: 源端VTEP IP地址
  # - Destination VTEP IP: 目的端VTEP IP地址
  # - Protocol: 隧道协议类型
  # - State: 隧道状态（Up期望/Down异常）
  # 来源: VXLAN命令.md

display vxlan vni-peer  # 查看VNI对等体信息
  # 关键字段：
  # - VNI: VXLAN网络标识符
  # - Peer IP: 对等体VTEP IP地址
  # - Peer VTEP Type: 对等体VTEP类型
  # - State: 对等体状态（Up期望/Down异常）
  # 来源: VXLAN命令.md

# 第4层：BGP EVPN路由验证
display bgp l2vpn evpn peer  # 查看BGP EVPN对等体
  # 关键字段：
  # - BGP Peer: BGP对等体IP地址
  # - State: 对等体状态（Established期望/Active等其他状态异常）
  # - Up for: 会话建立时间
  # - Prefix received: 接收的前缀路由数量
  # - Prefix advertised: 通告的前缀路由数量
  # 来源: BGP命令.md（EVPN地址族）

display bgp l2vpn evpn routing-table  # 查看BGP EVPN路由表
  # 关键字段：
  # - Route Distinguisher: 路由标识符
  # - EVPN Route Type: EVPN路由类型
  #   - 1: Ethernet Auto-Discovery (AD) Route
  #   - 2: MAC/IP Advertisement Route
  #   - 3: Inclusive Multicast Ethernet Tag Route
  #   - 4: Ethernet Segment Route
  # - Destination MAC: 目的MAC地址
  # - NextHop: 下一跳IP地址
  # - Tunnel ID: 隧道标识符
  # 来源: BGP命令.md（EVPN地址族）

# 第5层：MAC地址验证
display mac-address vsi VSI1  # 查看VSI的MAC地址表
  # 关键字段：
  # - MAC Address: MAC地址
  # - VSI: 所属VSI名称
  # - Link Type: 链路类型（Dynamic动态/Static静态/Blackhole黑洞）
  # - Interface: 学习接口
  # - VXLAN Tunnel: 关联的VXLAN隧道
  # - Aging time: 老化时间
  # 来源: MAC地址表命令.md

# 第4层：流量验证
# 使用测试仪发送VXLAN封装流量，验证EVPN VXLAN功能
# 步骤1：从测试仪发送VXLAN封装的L2流量
#   期望：发送1000帧
# 步骤2：验证VXLAN隧道建立和流量转发
#   期望：VXLAN隧道建立，流量正常转发
```

### 35. SR-MPLS TE Policy配置
35. SR-MPLS TE Policy配置

**验证层次**: 配置验证 → 隧道状态验证 → 流量验证

**资料来源**: `/home/h16540/project/press资料/ROUTE/02-SR-MPLS TE Policy/`

**验证命令**:

- `display mpls te segment-routing tunnel [tunnel number]` - 显示SR-MPLS TE隧道信息
- `display mpls te segment-routing tunnel path [tunnel number]` - 显示SR-MPLS TE隧道路径信息
- `display mpls te tunnel lsp-info [tunnel number]` - 显示隧道LSP信息

**典型验证流程**:

```bash
# 第1层：配置验证
display mpls te segment-routing tunnel  # 查看SR-MPLS TE隧道
  # 关键字段：
  # - Tunnel Name: 隧道名称
  # - State: 隧道状态（Up期望）
  # - Color/Endpoint: 颜色/端点
  # 来源: 命令.md

# 第2层：路径验证
display mpls te segment-routing tunnel path  # 查看隧道详细路径
  # 来源: 命令.md
  # 验证：Segment List、出接口、下一跳、标签栈

# 第4层：流量验证
# 使用测试仪发送流量，验证SR-MPLS TE Policy功能
# 步骤1：从测试仪发送符合TE Policy的流量
#   期望：发送1000帧
# 步骤2：验证TE Policy路径选择
#   期望：流量按照TE Policy路径转发
```

### 17. SRv6配置
17. SRv6配置

**验证层次**: 配置验证 → SID验证 → Locator验证 → 隧道验证 → 流量验证

**资料来源**: `/home/h16540/project/press资料/ROUTE/03-SRv6/`

**验证命令**:

**SRv6 SID相关**:
- `display segment-routing ipv6 local-sid [ ipv6-address ]` - 显示SRv6本地SID信息
- `display segment-routing ipv6 local-sid statistics` - 显示SRv6本地SID统计信息
- `display segment-routing ipv6 local-sid lib [ ipv6-address ]` - 显示SRv6本地SID库

**SRv6 Locator相关**:
- `display segment-routing ipv6 locator [ locator-name ]` - 显示SRv6 Locator信息
- `display segment-routing ipv6 locator-statistics [ locator-name ]` - 显示SRv6 Locator统计信息
- `display isis segment-routing ipv6 locator` - 显示ISIS发布的SRv6 Locator信息
- `display ospfv3 segment-routing ipv6 locator` - 显示OSPFv3发布的SRv6 Locator信息

**SRv6隧道相关**:
- `display segment-routing ipv6 tunnel [ tunnel-id ]` - 显示SRv6隧道信息
- `display segment-routing ipv6 best-effort tunnel [ tunnel-id ]` - 显示SRv6 BE隧道信息

**SRv6其他相关**:
- `display segment-routing ipv6 traffic-steering [ policy-name policy-name ]` - 显示SRv6流量引导策略

**典型验证流程**:

```bash
# 第1层：配置验证
display segment-routing ipv6 local-sid  # 查看SRv6本地SID信息
  # 关键字段：
  # - SID: SRv6 SID地址
  # - Type: SID类型
  #   - End: 端点SID
  #   - End.X: 带未指定交叉连接的端点SID
  #   - End.DT4: IPv4前缀端点SID
  #   - End.DT6: IPv6前缀端点SID
  #   - End.DT46: IPv4/IPv6前缀端点SID
  # - VPN Instance: 所属VPN实例（如果有）
  # - Protocol: 生成协议（Static/BGP/IS-IS等）
  # 来源: SRv6命令.md 第4026-4500行

display segment-routing ipv6 locator  # 查看SRv6 Locator信息
  # 关键字段：
  # - Locator name: Locator名称
  # - IPv6 prefix: IPv6前缀
  # - Prefix length: 前缀长度
  # - Static length: 静态SID长度
  # - Args length: 参数长度
  # - Algorithm: 算法标识
  # - Auto SID range: 自动分配SID范围
  # - Static SID range: 静态SID范围
  # 来源: SRv6命令.md 第5790-5950行

# 第2层：SID验证
display segment-routing ipv6 local-sid statistics  # 查看SID统计信息
  # 关键字段：
  # - Total SIDs: SID总数
  # - End SIDs: End类型SID数量
  # - End.X SIDs: End.X类型SID数量
  # - End.DT SIDs: End.DT类型SID数量
  # 来源: SRv6命令.md 第5538-5600行

# 第3层：Locator验证
display segment-routing ipv6 locator LOC1  # 查看指定Locator
  # 关键字段：
  # - Locator name: Locator名称
  # - IPv6 prefix: IPv6前缀
  # - Prefix length: 前缀长度
  # - Static length: 静态长度
  # - Args length: 参数长度
  # - Algorithm: 算法
  # 来源: SRv6命令.md 第5790-5950行

# 第4层：隧道验证
display segment-routing ipv6 tunnel  # 查看SRv6隧道
  # 关键字段：
  # - Tunnel ID: 隧道ID
  # - Destination: 目的地址
  # - State: 隧道状态（Up期望/Down异常）
  # 来源: SRv6命令.md

# 第4层：流量验证
# 使用测试仪发送SRv6封装流量，验证SRv6功能
# 步骤1：从测试仪发送SRv6封装的流量
#   期望：发送1000帧
# 步骤2：验证SRv6 SID和流量转发
#   期望：SRv6 SID正确，流量正常转发
```

### 6. OSPF配置

**验证层次**: 配置验证 → 协议状态验证 → 路由验证 → FIB验证 → 流量验证

**资料来源**: `/home/h16540/project/press资料/ROUTE/04-OSPF/`

**验证命令**:

**OSPF进程和接口相关**:
- `display ospf [ process-id ] [ verbose ]` - 显示OSPF进程信息
- `display ospf interface [ process-id ] [ interface-type interface-number | verbose ]` - 显示OSPF接口信息
- `display ospf interface hello [ process-id ] [ interface-type interface-number ]` - 显示OSPF接口Hello报文统计信息

**OSPF邻居相关**:
- `display ospf peer [ process-id ] [ hello | verbose ] [ interface-type interface-number ] [ neighbor-id ]` - 显示OSPF邻居信息
- `display ospf peer hello [ process-id ] [ interface-type interface-number ]` - 显示OSPF邻居Hello报文信息
- `display ospf peer statistics [ process-id ] [ interface-type interface-number ]` - 显示OSPF邻居统计信息

**OSPF LSDB相关**:
- `display ospf lsdb [ process-id ] [ brief | originate-router advertising-router-id | self-originate ]` - 显示OSPF链路状态数据库
- `display ospf lsdb [ process-id ] [ area area-id ] lsdb { network | router | summary | asbr | nssa }` - 显示指定类型的LSA

**OSPF路由相关**:
- `display ospf routing [ process-id ]` - 显示OSPF内部路由信息
- `display ospf route [ process-id ] [ ipv4 ]` - 显示OSPF路由信息

**典型验证流程**:

```bash
# 第1层：配置验证
display ospf 1  # 查看OSPF进程配置信息
  # 关键字段：
  # - Router ID: 路由器ID
  # - Route type: 路由器类型（ASBR/ABR/Internal）
  # - Area count: 区域数量
  # - Up interfaces: UP状态的接口数量
  # - Full neighbors: Full状态邻居数量
  # 来源: OSPF命令.md

# 第2层：协议状态验证
display ospf interface  # 查看OSPF接口信息
  # 关键字段：
  # - Interface: 接口名称
  # - State: 接口状态（DR/BDR/Other/Down/Waiting）
  # - Process ID: OSPF进程ID
  # - Area: 所属区域
  # - Router ID: 路由器ID
  # - Network Type: 网络类型（Broadcast/P2P/NBMA/P2MP）
  # - Cost: 开销值
  # - Priority: DR优先级
  # 来源: OSPF命令.md

display ospf peer  # 查看OSPF邻居信息
  # 关键字段：
  # - Peer: 邻居Router ID
  # - Area: 所属区域
  # - State: 邻居状态（Full/2-Way/Init/Down/Attempt/Exchange/Loading）
  # - Up time: 建立时长
  # - Adj: 是否完全邻接（Full）
  # 来源: OSPF命令.md

# 第3层：LSDB验证
display ospf lsdb  # 查看OSPF LSDB
  # 关键字段：
  # - Area: 区域ID
  # - Link State ID: LS ID
  # - Adv Router: 通告路由器
  # - Sequence: 序列号
  # - Checksum: 校验和
  # - Age: 老化时间
  # 来源: OSPF命令.md

# 第4层：路由验证
display ospf routing  # 查看OSPF路由表
  # 关键字段：
  # - Destination: 目的地址
  # - Mask: 掩码
  # - Cost: 开销值
  # - NextHop: 下一跳地址
  # - Type: 路由类型（Intra/Inter/ASE1/ASE2/NSSA1/NSSA2）
  # 来源: OSPF命令.md

display ip routing-table protocol ospf  # 查看RIB中的OSPF路由
  # 关键字段：
  # - Destination: 目的地址
  # - Mask: 子网掩码
  # - Protocol: 路由协议（OSPF）
  # - Preference: 路由优先级
  # - NextHop: 下一跳
  # - Interface: 出接口
  # 来源: IP路由命令文档

# 第5层：流量验证
# 使用测试仪发送L3流量，验证OSPF路由转发
# 步骤1：从测试仪Port1发送L3流量到OSPF路由的目的网络
#   期望：发送1000帧
# 步骤2：在测试仪Port2验证流量接收
#   期望：接收≥1000帧，丢包率<1%
```

### 65. SRv6 TE Policy配置
65. SRv6 TE Policy配置

**验证层次**: 配置验证 → Segment List验证 → BFD验证 → 流量验证

**资料来源**: `/home/h16540/project/press资料/ROUTE/04-SRv6 TE Policy/`

**验证命令**:

**SRv6 TE Policy配置相关**:
- `display segment-routing ipv6 te policy [odn|pce] [name policy-name|down|up]` - 显示SRv6 TE Policy信息
- `display segment-routing ipv6 te policy status [name policy-name]` - 显示SRv6 TE Policy状态信息
- `display segment-routing ipv6 te policy statistics [name policy-name]` - 显示SRv6 TE Policy统计信息
- `display segment-routing ipv6 te policy ifit [name policy-name]` - 显示SRv6 TE Policy的IFIT功能信息
- `display segment-routing ipv6 te policy last-down-reason [name policy-name]` - 显示SRv6 TE Policy最近一次Down原因

**SRv6 TE Policy Group相关**:
- `display segment-routing ipv6 te policy-group [name group-name]` - 显示SRv6 TE Policy Group信息
- `display segment-routing ipv6 te policy-group apn-id-ipv6 [apn-id]` - 显示指定APN ID的SRv6 TE Policy Group信息
- `display segment-routing ipv6 te policy-group statistics [name group-name]` - 显示SRv6 TE Policy Group统计信息
- `display segment-routing ipv6 te policy-group last-down-reason [name group-name]` - 显示SRv6 TE Policy Group最近一次Down原因

**Segment List相关**:
- `display segment-routing ipv6 te segment-list [name segment-list-name]` - 显示SID列表信息
- `display segment-routing ipv6 te segment-list statistics [name segment-list-name]` - 显示SID列表统计信息

**BFD相关**:
- `display segment-routing ipv6 te bfd [name policy-name]` - 显示SRv6 TE Policy的BFD信息
- `display segment-routing ipv6 te sbfd [name policy-name]` - 显示SRv6 TE Policy的SBFD信息

**转发相关**:
- `display segment-routing ipv6 te forwarding [name policy-name]` - 显示SRv6 TE Policy转发信息
- `display segment-routing ipv6 te forwarding statistics [name policy-name]` - 显示SRv6 TE Policy转发统计信息
- `display segment-routing ipv6 te forwarding traffic-statistics [name policy-name]` - 显示SRv6 TE Policy流量统计信息
- `display segment-routing ipv6 te ipr [name policy-name]` - 显示SRv6 TE Policy IPR信息

**其他命令**:
- `display segment-routing ipv6 te database` - 显示SRv6 TE数据库信息
- `display segment-routing ipv6 te path-segment [source-ip ipv6-address]` - 显示SRv6 TE路径段信息
- `display segment-routing ipv6 te source-sid` - 显示源SID信息

**典型验证流程**:

```bash
# 第1层：配置验证
display segment-routing ipv6 te policy  # 查看所有Policy
  # 关键字段：
  # - Name/ID: SRv6 TE Policy的名称
  # - Color: SRv6 TE Policy的Color属性
  # - Endpoint: SRv6 TE Policy的目的节点的IPv6地址
  # - Current BSID: BSID
  # - State: 策略状态（Up/Down）
  # 来源: 命令.md

display segment-routing ipv6 te policy status  # 查看Policy状态
  # 关键字段：
  # - Name/ID: SRv6 TE Policy的名称/ID
  # - Check admin status: 检查SRv6 TE Policy下是否配置了shutdown
  # - Check for endpoint & Color: 检查SRv6 TE Policy下是否存在目的地址和Color
  # - Check for BSIDs: 检查BSIDs
  # - Status: 策略状态
  # 来源: 命令.md

# 第2层：Segment List验证
display segment-routing ipv6 te segment-list  # 查看SID列表
  # 关键字段：
  # - Total Segment lists: SID列表个数
  # - Name/ID: SID列表名称/ID
  # - Origin: SID列表的配置来源（CLI/BGP/PCE/Dynamic）
  # - Verification State: 验证状态
  # -  Status         :状态
  # 来源: 命令.md

# 第3层：BFD验证（前提是配置了BFD）
display segment-routing ipv6 te bfd  # 查看BFD状态
  # 关键字段：
  # - Policy name: SRv6 TE Policy的名称
  # - Color: SRv6 TE Policy的Color属性
  # - Endpoint: SRv6 TE Policy的目的节点的IPv6地址
  # - State: BFD状态（Up/Down）
  # - BFD type: BFD类型，目前仅支持BFD echo
  # - Discriminator: BFD会话标识符
  # 来源: 命令.md

display segment-routing ipv6 te sbfd  # 查看SBFD状态 sbfd 需要对端配置sbfd local-discriminator，建议配置sbfd local-discriminator 10000001，本端配置sbfd remote 10000001，这样会话才能建立起来，另外这个前提是policy创建成功且up
  # 关键字段：
  # - Policy name: SRv6 TE Policy的名称
  # - Color: SRv6 TE Policy的Color属性
  # - Endpoint: SRv6 TE Policy的目的节点的IPv6地址
  # - State: SBFD状态（Up/Down）
  # 来源: 命令.md

# 第4层：流量验证（需要引流到SRv6 TE Policy上，可以通过静态路由引流，ip route-static x.x.x.x x.x.x.x srv6-policy name policy-name 或者ipv6 route-static x::x 128 srv6-policy name policy-name这个配置能引流到SRv6 TE Policy上）
# 使用测试仪发送流量，验证SRv6 TE Policy功能
# 步骤1：从测试仪发送符合TE Policy的流量
#   期望：发送1000帧
# 步骤2：验证TE Policy路径
#   期望：流量按照TE Policy路径转发
```

### 14. IS-IS配置
14. IS-IS配置

**验证层次**: 配置验证 → 协议状态验证 → 路由验证 → FIB验证 → 流量验证

**资料来源**: `/home/h16540/project/press资料/ROUTE/05-IS-IS/`

**验证命令**:

**IS-IS进程相关**:
- `display isis [process-id]` - 显示IS-IS进程信息
- `display isis graceful-restart status [process-id]` - 显示IS-IS GR状态
- `display isis non-stop-routing status [process-id]` - 显示IS-IS NSR状态

**IS-IS接口相关**:
- `display isis interface [interface-type interface-number] [verbose] [process-id]` - 显示IS-IS接口信息
- `display isis interface statistics [process-id]` - 显示IS-IS接口统计信息

**IS-IS邻居相关**:
- `display isis peer [statistics | verbose] [process-id]` - 显示IS-IS邻居信息
- `display isis peer hello-received [process-id]` - 显示IS-IS邻居接收到的Hello报文信息
- `display isis peer lsp-purge-received [process-id]` - 显示IS-IS邻居接收到的LSP清除信息

**IS-IS LSDB相关**:
- `display isis lsdb [level-1 | level-2] [verbose] [process-id]` - 显示IS-IS链路状态数据库
- `display isis lsdb statistics [process-id]` - 显示IS-IS LSDB统计信息

**IS-IS路由相关**:
- `display isis route [ipv4 | ipv6] [process-id]` - 显示IS-IS路由信息
- `display isis spf-tree [ipv4 | ipv6] [level-1 | level-2] [process-id]` - 显示IS-IS SPF树

**IS-IS统计相关**:
- `display isis statistics [process-id]` - 显示IS-IS统计信息
- `display isis global-statistics` - 显示IS-IS全局统计信息

**IS-IS其他相关**:
- `display isis troubleshooting` - 显示IS-IS故障诊断信息
- `display isis flex-algo route [process-id]` - 显示IS-IS Flex-Algo路由信息
- `display isis name-table [process-id]` - 显示IS-IS主机名表

**典型验证流程**:

```bash
# 第1层：配置验证
display isis 1  # 查看IS-IS进程配置信息
  # 关键字段：
  # - Process ID: IS-IS进程号
  # - System ID: 本节点的系统ID
  # - IS-Level: IS-IS级别（Level-1/Level-2/Level-1-2）
  # - Area address: 区域地址
  # - Network entity title: 网络实体标题
  # 来源: IS-IS命令.md 第2277-2300行

display isis interface  # 查看IS-IS使能的接口
  # 关键字段：
  # - Interface: 接口名称
  # - IPv4 state: IPv4协议状态（Up/Down）
  # - IPv6 state: IPv6协议状态（Up/Down）
  # - Circuit ID: 电路ID
  # - MTU: 接口最大传输单元
  # - Type: 接口类型（Level-1/Level-2/Level-1-2）
  # - DIS: 是否为指定中间系统（Yes/No）
  # 来源: IS-IS命令.md 第8610-8700行

# 第2层：协议状态验证
display isis peer  # 查看IS-IS邻居状态
  # 关键字段：
  # - System ID: 邻居系统ID
  # - Interface: 与邻居相连的接口
  # - State: 邻居状态（Up期望/Down异常/Init初始化）
  # - HoldTime: 保持时间
  # - Type: 邻居类型（L1/L2/L1L2）
  # - PRI: 邻居优先级
  # 来源: IS-IS命令.md 第12067-12170行

display isis peer verbose  # 查看IS-IS邻居详细信息
  # 关键字段：
  # - System ID: 邻居系统ID
  # - Interface: 接口名称
  # - Circuit Id: 电路ID
  # - State: 邻居状态（Up期望状态）
  # - Holdtime: 保持时间（秒）
  # - Type: 邻居类型（L1/L2/L1L2）
  # - PRI: 优先级（用于DIS选举）
  # - Area address(es): 区域地址
  # - Peer IP address(es): 邻居IPv4地址
  # - Peer IPv6 address(es): 邻居IPv6链路本地地址
  # - Peer IPv6 global address(es): 邻居IPv6全球地址
  # - Peer local circuit ID: 本地电路ID
  # - Peer circuit SNPA address: 邻居电路SNPA地址（MAC地址）
  # - Uptime: 邻居建立时间
  # - Adj protocol: 邻接协议类型（IPv4/IPv6）
  # - IPv4 adjacency state: IPv4邻接状态
  # - Adj P2P three-way handshake: P2P三次握手（Yes/No）
  # - Graceful Restart capable: 是否支持GR
  # - Restarting signal: 重启信号
  # - Suppress adjacency advertisement: 抑制邻接通告
  # - Local topology: 本地拓扑支持
  # - Remote topology: 远端拓扑支持
  # - Local BFD support: 本地BFD支持
  # - Remote BFD support: 远端BFD支持
  # 来源: IS-IS命令.md 第12067-12487行

display isis lsdb  # 查看IS-IS链路状态数据库
  # 关键字段：
  # - LSPID: LSP标识符
  # - Seq Num: 序列号
  # - Checksum: 校验和
  # - Holdtime: LSP剩余生存时间
  # - Length: LSP长度
  # - ATT/P/OL: LSP标志位（Attachment/Partition/Overload）
  # 来源: IS-IS命令.md 第9686-9900行

display isis lsdb verbose  # 查看LSP详细信息
  # 关键字段：
  # - LSPID: LSP标识符
  # - Source: LSP生成路由器的System ID
  # - NLPID: 网络层协议标识（IPv4/IPv6）
  # - Area address: 区域地址
  # - IPv4 address: IPv4地址
  # - IPv6 address: IPv6地址
  # - MT ID: 拓扑标识（0000标准/0002 IPv6/0006 IPv4）
  # - NBR ID: 邻居System ID
  # - Cost: 开销值
  # - IP-Internal: IP内部可达信息
  # - IP-External: IP外部可达信息
  # 来源: IS-IS命令.md 第9686-10805行

# 第3层：路由验证
display isis route ipv4  # 查看IS-IS IPv4路由
  # 关键字段：
  # - Destination: 目的网络地址
  # - Mask: 子网掩码
  # - Cost: 路由开销
  # - Interface: 出接口
  # - NextHop: 下一跳地址
  # - Type: 路由类型（L1/L2）
  # 来源: IS-IS命令.md 第10660-10780行

display ip routing-table protocol isis  # 查看RIB中的IS-IS路由
  # 关键字段：
  # - Destination: 目的地址
  # - Mask: 子网掩码
  # - Protocol: 路由协议（isis）
  # - Preference: 路由优先级
  # - NextHop: 下一跳地址
  # - Interface: 出接口
  # 来源: IS-IS命令.md（路由显示命令）

# 第4层：FIB验证
display fib  # 验证IS-IS路由是否下发到FIB
  # 关键字段：
  # - Destination: 目的地址
  # - Mask: 子网掩码
  # - NextHop: 下一跳地址
  # - Flag: 路由标志
  # - OutInterface: 出接口
  # 来源: IS-IS命令.md（FIB相关命令）

# 第5层：流量验证
# 使用测试仪发送L3流量，验证IS-IS路由转发
# 步骤1：从测试仪Port1发送L3流量到IS-IS路由的目的网络
#   期望：发送1000帧
# 步骤2：在测试仪Port2验证流量接收
#   期望：接收≥1000帧，丢包率<1%

```
### 69. EVPN数据中心互联配置
69. EVPN数据中心互联配置

**验证层次**: 配置验证 → 隧道验证 → EVPN路由验证 → 流量验证

**资料来源**: `/home/h16540/project/press资料/ROUTE/06-EVPN数据中心互联/`

**验证命令**:

**VXLAN隧道相关**:
- `display vxlan tunnel [vxlan-id vxlan-id]` - 显示VXLAN隧道信息
- `display vxlan tunnel [ vxlan-id vxlan-id ] [ verbose ]` - 显示VXLAN隧道详细信息

**VNI相关**:
- `display vxlan vni-peer [ vni vni-value ]` - 显示VNI对等体信息
- `display vxlan vni [ vni vni-value ] [ verbose ]` - 显示VNI详细信息

**VSI相关**:
- `display l2vpn vsi [ vsi-name vsi-name ] [ verbose ]` - 显示VSI信息
- `display l2vpn service-instance [ interface interface-type interface-number ] [ service-instance instance-id ]` - 显示以太网服务实例信息

**MAC地址相关**:
- `display mac-address vsi vsi-name` - 显示VSI的MAC地址表
- `display mac-address [ mac-address ] [ vlan vlan-id | vsi vsi-name ] [ dynamic | static ]` - 显示MAC地址表信息

**ARP抑制相关**:
- `display vxlan arp-suppression { vni vni-value }` - 显示VXLAN ARP抑制信息
- `display vxlan nd-suppression { vni vni-value }` - 显示VXLAN ND抑制信息

**BGP EVPN相关**:
- `display bgp l2vpn evpn peer [ [ ipv4-address ] verbose ]` - 显示BGP EVPN对等体信息
- `display bgp l2vpn evpn routing-table [ destination-mac mac-address ]` - 显示BGP EVPN路由表
- `display bgp l2vpn evpn ad route` - 显示BGP EVPN AD路由

**典型验证流程**:

```bash
# 第1层：配置验证
display vxlan tunnel  # 查看VXLAN隧道信息
  # 关键字段：
  # - VXLAN Tunnel ID: VXLAN隧道标识符
  # - Source VTEP IP: 源端VTEP IP地址
  # - Destination VTEP IP: 目的端VTEP IP地址
  # - Protocol: 隧道协议类型
  # - State: 隧道状态（Up期望/Down异常）
  # 来源: VXLAN命令文档（EVPN数据中心互联场景）

display l2vpn vsi  # 查看VSI（虚拟交换实例）信息
  # 关键字段：
  # - VSI Name: VSI名称
  # - VXLAN ID: VXLAN标识符（VNI）
  # - VSI State: VSI状态（Up/Down）
  # - Binding Mode: 绑定模式（VXLAN）
  # - VXLAN Tunnel: 关联的VXLAN隧道
  # 来源: VXLAN命令文档（EVPN数据中心互联场景）

# 第2层：VNI对等体验证
display vxlan vni-peer  # 查看VNI对等体信息
  # 关键字段：
  # - VNI: VXLAN网络标识符
  # - Peer IP: 对等体VTEP IP地址
  # - Peer VTEP Type: 对等体VTEP类型
  # - State: 对等体状态（Up期望/Down异常）
  # 来源: VXLAN命令文档（EVPN数据中心互联场景）

display vxlan vni 100 verbose  # 查看指定VNI的详细信息
  # 关键字段：
  # - VNI: VXLAN网络标识符
  # - VXLAN Tunnel: 关联的VXLAN隧道列表
  # - ACD Enabled: 是否启用ACD（地址冲突检测）
  # - ARP Suppression: ARP抑制状态
  # - ND Suppression: ND抑制状态
  # 来源: VXLAN命令文档（EVPN数据中心互联场景）

# 第3层：EVPN路由验证
display bgp l2vpn evpn peer  # 查看BGP EVPN对等体信息
  # 关键字段：
  # - BGP Peer: BGP对等体IP地址
  # - State: 对等体状态（Established期望/Active等其他状态异常）
  # - Up for: 会话建立时间
  # - Prefix received: 接收的前缀路由数量
  # - Prefix advertised: 通告的前缀路由数量
  # 来源: BGP命令文档（EVPN地址族）

display bgp l2vpn evpn routing-table  # 查看BGP EVPN路由表
  # 关键字段：
  # - Route Distinguisher: 路由标识符
  # - EVPN Route Type: EVPN路由类型
  #   - 1: Ethernet Auto-Discovery (AD) Route
  #   - 2: MAC/IP Advertisement Route
  #   - 3: Inclusive Multicast Ethernet Tag Route
  #   - 4: Ethernet Segment Route
  # - Destination MAC: 目的MAC地址
  # - NextHop: 下一跳IP地址
  # - Tunnel ID: 隧道标识符
  # 来源: BGP命令文档（EVPN地址族）

display bgp l2vpn evpn routing-table destination-mac xxxx-xxxx-xxxx  # 查看指定MAC的EVPN路由
  # 关键字段：
  # - Destination MAC: 目的MAC地址
  # - EVPN Type: EVPN路由类型
  # - NextHop: 下一跳地址
  # - Tunnel ID: 隧道ID
  # 来源: BGP命令文档（EVPN地址族）

# 第4层：MAC地址表验证
display mac-address vsi vsi-name  # 查看VSI的MAC地址表
  # 关键字段：
  # - MAC Address: MAC地址
  # - VSI: 所属VSI名称
  # - Link Type: 链路类型（动态/静态）
  # - Interface: 学习接口
  # - VXLAN Tunnel: 关联的VXLAN隧道
  # 来源: MAC地址表命令文档

display vxlan arp-suppression vni 1000  # 查看ARP抑制表
  # 关键字段：
  # - VNI: VXLAN网络标识符
  # - IP Address: IP地址
  # - MAC Address: MAC地址
  # - Type: 表项类型（动态/静态）
  # 来源: VXLAN命令文档（ARP抑制功能）

# 第3层：流量验证
# 使用测试仪发送流量，验证EVPN数据中心互联功能
# 步骤1：从测试仪发送跨数据中心的流量
#   期望：发送1000帧
# 步骤2：验证数据中心互联隧道建立
#   期望：display命令显示DCI隧道已建立
# 3. BGP EVPN路由正确发布
# 4. 跨站点通信流量正常
```

### 52. IP L3VPN over SRv6配置
52. IP L3VPN over SRv6配置

**验证层次**: 配置验证 → Locator验证 → 路由验证 → FIB验证 → 流量验证

**资料来源**: `/home/h16540/project/press资料/ROUTE/06-IP L3VPN over SRv6/`

**验证命令**:

**VPN实例相关**:
- `display ip vpn-instance [ instance-name vpn-instance-name ]` - 显示VPN实例信息
- `display ip vpn-instance instance-name vpn-instance-name [ verbose ]` - 显示VPN实例详细信息

**SRv6 Locator相关**:
- `display segment-routing ipv6 locator [ locator-name ]` - 显示SRv6 Locator信息
- `display segment-routing ipv6 locator-statistics [ locator-name ]` - 显示SRv6 Locator统计信息

**SRv6 Local SID相关**:
- `display segment-routing ipv6 local-sid [ ipv6-address ] [ vpn-instance vpn-instance-name ]` - 显示SRv6本地SID信息
- `display segment-routing ipv6 local-sid statistics` - 显示SRv6本地SID统计信息

**路由相关**:
- `display ipv6 routing-table vpn-instance vpn-instance-name [ ipv6-address [ prefix-length ] ]` - 显示VPN实例IPv6路由表
- `display ipv6 routing-table protocol bgp vpn-instance vpn-instance-name` - 显示VPN实例BGP路由
- `display bgp ipv6 vpnv6 routing-table vpn-instance vpn-instance-name` - 显示BGP VPNv6路由表

**BGP相关**:
- `display bgp ipv6 vpn-instance vpn-instance-name peer [ ipv6-address [ verbose ] ]` - 显示VPN实例IPv6 BGP对等体
- `display bgp ipv6 vpnv6 peer [ ipv6-address [ verbose ] ]` - 显示BGP VPNv6对等体

**FIB相关**:
- `display fib ipv6 vpn-instance vpn-instance-name [ ipv6-address [ prefix-length ] ]` -显示VPN实例IPv6 FIB表
- `display ipv6 fib vpn-instance vpn-instance-name` - 显示VPN实例IPv6转发信息表

**典型验证流程**:

```bash
# 第1层：配置验证
display ip vpn-instance  # 查看所有VPN实例
  # 关键字段：
  # - VPN Instance Name: VPN实例名称
  # - Route Distinguisher (RD): 路由标识符
  #   - 格式：AS号:NN 或 IP地址:NN
  # - VPN ID: VPN标识符
  # - Address family: 地址族（IPv4/IPv6）
  # - Create time: 创建时间
  # - Interfaces: 绑定到此VPN实例的接口列表
  # 来源: MPLS L3VPN命令文档

display ip vpn-instance instance-name vpn1 verbose  # 查看VPN实例详细信息
  # 关键字段：
  # - Route Distinguisher: 路由标识符（格式：AS号:NN 或 IP:NN）
  # - VPN ID: VPN标识符
  # - Description: 描述信息
  # - Interfaces: 绑定的接口列表
  # - TTL-mode: TTL模式（pipe/uniform/short-pipe）
  # - Export VPN Targets: 导出的VPN Target属性
  # - Import VPN Targets: 导入的VPN Target属性
  # - Export Route Policy: 导出路由策略
  # - Import Route Policy: 导入路由策略
  # - Tunnel Policy: 隧道策略
  # 来源: MPLS L3VPN命令文档（VPN实例配置）

# 第2层：Locator验证
display segment-routing ipv6 locator  # 查看SRv6 Locator信息
  # 关键字段：
  # - Locator name: Locator名称
  # - IPv6 prefix: IPv6前缀
  # - Prefix length: 前缀长度
  # - Static length: 静态SID长度（比特）
  # - Args length: 参数长度（比特）
  # - Common prefix length: 公共前缀长度
  # - Algorithm: 算法标识
  # - Static SID start/end: 静态SID起始/结束范围
  # - Auto SID start/end: 自动分配SID起始/结束范围
  # 来源: SRv6命令.md 第5790-5900行

display segment-routing ipv6 locator LOC1  # 查看指定Locator详细信息
  # 关键字段：
  # - Locator name: Locator名称
  # - Flag(A): 标志位
  # - IPv6 prefix: IPv6前缀
  # - Prefix length: 前缀长度
  # - Static length: 静态部分长度
  # - Args length: 参数部分长度
  # - Algorithm: 算法（0表示SPF算法）
  # 来源: SRv6命令.md 第5790-5900行

# 第3层：路由验证
display ipv6 routing-table vpn-instance vpn1  # 查看VPN实例IPv6路由表
  # 关键字段：
  # - Destination: 目的IPv6地址
  # - Prefix length: 前缀长度
  # - Protocol: 路由协议（BGP/Static/OSPFv3等）
  # - NextHop: 下一跳IPv6地址
  # - Interface: 出接口
  # - Preference: 路由优先级
  # - State: 路由状态（Active/Inactive）
  # 来源: IPv6路由命令文档

display bgp ipv6 vpnv6 routing-table vpn-instance vpn1  # 查看BGP VPNv6路由表
  # 关键字段：
  # - BGP router ID: BGP路由器ID
  # - Route Distinguisher: 路由标识符
  # - Network: 目的IPv6地址
  # - Prefix length: 前缀长度
  # - NextHop: 下一跳IPv6地址
  # - LocPrf: 本地优先级
  # - Pref: 路由优先级
  # - Label: MPLS标签（SRv6 SID）
  # 来源: BGP命令文档（VPNv6地址族）

display segment-routing ipv6 local-sid vpn-instance vpn1  # 查看VPN实例的本地SID
  # 关键字段：
  # - SID: SRv6 SID标识
  # - VPN Instance: 所属VPN实例
  # - Type: SID类型（End/End.X/End.DT等）
  # - Function: SID功能类型
  # - Forwarding information: 转发信息
  # 来源: SRv6命令.md 第4026-4100行

# 第4层：FIB验证
display fib ipv6 vpn-instance vpn1  # 查看VPN实例IPv6 FIB表
  # 关键字段：
  # - Destination: 目的IPv6地址
  # - Prefix length: 前缀长度
  # - NextHop: 下一跳IPv6地址
  # - Flag: 路由标志
  # - OutInterface: 出接口
  # - Tunnel ID: 隧道标识符
  # 来源: IPv6 FIB命令文档

# 第3层：流量验证
# 使用测试仪发送L3VPN流量，验证基于SRv6的L3VPN功能
# 步骤1：从测试仪发送跨VPN的流量
#   期望：发送1000帧
# 步骤2：验证L3VPN路由和转发
#   期望：跨VPN流量正常转发
```

### 2. BGP基础配置

**验证层次**: 配置验证 → 协议状态验证 → 路由验证 → FIB验证 → 流量验证

**资料来源**: `/home/h16540/project/press资料/ROUTE/07-BGP基础/`

**验证命令**:

**BGP对等体相关**:
- `display bgp peer [ipv4|ipv6] [vpn-instance vpn-instance-name] [ipv4-address|group-name group-name] [log-info|verbose]` - 显示BGP对等体状态和统计信息
- `display bgp peer ipv4 unicast [vpn-instance vpn-instance-name] [verbose]` - 显示BGP IPv4单播对等体信息
- `display bgp peer ipv6 unicast [vpn-instance vpn-instance-name] [verbose]` - 显示BGP IPv6单播对等体信息
- `display bgp summary [ipv4|ipv6] [vpn-instance vpn-instance-name]` - 显示BGP会话摘要信息

**BGP路由表相关**:
- `display bgp routing-table ipv4 [unicast] [vpn-instance vpn-instance-name]` - 显示BGP IPv4单播路由信息
- `display bgp routing-table ipv4 [unicast] [vpn-instance vpn-instance-name] ipv4-address [mask-length|mask] [advertise-info|as-path|community|cluster-list|ext-community]` - 显示指定路由的详细信息
- `display bgp routing-table ipv4 [unicast] peer {ipv4-address|ipv6-address} {advertised-routes|received-routes|accepted-routes|not-accepted-routes} [ipv4-address [mask-length|mask]] [verbose|statistics]` - 显示向/从指定对等体发布/接收的路由
- `display bgp routing-table ipv4 [unicast] [statistics] [community|ext-community|large-community]` - 显示具有特定属性的BGP路由
- `display bgp routing-table ipv6 [unicast] [vpn-instance vpn-instance-name]` - 显示BGP IPv6单播路由信息
- `display bgp routing-table ipv6 [unicast] peer {ipv4-address|ipv6-address} {advertised-routes|received-routes} [ipv6-address [prefix-length]] [verbose|statistics]` - 显示向/从指定对等体发布/接收的IPv6路由

**BGP其他命令**:
- `display bgp instance-info` - 显示BGP实例信息
- `display bgp network [ipv4|ipv6] [vpn-instance vpn-instance-name]` - 显示BGP网络配置
- `display bgp paths [ipv4|ipv6] [vpn-instance vpn-instance-name]` - 显示BGP路径信息

**典型验证流程**:

```bash
# 第1层：配置验证
display bgp instance-info  # 查看BGP实例信息
  # 关键字段：
  # - Instance Name: BGP实例名称
  # - Total number of peers: 对等体总数
  # - Router ID: 路由器ID
  # - Local AS: 本地AS号
  # 来源: BGP基础命令.md 第3746-3799行

# 第2层：协议状态验证
display bgp peer ipv4  # 查看BGP IPv4对等体简要信息
  # 关键字段：
  # - BGP local router ID: 本地路由器ID
  # - Local AS number: 本地AS号
  # - Total number of peers: 对等体总数
  # - Peers in established state: 处于Established状态的对等体数
  # - Peer: 对等体的IPv4/IPv6地址
  # - AS: 对等体所在的AS号
  # - MsgRcvd: 从对等体接收的消息数目
  # - MsgSent: 向对等体发送的消息数目
  # - OutQ: 等待发往对等体的消息数目
  # - PrefRcv: 从对等体接收到的加入到本地BGP路由表中的前缀数目
  # - Up/Down: BGP会话处于当前状态的时长
  # - State: 本地路由器与该对等体之间BGP会话的当前状态
  # 来源: BGP基础命令.md 第3987-4500行

display bgp peer ipv4 verbose  # 查看BGP IPv4对等体详细信息
  # 来源: 命令.md
  # 额外关键字段：
  # - BGP version: BGP版本号（4）
  # - BGP state: BGP状态
  # - Peer groups: 对等体组
  # - Hold time: 保持定时器
  # - Keepalive interval: 保活间隔
  # - Minimum advertisement interval: 最小通告间隔
  # - Peer preferred value: 对等体的首选值
  # - Negotiated hold time: 协商的保持时间
  # - Received: 总共接收的消息数（Opens/Updates/Notifications/Keepalives）
  # - Sent: 总共发送的消息数（Opens/Updates/Notifications/Keepalives）
  # - Last reset: 上次复位时间
  # - Port: 对等体端口号
  # - Configured: 活动配置的连接时间
  # - Last keepalive timer: 上次保活时间
  # 来源: BGP基础命令.md 第3987-4500行

display bgp summary ipv4  # 查看BGP会话摘要
  # 关键字段：
  # - BGP router ID: BGP路由器ID
  # - Local AS: 本地AS号
  # - Total number of peers: 对等体总数
  # - Peers in established state: 处于Established状态的对等体数
  # 来源: BGP基础命令.md 第10658-10748行

# 第3层：路由验证
display bgp routing-table ipv4  # 查看BGP IPv4单播路由信息
  # 关键字段：
  # - Total number of routes: 路由总数
  # - BGP local router ID: 本地路由器ID
  # - Status codes: 路由状态码
  #   - * - valid: 有效路由
  #   - > - best: 最佳路由
  #   - d - dampened: 被抑制的路由
  #   - h - history: 历史路由
  #   - s - suppressed: 被抑制的路由
  #   - S - Stale: 过期路由
  #   - i - internal: 内部路由
  #   - e - external: 外部路由
  #   - a -- additional-path: 附加路径
  # - Origin: 路由来源
  #   - i - IGP: 路由产生于本AS内
  #   - e - EGP: 路由通过EGP学到的
  #   - ? - incomplete: 路由来源不完整
  # - Network: 目的网络地址
  # - NextHop: 下一跳地址
  # - MED: 多出口鉴别器
  # - LocPrf: 本地优先级
  # - PrefVal: 首选值
  # - Path/Ogn: AS路径/路由来源
  # 来源: BGP基础命令.md 第7576-8680行

display bgp routing-table ipv4 ipv4-address mask-length  # 查看指定路由的详细信息
  # 来源: 命令.md
  # 额外关键字段：
  # - Paths: 路由数信息（available/best）
  # - Imported route: 该路由为引入的路由
  # - Original nexthop: 路由的原始下一跳地址
  # - OutLabel: 路由的出标签值
  # - Out interface: 路由下一跳对应的出接口信息
  # - Route age: 路由最后一次更新到目前持续的时间
  # - AS-path: 路由的AS_PATH属性
  # - Community: 路由的团体属性
  # - Ext-Community: 路由的扩展团体属性
  # - Origin: 路由信息的来源（igp/egp/incomplete）
  # 来源: BGP基础命令.md 第7576-8680行

display bgp routing-table ipv4 peer ipv4-address received-routes  # 查看从指定对等体接收的路由
  # 关键字段：
  # - Total number of routes: 路由总数
  # - Network/NextHop/MED/LocPrf/PrefVal/Path/Ogn: 同上
  # 来源: BGP基础命令.md 第7576-8680行

display bgp routing-table ipv4 peer ipv4-address advertised-routes  # 查看向指定对等体发布的路由
  # 关键字段：同上
  # 来源: BGP基础命令.md 第7576-8680行

display bgp routing-table ipv4 statistics  # 查看BGP路由统计信息
  # 关键字段：
  # - Total number of routes: 路由总数
  # 来源: BGP基础命令.md 第7576-8680行

# 第4层：FIB验证
display fib   # 验证BGP路由是否下发到FIB表
  # 来源: 命令.md
  # 验证BGP路由是否成功下发到FIB表用于转发

# 第5层：流量验证
# 使用测试仪发送L3流量，验证BGP路由转发
# 步骤1：从测试仪Port1发送L3流量到BGP路由的目的网络
#   期望：发送1000帧
# 步骤2：在测试仪Port2验证流量接收
#   期望：接收≥1000帧，丢包率<1%
```

**说明**:
- 所有命令和字段描述均来自H3C官方文档（BGP基础命令.md）
- BGP基础配置的验证重点是**对等体状态**和**路由表信息**
- 关键字段与官方命令回显完全对应
- 支持IPv4和IPv6单播路由验证

### 53. EVPN L3VPN over SRv6配置
53. EVPN L3VPN over SRv6配置

**验证层次**: 配置验证 → EVPN实例验证 → IP VPN验证 → 路由验证 → 流量验证

**资料来源**: `/home/h16540/project/press资料/ROUTE/07-EVPN L3VPN over SRv6/`

**验证命令**:

**EVPN实例相关**:
- `display evpn vpn-instance [ vpn-instance-id ]` - 显示EVPN实例信息
- `display evpn vpn-instance vpn-instance-id [ verbose ]` - 显示EVPN实例详细信息

**IP VPN实例相关**:
- `display ip vpn-instance [ instance-name vpn-instance-name ]` - 显示IP VPN实例信息
- `display ip vpn-instance instance-name vpn-instance-name [ verbose ]` - 显示IP VPN实例详细信息

**BGP EVPN相关**:
- `display bgp l2vpn evpn peer [ ipv4-address [ verbose ] ]` - 显示BGP EVPN对等体信息
- `display bgp l2vpn evpn routing-table [ destination-mac mac-address ]` - 显示BGP EVPN路由表
- `display bgp l2vpn evpn ip-prefix [ ipv4-address [ mask-length ] ]` - 显示EVPN IP前缀路由

**SRv6相关**:
- `display segment-routing ipv6 locator [ locator-name ]` - 显示SRv6 Locator信息
- `display segment-routing ipv6 local-sid [ ipv6-address ]` - 显示SRv6本地SID信息

**路由相关**:
- `display ip routing-table vpn-instance vpn-instance-name` - 显示VPN实例IPv4路由表
- `display bgp vpnv4 routing-table vpn-instance vpn-instance-name` - 显示BGP VPNv4路由表

**典型验证流程**:

```bash
# 第1层：EVPN实例验证
display evpn vpn-instance  # 查看EVPN实例信息
  # 关键字段：
  # - VPN Instance ID: EVPN实例标识符
  # - VXLAN ID: VXLAN标识符（VNI）
  # - RD: 路由标识符（Route Distinguisher）
  # - Export VPN Target: 导出的VPN Target属性
  # - Import VPN Target: 导入的VPN Target属性
  # 来源: EVPN命令文档

display evpn vpn-instance 1 verbose  # 查看EVPN实例详细信息
  # 关键字段：
  # - VPN Instance ID: EVPN实例ID
  # - VXLAN ID: VNI值
  # - RD: 路由标识符
  # - VSI Name: 关联的VSI名称
  # - Export Target: 导出RT
  # - Import Target: 导入RT
  # 来源: EVPN命令文档

# 第2层：IP VPN实例验证
display ip vpn-instance  # 查看所有IP VPN实例
  # 关键字段：
  # - VPN Instance Name: VPN实例名称
  # - Route Distinguisher: RD值
  # - Address family: 地址族（IPv4/IPv6）
  # - Interfaces: 绑定的接口
  # 来源: MPLS L3VPN命令文档

# 第3层：BGP EVPN路由验证
display bgp l2vpn evpn peer  # 查看BGP EVPN对等体
  # 关键字段：
  # - BGP Peer: BGP对等体IP地址
  # - State: 对等体状态（Established期望/Active异常）
  # - Up for: 会话建立时长
  # - Prefix received: 接收的前缀数
  # - Prefix advertised: 通告的前缀数
  # 来源: BGP命令文档（EVPN地址族）

display bgp l2vpn evpn ip-prefix  # 查看EVPN IP前缀路由
  # 关键字段：
  # - EVPN IP Prefix: EVPN IP前缀路由
  # - IP Prefix: IP前缀地址
  # - Prefix Length: 前缀长度
  # - NextHop: 下一跳IP地址
  # - Label: MPLS标签或SRv6 SID
  # - RD: 路由标识符
  # 来源: BGP命令文档（EVPN IP前缀路由）

# 第4层：路由验证
display ip routing-table vpn-instance vpn1  # 查看VPN实例路由表
  # 关键字段：
  # - Destination: 目的IP地址
  # - Mask: 子网掩码
  # - Protocol: 路由协议（BGP/Static等）
  # - NextHop: 下一跳地址
  # - Interface: 出接口
  # 来源: IP路由命令文档

display segment-routing ipv6 local-sid  # 查看SRv6本地SID
  # 关键字段：
  # - SID: SRv6 SID地址
  # - Type: SID类型（End/End.DT/End.DX等）
  # - VPN Instance: 关联的VPN实例
  # 来源: SRv6命令.md

# 第3层：流量验证
# 使用测试仪发送L3VPN流量，验证基于SRv6的L3VPN功能
# 步骤1：从测试仪发送跨VPN的流量
#   期望：发送1000帧
# 步骤2：验证L3VPN路由和转发
#   期望：跨VPN流量正常转发
```

### 54. 组播VXLAN配置
54. 组播VXLAN配置

**验证层次**: 配置验证 → 组播组验证 → VNI验证 → 流量验证

**资料来源**: `/home/h16540/project/press资料/ROUTE/07-组播VXLAN/`

**验证命令**:

**VXLAN隧道相关**:
- `display vxlan tunnel [ vxlan-id vxlan-id ]` - 显示VXLAN隧道信息

**组播相关**:
- `display igmp-snooping vlan vlan-id [ verbose ]` - 显示VLAN的IGMP Snooping信息
- `display igmp-snooping vsi vsi-name [ verbose ]` - 显示VSI的IGMP Snooping信息
- `display multicast mac-address [ vlan vlan-id | vsi vsi-name ]` - 显示组播MAC地址表

**VNI相关**:
- `display vxlan vni [ vni vni-value ] [ verbose ]` - 显示VNI信息

**VSI相关**:
- `display l2vpn vsi [ vsi-name vsi-name ] [ verbose ]` - 显示VSI信息

**典型验证流程**:

```bash
# 第1层：组播组验证
display igmp-snooping vlan 10  # 查看VLAN的IGMP Snooping信息
  # 关键字段：
  # - VLAN: VLAN ID
  # - IGMP Snooping: IGMP Snooping状态（Enable/Disable）
  # - Version: IGMP版本（v1/v2/v3）
  # - Group address: 组播组地址
  # - Member ports: 成员端口列表
  # 来源: IGMP Snooping命令文档

display multicast mac-address vlan 10  # 查看VLAN组播MAC地址表
  # 关键字段：
  # - Multicast MAC: 组播MAC地址
  # - VLAN: 所属VLAN
  # - Ports: 成员端口列表
  # 来源: 组播命令文档

# 第2层：VNI验证
display vxlan vni 1000 verbose  # 查看VNI详细信息
  # 关键字段：
  # - VNI: VXLAN网络标识符
  # - VXLAN Tunnel: 关联的VXLAN隧道
  # - Multicast Group: 组播组地址
  # 来源: VXLAN命令文档

display l2vpn vsi  # 查看VSI信息
  # 关键字段：
  # - VSI Name: VSI名称
  # - VXLAN ID: VNI值
  # 来源: L2VPN命令文档

# 第3层：组播流量验证
# 使用测试仪发送组播流量，验证组播VXLAN功能
# 步骤1：从测试仪发送组播流量
#   期望：发送组播报文
# 步骤2：验证组播VXLAN转发
#   期望：组播流量正确转发到接收者
```

### 50. BGP高级配置
50. BGP高级配置

**验证层次**: 配置验证 → 对等体验证 → 路由验证 → FIB验证 → 流量验证

**资料来源**: `/home/h16540/project/press资料/ROUTE/08-BGP高级配置/`

**验证命令**:

**BGP对等体相关**:
- `display bgp peer [ ipv4 [ vpn-instance vpn-instance-name ] | ipv6 [ vpn-instance vpn-instance-name ] ] [ ipv4-address | ipv6-address | group-name group-name ] [ log-info | verbose ]` - 显示BGP对等体信息
- `display bgp peer ipv4 unicast [ vpn-instance vpn-instance-name ] [ verbose ]` - 显示BGP IPv4单播对等体
- `display bgp peer ipv6 unicast [ vpn-instance vpn-instance-name ] [ verbose ]` - 显示BGP IPv6单播对等体
- `display bgp summary [ ipv4 | ipv6 ] [ vpn-instance vpn-instance-name ]` - 显示BGP会话摘要

**BGP路由相关**:
- `display bgp routing-table ipv4 [ unicast ] [ vpn-instance vpn-instance-name ]` - 显示BGP IPv4路由表
- `display bgp routing-table ipv6 [ unicast ] [ vpn-instance vpn-instance-name ]` - 显示BGP IPv6路由表
- `display bgp routing-table ipv4 unicast inlabel [ vpn-instance vpn-instance-name ]` - 显示IPv4入标签路由
- `display bgp routing-table ipv4 unicast outlabel [ vpn-instance vpn-instance-name ]` - 显示IPv4出标签路由
- `display bgp routing-table ipv6 unicast inlabel [ vpn-instance vpn-instance-name ]` - 显示IPv6入标签路由
- `display bgp routing-table ipv6 unicast outlabel [ vpn-instance vpn-instance-name ]` - 显示IPv6出标签路由

**BGP链路状态相关**:
- `display bgp link-state [ [ ipv4-address ] [ link-state-id ] ]` - 显示BGP LS信息
- `display bgp link-state segment-list [ [ ipv4-address ] [ link-state-id ] ]` - 显示BGP LS SID列表

**典型验证流程**:

```bash
# 第1层：对等体验证
display bgp peer ipv4  # 查看BGP IPv4对等体简要信息
  # 关键字段：
  # - BGP local router ID: 本地路由器ID
  # - Local AS: 本地AS号
  # - BGP Peer: 对等体IP地址
  # - Remote AS: 对等体AS号
  # - Type: 对等体类型（EBGP/IBGP）
  # - State: 对等体状态（Established期望）
  # 来源: BGP高级命令.md

display bgp peer ipv4 verbose  # 查看BGP对等体详细信息
  # 关键字段：
  # - BGP Peer: 对等体IP地址
  # - Remote AS: 远端AS号
  # - Type: 对等体类型
  # - State: 会话状态
  # - Peer hold time: 保持时间
  # - Keepalive interval: 保活间隔
  # - Received/Sent: 接收/发送的消息数
  # 来源: BGP高级命令.md

# 第2层：路由验证
display bgp routing-table ipv4 unicast  # 查看IPv4单播路由表
  # 关键字段：
  # - Total number of routes: 路由总数
  # - BGP local router ID: 路由器ID
  # - Network: 目的网络地址
  # - NextHop: 下一跳地址
  # - MED: 多出口鉴别器
  # - LocPrf: 本地优先级
  # 来源: BGP高级命令.md

display bgp routing-table ipv4 unicast inlabel  # 查看IPv4入标签
  # 关键字段：
  # - Network: 目的网络
  # - Mask: 掩码
  # - Label: 入标签
  # - NextHop: 下一跳
  # 来源: BGP高级命令.md

# 第3层：BGP LS验证
display bgp link-state  # 查看BGP LS信息
  # 关键字段：
  # - Node: 节点信息
  # - Link: 链路信息
  # - Prefix: 前缀信息
  # 来源: BGP高级命令.md

# 第5层：流量验证
# 使用测试仪发送L3流量，验证BGP高级配置的路由转发
# 步骤1：从测试仪Port1发送L3流量到BGP路由的目的网络
#   期望：发送1000帧
# 步骤2：在测试仪Port2验证流量接收
#   期望：接收≥1000帧，丢包率<1%
```

### 55. EVPN VPWS over SRv6配置
55. EVPN VPWS over SRv6配置

**验证层次**: 配置验证 → VPWS服务验证 → BGP EVPN验证 → SRv6验证 → 流量验证

**资料来源**: `/home/h16540/project/press资料/ROUTE/08-EVPN VPWS over SRv6/`

**验证命令**:

**VPWS服务相关**:
- `display evpn vpws [ service-id service-id ]` - 显示EVPN VPWS服务信息
- `display evpn vpws service-id service-id [ verbose ]` - 显示VPWS服务详细信息

**BGP EVPN相关**:
- `display bgp l2vpn evpn peer [ ipv4-address [ verbose ] ]` - 显示BGP EVPN对等体信息
- `display bgp l2vpn evpn routing-table` - 显示BGP EVPN路由表
- `display bgp l2vpn evpn vpws [ service-id service-id ]` - 显示EVPN VPWS路由

**SRv6相关**:
- `display segment-routing ipv6 locator [ locator-name ]` - 显示SRv6 Locator信息
- `display segment-routing ipv6 local-sid [ ipv6-address ]` - 显示SRv6本地SID信息

**AC相关**:
- `display evpn ac [ interface interface-type interface-number ]` - 显示EVPN AC信息

**典型验证流程**:

```bash
# 第1层：VPWS服务验证
display evpn vpws  # 查看VPWS服务信息
  # 关键字段：
  # - Service ID: VPWS服务ID
  # - VPWS ID: VPWS标识符
  # - Service Type: 服务类型
  # - AC1: 接入电路1信息
  # - AC2: 接入电路2信息
  # - State: 服务状态（Up/Down）
  # 来源: EVPN VPWS命令文档

display evpn vpws service-id 10 verbose  # 查看VPWS服务详细信息
  # 关键字段：
  # - Service ID: 服务ID
  # - VPWS ID: VPWS标识
  # - AC: AC接口列表
  # - Local SID: 本地SRv6 SID
  # - Remote SID: 远端SRv6 SID
  # 来源: EVPN VPWS命令文档

# 第2层：BGP EVPN验证
display bgp l2vpn evpn peer  # 查看BGP EVPN对等体
  # 关键字段：
  # - BGP Peer: 对等体IP地址
  # - State: 状态（Established期望）
  # - Prefix received: 接收的前缀数
  # 来源: BGP命令文档（EVPN地址族）

display bgp l2vpn evpn vpws service-id 10  # 查看VPWS路由
  # 关键字段：
  # - Service ID: VPWS服务ID
  # - VPWS ID: VPWS标识
  # - NextHop: 下一跳地址
  # - Label/SID: 标签或SID
  # 来源: BGP命令文档

# 第3层：SRv6验证
display segment-routing ipv6 locator  # 查看Locator信息
  # 关键字段：
  # - Locator name: Locator名称
  # - IPv6 prefix: IPv6前缀
  # - Prefix length: 前缀长度
  # 来源: SRv6命令.md

display segment-routing ipv6 local-sid  # 查看本地SID
  # 关键字段：
  # - SID: SRv6 SID
  # - Type: SID类型（End.DX2等）
  # 来源: SRv6命令.md

# 第3层：流量验证
# 使用测试仪发送流量，验证EVPN VPWS功能
# 步骤1：从测试仪发送VPWS伪线流量
#   期望：发送1000帧
# 步骤2：验证VPWS伪线建立
#   期望：display evpn vpws显示伪线已建立
```

### 56. EVPN VPLS over SRv6配置
56. EVPN VPLS over SRv6配置

**验证层次**: 配置验证 → VSI验证 → BGP EVPN验证 → SRv6验证 → 流量验证

**资料来源**: `/home/h16540/project/press资料/ROUTE/09-EVPN VPLS over SRv6/`

**验证命令**:

**VSI相关**:
- `display l2vpn vsi [ vsi-name vsi-name ] [ verbose ]` - 显示VSI信息
- `display l2vpn vpls [ peer peer-ip-id vsi vsi-name ]` - 显示VPLS信息

**BGP EVPN相关**:
- `display bgp l2vpn evpn peer [ ipv4-address [ verbose ] ]` - 显示BGP EVPN对等体信息
- `display bgp l2vpn evpn routing-table` - 显示BGP EVPN路由表

**SRv6相关**:
- `display segment-routing ipv6 locator [ locator-name ]` - 显示SRv6 Locator信息
- `display segment-routing ipv6 local-sid [ ipv6-address ]` - 显示SRv6本地SID信息

**MAC地址相关**:
- `display mac-address vsi vsi-name` - 显示VSI的MAC地址表

**典型验证流程**:

```bash
# 第1层：VSI验证
display l2vpn vsi  # 查看VSI信息
  # 关键字段：
  # - VSI Name: VSI名称
  # - VSI ID: VSI标识符
  # - VSI State: VSI状态（Up/Down）
  # - VXLAN ID: 关联的VXLAN ID
  # 来源: L2VPN命令文档

display l2vpn vsi VPWS1 verbose  # 查看VSI详细信息
  # 关键字段：
  # - VSI Name: VSI名称
  # - VSI ID: VSI标识
  # - VPLS ID: VPLS标识
  # - VSI Description: VSI描述
  # - Peers: VPLS对等体列表
  # 来源: L2VPN命令文档

# 第2层：BGP EVPN验证
display bgp l2vpn evpn peer  # 查看BGP EVPN对等体
  # 关键字段：
  # - BGP Peer: 对等体IP地址
  # - State: 状态（Established期望）
  # - Prefix received: 接收的前缀数
  # 来源: BGP命令文档（EVPN地址族）

# 第3层：SRv6验证
display segment-routing ipv6 locator  # 查看Locator信息
  # 关键字段：
  # - Locator name: Locator名称
  # - IPv6 prefix: IPv6前缀
  # 来源: SRv6命令.md

# 第4层：MAC地址验证
display mac-address vsi VPLS1  # 查看VSI的MAC地址表
  # 关键字段：
  # - MAC Address: MAC地址
  # - VSI: 所属VSI
  # - Link Type: 链路类型（动态/静态）
  # 来源: MAC地址表命令文档

# 第3层：流量验证
# 使用测试仪发送流量，验证EVPN VPLS功能
# 步骤1：从测试仪发送VPLS流量
#   期望：发送1000帧
# 步骤2：验证VPLS实例和转发
#   期望：VPLS实例建立，流量正常转发
```

### 7. MPLS L3VPN配置
7. MPLS L3VPN配置

**验证层次**: 配置验证 → 路由发布验证 → 路由接收验证 → FIB验证 → 流量验证

**资料来源**: `/home/h16540/project/press资料/ROUTE/09-MPLS L3VPN/`

**验证命令**:
- `display ip vpn-instance [instance-name vpn-instance-name]` - 显示VPN实例信息
- `display bgp routing-table vpnv4 [vpn-instance vpn-instance-name]` - 显示BGP VPNv4路由
- `display bgp routing-table ipv4 unicast inlabel` - 显示BGP IPv4入标签
- `display bgp routing-table ipv4 unicast outlabel` - 显示BGP IPv4出标签
- `display ip routing-table vpn-instance vpn-instance-name` - 显示VPN实例路由表
- `display fib vpn-instance vpn-instance-name` - 显示VPN实例FIB表
- `display mpls ldp vpn` - 显示LDP VPN信息
- `display mpls lsp vpn` - 显示MPLS LSP VPN信息

**典型验证流程**:
```bash
# 第1层：配置验证
display ip vpn-instance  # 查看所有VPN实例
  # 关键字段：
  # - VPN-Instance Name: VPN实例名称
  # - RD: 路由标识符（Route Distinguisher）
  # - Address family: 地址族（IPv4/IPv6）
  # - Create time: 创建时间
  # 来源: MPLS L3VPN命令.md 第2647-2917行

display ip vpn-instance instance-name vpn1  # 查看指定VPN实例详细信息
  # 关键字段：
  # - Route Distinguisher: 路由标识符（格式：AS号:NN 或 IP:NN）
  # - VPN ID: VPN标识符
  # - Description: 描述信息
  # - Interfaces: 绑定的接口列表
  # - TTL-mode: TTL模式（pipe/uniform/short-pipe）
  # - Export VPN Targets: 导出的VPN Target属性
  # - Import VPN Targets: 导入的VPN Target属性
  # - Export Route Policy: 导出路由策略
  # - Import Route Policy: 导入路由策略
  # - Tunnel Policy: 隧道策略
  # 来源: MPLS L3VPN命令.md 第2647-2917行

# 第2层：路由发布验证
display bgp routing-table vpnv4  # 查看BGP VPNv4路由表
  # 关键字段：
  # - BGP router ID: BGP路由器ID
  # - Route Distinguisher: 路由标识符
  # - Network: 目的网络地址
  # - Mask: 掩码长度
  # - NextHop: 下一跳地址
  # - LocPrf: 本地优先级
  # - Pref: 路由优先级
  # - Label: MPLS标签
  # 来源: MPLS L3VPN命令.md 第1079-2287行

display bgp routing-table ipv4 unicast inlabel  # 查看入标签信息
  # 关键字段：
  # - Network: 目的网络地址
  # - Mask: 掩码
  # - Label: 入标签
  # - VPN Instance: VPN实例名称
  # 来源: MPLS L3VPN命令.md 第865-972行

display bgp routing-table ipv4 unicast outlabel  # 查看出标签信息
  # 关键字段：
  # - Network: 目的网络地址
  # - Mask: 掩码
  # - Label: 出标签
  # - NextHop: 下一跳地址
  # 来源: MPLS L3VPN命令.md 第973-1078行

# 第3层：路由接收验证
display ip routing-table vpn-instance vpn1  # 查看VPN实例路由表
  # 关键字段：
  # - Destination: 目的地址
  # - Mask: 子网掩码
  # - Protocol: 路由协议（BGP/Static/OSPF等）
  # - Preference: 路由优先级
  # - NextHop: 下一跳地址
  # - Interface: 出接口
  # 来源: MPLS L3VPN命令.md（路由相关命令）

display mpls ldp vpn  # 查看LDP VPN信息
  # 关键字段：
  # - VPN Instance: VPN实例名称
  # - LSP ID: LSP标识
  # - In Label: 入标签
  # - Out Label: 出标签
  # - NextHop: 下一跳地址
  # 来源: MPLS L3VPN命令.md（LDP相关命令）

# 第4层：FIB验证
display fib vpn-instance vpn1  # 查看VPN实例FIB表
  # 关键字段：
  # - Destination: 目的地址
  # - Mask: 子网掩码
  # - NextHop: 下一跳地址
  # - Flag: 路由标志
  # - OutInterface: 出接口
  # 来源: MPLS L3VPN命令.md（FIB相关命令）

# 第5层：流量验证
# 使用测试仪发送L3VPN流量，验证MPLS L3VPN转发
# 步骤1：从测试仪Port1（模拟CE1）发送流量到CE2网络
#   期望：发送1000帧
# 步骤2：在测试仪Port2（模拟CE2）验证流量接收
#   期望：接收≥1000帧，丢包率<1%
```

**说明**:
- 所有命令和字段描述均来自H3C官方文档
- MPLS L3VPN基于BGP扩展社区（VPN Target）进行路由发布和接收
- 支持多种RD格式（AS号:NN、IP:NN）
- 关键字段与官方命令回显完全对应

---

### 8. IPv6 MPLS L3VPN配置
8. IPv6 MPLS L3VPN配置

**验证层次**: 配置验证 → 路由发布验证 → 路由接收验证 → FIB验证 → 流量验证

**资料来源**: `/home/h16540/project/press资料/ROUTE/10-IPv6 MPLS L3VPN/`

**验证命令**:
- `display ip vpn-instance [instance-name vpn-instance-name]` - 显示VPN实例信息
- `display bgp routing-table vpnv6 [vpn-instance vpn-instance-name]` - 显示BGP VPNv6路由
- `display bgp routing-table vpnv6 inlabel` - 显示BGP VPNv6入标签
- `display bgp routing-table vpnv6 outlabel` - 显示BGP VPNv6出标签
- `display ipv6 routing-table vpn-instance vpn-instance-name` - 显示IPv6 VPN实例路由表
- `display ipv6 fib vpn-instance vpn-instance-name` - 显示IPv6 VPN实例FIB表
- `display mpls ldp ipv6 lsp` - 显示IPv6 MPLS LDP LSP信息
- `display ospfv3 sham-link` - 显示OSPFv3 Sham-Link信息

**典型验证流程**:
```bash
# 第1层：配置验证
display ip vpn-instance  # 查看所有VPN实例
  # 关键字段：
  # - VPN-Instance Name: VPN实例名称
  # - RD: 路由标识符（Route Distinguisher）
  # - Address family: 地址族（IPv6）
  # - Create time: 创建时间
  # 来源: IPv6 MPLS L3VPN命令.md（VPN实例相关命令）

display ip vpn-instance instance-name vpn1  # 查看指定VPN实例详细信息
  # 关键字段：
  # - Route Distinguisher: 路由标识符（格式：AS号:NN 或 IP:NN）
  # - VPN ID: VPN标识符
  # - Description: 描述信息
  # - Interfaces: 绑定的接口列表
  # - Export VPN Targets: 导出的VPN Target属性
  # - Import VPN Targets: 导入的VPN Target属性
  # 来源: IPv6 MPLS L3VPN命令.md（VPN实例相关命令）

# 第2层：路由发布验证
display bgp routing-table vpnv6  # 查看BGP VPNv6路由表
  # 关键字段：
  # - BGP router ID: BGP路由器ID
  # - Route Distinguisher: 路由标识符
  # - Network: 目的IPv6网络地址
  # - Prefix length: 前缀长度
  # - NextHop: 下一跳IPv6地址
  # - LocPrf: 本地优先级
  # - Pref: 路由优先级
  # - Label: MPLS标签
  # 来源: IPv6 MPLS L3VPN命令.md 第478-1575行

display bgp routing-table vpnv6 inlabel  # 查看入标签信息
  # 关键字段：
  # - Network: 目的IPv6网络地址
  # - Prefix length: 前缀长度
  # - Label: 入标签
  # - VPN Instance: VPN实例名称
  # 来源: IPv6 MPLS L3VPN命令.md 第1576-1691行

display bgp routing-table vpnv6 outlabel  # 查看出标签信息
  # 关键字段：
  # - Network: 目的IPv6网络地址
  # - Prefix length: 前缀长度
  # - Label: 出标签
  # - NextHop: 下一跳IPv6地址
  # 来源: IPv6 MPLS L3VPN命令.md 第1692-1810行

# 第3层：路由接收验证
display ipv6 routing-table vpn-instance vpn1  # 查看IPv6 VPN实例路由表
  # 关键字段：
  # - Destination: 目的IPv6地址
  # - Prefix length: 前缀长度
  # - Protocol: 路由协议（BGP/Static/OSPFv3等）
  # - Preference: 路由优先级
  # - NextHop: 下一跳IPv6地址
  # - Interface: 出接口
  # 来源: IPv6 MPLS L3VPN命令.md（路由相关命令）

display mpls ldp ipv6 lsp  # 查看IPv6 MPLS LDP LSP信息
  # 关键字段：
  # - LSP ID: LSP标识
  # - In Label: 入标签
  # - Out Label: 出标签
  # - NextHop: 下一跳IPv6地址
  # 来源: IPv6 MPLS L3VPN命令.md（LDP相关命令）

# 第4层：FIB验证
display ipv6 fib vpn-instance vpn1  # 查看IPv6 VPN实例FIB表
  # 关键字段：
  # - Destination: 目的IPv6地址
  # - Prefix length: 前缀长度
  # - NextHop: 下一跳IPv6地址
  # - Flag: 路由标志
  # - OutInterface: 出接口
  # 来源: IPv6 MPLS L3VPN命令.md（FIB相关命令）

# 第5层：流量验证
# 使用测试仪发送IPv6 L3VPN流量，验证IPv6 MPLS L3VPN转发
# 步骤1：从测试仪Port1（模拟CE1）发送IPv6流量到CE2网络
#   期望：发送1000帧
# 步骤2：在测试仪Port2（模拟CE2）验证流量接收
#   期望：接收≥1000帧，丢包率<1%
```

**说明**:
- 所有命令和字段描述均来自H3C官方文档
- IPv6 MPLS L3VPN基于BGP扩展社区（VPN Target）进行IPv6路由发布和接收
- 支持多种RD格式（AS号:NN、IP:NN）
- 关键字段与官方命令回显完全对应

---

### 31. 公网IP over SRv6配置
31. 公网IP over SRv6配置

**验证层次**: 配置验证 → 隧道状态验证 → 路由验证 → 流量验证

**资料来源**: `/home/h16540/project/press资料/ROUTE/10-公网IP over SRv6/`

**验证命令**:

- `display segment-routing ipv6 best-effort tunnel` - 显示SRv6 BE隧道信息
- `display segment-routing ipv6 best-effort tunnel [destination ipv6-address]` -显示指定目标的SRv6 BE隧道信息
- `display ipv6 routing-table protocol segment-routing` - 显示SRv6路由信息

**典型验证流程**:

```bash
# 第1层：配置验证
display segment-routing ipv6 best-effort tunnel  # 查看SRv6 BE隧道
  # 关键字段：
  # - Destination: 目的地址
  # - Out Interface: 出接口
  # - NextHop: 下一跳
  # - SID List: SID列表（为空或仅包含目的SID）
  # 来源: 命令.md

# 第2层：路由验证
display ipv6 routing-table protocol segment-routing  # 查看SRv6路由
  # 来源: 命令.md

# 第4层：流量验证
# 使用测试仪发送公网IP流量，验证公网IP over SRv6功能
# 步骤1：从测试仪发送公网IP流量
#   期望：发送1000帧
# 步骤2：验证SRv6封装和公网路由
#   期望：流量正确封装并转发
```

### 57. SRv6 OAM配置
57. SRv6 OAM配置

**验证层次**: 配置验证 → 连接验证 → 统计验证 → 流量验证

**资料来源**: `/home/h16540/project/press资料/ROUTE/11-SRv6 OAM/`

**验证命令**:

**SRv6 OAM连接相关**:
- `display segment-routing ipv6 oam connection [ [ ipv6-address ] [ vsi vsi-name ] [ count count ] ]` - 显示SRv6 OAM连接信息
- `display segment-routing ipv6 oam connection statistics [ ipv6-address ]` - 显示SRv6 OAM连接统计信息

**SRv6 OAM统计相关**:
- `display segment-routing ipv6 oam statistics [ ipv6-address ]` - 显示SRv6 OAM统计信息
- `display segment-routing ipv6 oam packet-loss [ ipv6-address ]` - 显示SRv6 OAM丢包统计

**典型验证流程**:

```bash
# 第1层：配置验证
display segment-routing ipv6 oam connection  # 查看SRv6 OAM连接信息
  # 关键字段：
  # - Source IPv6 Address: 源IPv6地址
  # - Destination IPv6 Address: 目的IPv6地址
  # - VSI: VSI名称（如果有）
  # - State: 连接状态（Active/Inactive）
  # 来源: SRv6 OAM命令.md

# 第2层：连接验证
display segment-routing ipv6 oam connection statistics  # 查看连接统计信息
  # 关键字段：
  # - Sent packets: 发送的报文数
  # - Received packets: 接收的报文数
  # - Lost packets: 丢失的报文数
  # 来源: SRv6 OAM命令.md

# 第4层：流量验证
# 使用测试仪发送OAM报文，验证SRv6 OAM功能
# 步骤1：从测试仪发送SRv6 OAM报文
#   期望：发送OAM请求报文
# 步骤2：验证OAM会话和响应
#   期望：OAM会话建立，收到响应报文
```

### 20. OSPFv3配置
20. OSPFv3配置

**验证层次**: 配置验证 → 协议状态验证 → 路由验证 → FIB验证 → 流量验证

**资料来源**: `/home/h16540/project/press资料/ROUTE/12-OSPFv3/`

**验证命令**:

**OSPFv3基础相关**:
- `display ospfv3 [process-id]` - 显示OSPFv3进程信息
- `display ospfv3 statistics [process-id]` - 显示OSPFv3统计信息
- `display ospfv3 global-statistics [process-id]` - 显示OSPFv3全局统计信息
- `display ospfv3 [process-id] graceful-restart` - 显示OSPFv3 GR状态
- `display ospfv3 [process-id] non-stop-routing` - 显示OSPFv3 NSR状态

**OSPFv3接口相关**:
- `display ospfv3 interface [process-id]` - 显示OSPFv3接口信息

**OSPFv3邻居相关**:
- `display ospfv3 peer [process-id]` - 显示OSPFv3邻居信息
- `display ospfv3 peer statistics [process-id]` - 显示OSPFv3邻居统计信息

**OSPFv3 LSDB相关**:
- `display ospfv3 lsdb [process-id]` - 显示OSPFv3链路状态数据库

**OSPFv3路由相关**:
- `display ospfv3 routing [process-id]` - 显示OSPFv3内部路由信息
- `display ospfv3 nexthop [process-id]` - 显示OSPFv3下一跳信息

**OSPFv3ABR/ASBR相关**:
- `display ospfv3 abr-asbr [process-id]` - 显示ABR和ASBR信息
- `display ospfv3 abr-summary [process-id]` - 显示ABR摘要信息
- `display ospfv3 asbr-summary [process-id]` - 显示ASBR摘要信息

**OSPFv3其他相关**:
- `display ospfv3 [process-id] event-log {lsa-flush|peer|spf}` - 显示OSPFv3事件日志
- `display ospfv3 spf-tree [process-id]` - 显示OSPFv3 SPF树信息
- `display ospfv3 request-queue [process-id]` - 显示OSPFv3请求队列
- `display ospfv3 retrans-queue [process-id]` - 显示OSPFv3重传队列
- `display ospfv3 vlink [process-id]` - 显示OSPFv3虚链路信息

**OSPFv3 SRv6相关**:
- `display ospfv3 [process-id] segment-routing ipv6 capability` - 显示OSPFv3 SRv6能力信息
- `display ospfv3 [process-id] segment-routing ipv6 locator [ipv6-address prefix-length]` - 显示OSPFv3 SRv6定位器信息
- `display ospfv3 [process-id] srv6 tunnel [interface-number]` - 显示OSPFv3 SRv6隧道信息

**典型验证流程**:

```bash
# 第1层：配置验证
display ospfv3  # 查看OSPFv3进程配置信息
  # 关键字段：
  # - Process ID: 进程ID
  # - Router ID: 路由器ID
  # - Route type: 路由器类型（ASBR/ABR/Internal）
  # - Area count: 区域数量
  # - Up interfaces: UP状态的接口数量
  # - Full neighbors: Full状态邻居数量
  # 来源: OSPFv3命令.md

display ospfv3 interface  # 查看OSPFv3接口信息
  # 关键字段：
  # - Interface: 接口名称
  # - State: 接口状态（DR/BDR/Other/Down/Waiting）
  # - Process ID: OSPFv3进程ID
  # - Area: 所属区域
  # - Router ID: 路由器ID
  # - Network Type: 网络类型
  # - Cost: 开销值
  # - Priority: DR优先级
  # 来源: OSPFv3命令.md

# 第2层：协议状态验证
display ospfv3 peer  # 查看OSPFv3邻居信息
  # 关键字段：
  # - Peer: 邻居Router ID
  # - Area: 所属区域
  # - State: 邻居状态（Full/2-Way/Init/Down/Attempt/Exchange/Loading）
  # - Up time: 建立时长
  # - Adj: 是否完全邻接（Full）
  # 来源: OSPFv3命令.md

# 第3层：LSDB验证
display ospfv3 lsdb  # 查看OSPFv3链路状态数据库
  # 关键字段：
  # - Area: 区域ID
  # - Link State ID: 链路状态ID
  # - Adv Router: 通告路由器
  # - Sequence: 序列号
  # - Checksum: 校验和
  # - Age: 老化时间
  # 来源: OSPFv3命令.md

# 第4层：路由验证
display ospfv3 routing  # 查看OSPFv3内部路由表
  # 关键字段：
  # - Destination: 目的地址
  # - Prefix: 前缀长度
  # - Cost: 开销值
  # - NextHop: 下一跳地址
  # - Type: 路由类型（Intra/Inter/ASE1/ASE2/NSSA1/NSSA2）
  # 来源: OSPFv3命令.md

# 第5层：FIB验证
display ipv6 routing-table protocol ospfv3  # 查看RIB中的OSPFv3路由
  # 关键字段：
  # - Destination: 目的地址
  # - PrefixLength: 前缀长度
  # - NextHop: 下一跳地址
  # - Interface: 出接口
  # - Protocol: 路由协议（OSPFv3）
  # - Preference: 路由优先级
  # 来源: IPv6路由命令文档

# 第6层：流量验证
# 使用测试仪发送IPv6 L3流量，验证OSPFv3路由转发
# 步骤1：从测试仪Port1发送IPv6流量到OSPFv3路由的目的网络
#   期望：发送1000帧
# 步骤2：在测试仪Port2验证流量接收
#   期望：接收≥1000帧，丢包率<1%
```

### 58. SRv6 SFC配置
58. SRv6 SFC配置

**验证层次**: 配置验证 → SFP验证 → 流量验证

**资料来源**: `/home/h16540/project/press资料/ROUTE/12-SRv6 SFC/`

**验证命令**:

**SRv6 SFP相关**:
- `display segment-routing ipv6 sfc sfp [ sfp-id ]` - 显示SRv6 SFC服务功能链信息
- `display segment-routing ipv6 sfc sfp [ sfp-id ] verbose` - 显示SFP详细信息

**SRv6 SFC相关**:
- `display segment-routing ipv6 sfc flow [ flow-id ]` - 显示SRv6 SFC流信息
- `display segment-routing ipv6 sfc statistics [ sfp-id ]` - 显示SFC统计信息

**典型验证流程**:

```bash
# 第1层：SFP验证
display segment-routing ipv6 sfc sfp  # 查看SFP信息
  # 关键字段：
  # - SFP ID: 服务功能链标识符
  # - SFP Name: SFP名称
  # - State: SFP状态
  # 来源: SRv6 SFC命令.md

# 第4层：流量验证
# 使用测试仪发送流量，验证SRv6 SFC功能
# 步骤1：从测试仪发送SFC流量
#   期望：发送1000帧
# 步骤2：验证SFC路径和转发
#   期望：流量按照SFC路径转发
```

### 59. IPv6策略路由配置
59. IPv6策略路由配置

**验证层次**: 配置验证 → 策略验证 → 流量验证

**资料来源**: `/home/h16540/project/press资料/ROUTE/13-IPv6策略路由/`

**验证命令**:

**IPv6策略路由相关**:
- `display ipv6 policy-based-route [ policy-name policy-name ]` - 显示IPv6策略路由配置
- `display ipv6 policy-based-route setup { policy-name policy-name }` - 显示IPv6策略路由生效信息

**IPv6 PBR相关**:
- `display ipv6 policy-based-route interface interface-type interface-number [ slot slot-number ]` - 显示接口IPv6策略路由信息

**典型验证流程**:

```bash
# 第1层：配置验证
display ipv6 policy-based-route  # 查看IPv6策略路由配置
  # 关键字段：
  # - Policy Name: 策略名称
  # - Node: 节点编号
  # - Match-mode: 匹配模式（permit/deny）
  # 来源: IPv6策略路由命令.md

# 第2层：策略验证
display ipv6 policy-based-route setup  # 查看策略生效信息
  # 关键字段：
  # - Policy Name: 策略名称
  # - Interface: 应用接口
  # 来源: IPv6策略路由命令.md

# 第3层：流量验证
# 使用测试仪发送流量，验证IPv6策略路由功能
# 步骤1：从测试仪发送匹配策略的流量
#   期望：发送1000帧
# 步骤2：验证策略路由应用
#   期望：流量按照策略路由转发
```

### 60. SRv6网络切片配置
60. SRv6网络切片配置

**验证层次**: 配置验证 → 切片验证 → 流量验证

**资料来源**: `/home/h16540/project/press资料/ROUTE/13-SRv6网络切片/`

**验证命令**:

**SRv6切片相关**:
- `display segment-routing ipv6 slice [ slice-id ]` - 显示SRv6切片信息
- `display segment-routing ipv6 slice traffic-eng [ slice-id ]` - 显示SRv6切片流量工程信息

**典型验证流程**:

```bash
# 第1层：配置验证
display segment-routing ipv6 slice  # 查看SRv6切片信息
  # 关键字段：
  # - Slice ID: 切片ID
  # - Slice Name: 切片名称
  # - State: 切片状态
  # 来源: SRv6网络切片命令.md

# 第3层：流量验证
# 使用测试仪发送流量，验证SRv6网络切片功能
# 步骤1：从测试仪发送切片流量
#   期望：发送1000帧
# 步骤2：验证网络切片功能
#   期望：流量按照切片策略转发
```

### 61. 路由策略配置
61. 路由策略配置

**验证层次**: 配置验证 → 策略节点验证 → 应用验证 → 流量验证

**资料来源**: `/home/h16540/project/press资料/ROUTE/14-路由策略/`

**验证命令**:

**路由策略相关**:
- `display route-policy [ route-policy-name ]` - 显示路由策略信息
- `display route-policy statistics route-policy-name` - 显示路由策略统计信息

**典型验证流程**:

```bash
# 第1层：配置验证
display route-policy  # 查看所有路由策略
  # 关键字段：
  # - Policy name: 策略名称
  # - Node: 节点编号
  # - Match-mode: 匹配模式（permit/deny）
  # - Match clauses: 匹配条件
  # - Apply clauses: 应用动作
  # 来源: 路由策略命令.md

display route-policy statistics POLICY1  # 查看策略统计
  # 关键字段：
  # - Policy name: 策略名称
  # - Matched: 匹配次数
  # 来源: 路由策略命令.md

# 第2层：应用验证
display bgp routing-table ipv4 peer 1.1.1.1 advertised-routes route-policy POLICY1  # 查看应用策略后的路由
  # 关键字段：
  # - Network: 目的网络
  # - Mask: 掩码
  # 来源: BGP命令文档

# 第3层：流量验证
# 使用测试仪发送流量，验证IPv6策略路由功能
# 步骤1：从测试仪发送匹配策略的流量
#   期望：发送1000帧
# 步骤2：验证策略路由应用
#   期望：流量按照策略路由转发
```

---

## 直连路由验证（路由协议流量验证基础）

### 说明
**验证层次**: 直连路由验证 → 路由下一跳验证 → 流量转发验证

**资料来源**: 直连路由验证方案文档

**适用场景**:
- 3设备拓扑：DUT1 (Tester) --- DUT2 (中间设备) --- DUT3 (对等设备)
- 中间设备需要转发路由协议流量
- 路由协议的下一跳不是直连接口，而是通过直连路由可达

**验证命令**:

**直连路由相关**:
- `display ip routing-table protocol direct` - 显示直连路由表
- `display ipv6 routing-table protocol direct` - 显示IPv6直连路由表
- `display ip routing-table [ip-address [mask | mask-length ]] [longer-match ]` - 显示指定路由的详细信息

**路由下一跳验证**:
- `display ip routing-table [protocol protocol ] [destination-ip ]` - 显示路由表，查看下一跳
- `display fib [ip-address ]` - 显示FIB表，验证硬件转发
- `display arp [ip-address ]` - 显示ARP表，验证下一跳MAC地址解析

**典型验证流程**:

```bash
# 第1层：直连路由验证
display ip routing-table protocol direct  # 查看直连路由表
  # 关键字段：
  # - Destination: 目的网段（路由协议下一跳所在的网段）
  # - Mask: 掩码长度
  # - Proto: 协议类型（Direct）
  # - NextHop: 下一跳IP（直连网段内）
  # - Interface: 出接口
  # 验证点：
  # 1. 路由协议的下一跳网段必须在直连路由表中
  # 2. 直连路由的状态必须为Up
  # 示例输出：
  # Destination/Mask    Proto   Pre Cost        NextHop         Interface
  # 10.1.1.0/24         Direct  0   0           10.1.1.2        GigE1/0/1
  # 20.1.1.0/24         Direct  0   0           20.1.1.2        GigE1/0/2

# 第2层：路由下一跳验证
display ip routing-table protocol bgp  # 查看BGP路由表
  # 关键字段：
  # - Destination: 目的网络
  # - NextHop: BGP下一跳IP
  # 验证点：
  # 1. BGP路由的NextHop必须在直连路由的网段内
  # 2. 例如：BGP路由NextHop=30.1.1.3，直连路由30.1.1.0/24存在

display ip routing-table 192.168.1.0  # 查看特定路由的详细信息
  # 关键字段：
  # - Destination: 192.168.1.0
  # - NextHop: 30.1.1.3 (BGP下一跳)
  # 验证点：确认下一跳IP正确

# 第3层：ARP和FIB验证
display arp 10.1.1.2  # 查看下一跳的ARP表项
  # 关键字段：
  # - IP address: 10.1.1.2
  # - MAC address: 设备MAC地址
  # - VLAN: 接口VLAN
  # 验证点：下一跳的ARP表项已学习

display fib 192.168.1.0  # 查看FIB表项
  # 关键字段：
  # - Destination: 192.168.1.0
  # - NextHop: 30.1.1.3
  # - Flag: 转发标志（如FIB正常转发）
  # 验证点：硬件转发表项已下发

# 第4层：流量验证
# 使用测试仪发送流量，验证路由协议流量通过直连路由转发
# 步骤1：从测试仪发送流量到路由协议发布的网段
#   命令：从Port1发送1000个ICMP请求包到192.168.1.0/24网段
#   期望：发送1000帧
# 步骤2：验证流量转发
#   期望：
#   1. 流量通过直连路由到达BGP下一跳（30.1.1.3）
#   2. BGP下一跳设备收到流量并转发
#   3. 测试仪接收≥1000个响应包，丢包率<1%
# 步骤3：验证直连路由状态
#   命令：display ip routing-table protocol direct
#   期望：直连路由30.1.1.0/24状态为Up，NextHop可达
```

**验证场景示例**:

**场景1：BGP基础配置直连路由验证**
- 拓扑：DUT1 --- DUT2 (BGP Speaker) --- DUT3 (BGP Speaker)
- 配置：DUT2和DUT3建立BGP邻居，DUT3发布路由192.168.1.0/24
- 验证：
  1. DUT2学习到BGP路由192.168.1.0/24，NextHop=30.1.1.3
  2. DUT2的直连路由30.1.1.0/24存在（连接DUT3的接口）
  3. DUT2能将流量转发到192.168.1.0/24（通过直连路由30.1.1.0/24到达下一跳）

**场景2：OSPF区域间路由直连路由验证**
- 拓扑：DUT1 (Area 0) --- DUT2 (ABR) --- DUT3 (Area 1)
- 配置：DUT3发布OSPF路由192.168.1.0/24到Area 1
- 验证：
  1. DUT2学习到OSPF路由192.168.1.0/24，NextHop=30.1.1.3
  2. DUT2的直连路由30.1.1.0/24存在
  3. DUT2能将流量转发到192.168.1.0/24

**场景3：路由聚合场景直连路由验证**
- 配置：DUT3配置路由聚合，发布聚合路由10.0.0.0/8
- 验证：
  1. DUT2学习到聚合路由10.0.0.0/8
  2. 直连路由确保聚合路由的下一跳可达
  3. 流量验证聚合路由转发正常

**注意事项**:
1. **直连路由的重要性**：在3设备拓扑中，中间设备依赖直连路由转发流量到路由协议的下一跳
2. **验证顺序**：先验证直连路由存在，再验证路由协议学习，最后验证流量转发
3. **下一跳可达性**：必须确认路由协议的下一跳在直连路由的网段内
4. **ARP学习**：流量发送前，确保下一跳的ARP表项已学习
5. **FIB下发**：验证路由已下发到硬件转发表（FIB）

---

## WAN (11个模块)

### 62. ACL配置
62. ACL配置

**验证层次**: 配置验证 → 规则验证 → 应用验证 → 流量验证

**资料来源**: `/home/h16540/project/press资料/WAN/01-ACL/`

**验证命令**:
- `display acl [ ipv6 | mac | user-defined ] [ acl-number | acl-name ]` - 显示ACL配置信息
- `display acl { ipv6 | mac } [ acl-number | acl-name ]` -显示IPv6/MAC ACL信息

**典型验证流程**:
```bash
display acl 2000  # 查看ACL规则
  # 关键字段：
  # - ACL number: ACL编号
  # - Rule ID: 规则ID
  # - Action: 动作（permit/deny）
  # - Protocol: 协议类型
  # - Source IP: 源IP地址
  # - Destination IP: 目的IP地址
  # 来源: ACL命令.md
```

### 63. ARP配置

**验证层次**: 配置验证 → 表项验证 → 统计验证 → 安全性验证 → 流量验证

**资料来源**: `/home/h16540/project/press资料/WAN/01-ARP/`

**验证命令**:

**ARP表项相关**:
- `display arp [ [ all | dynamic | static ] [ vlan vlan-id | interface interface-type interface-number ] ] [ count | verbose ]` - 显示ARP表项
- `display arp ip-address [ slot slot-number [ cpu cpu-number ] ] [ verbose ]` - 显示指定IP地址的ARP表项
- `reset arp [ all | dynamic | static ] [ interface interface-type interface-number ]` - 清除ARP表项

**ARP配置和统计相关**:
- `display arp timer aging` - 显示动态ARP表项的老化时间
- `display arp usage` - 显示ARP表项数的使用率
- `display arp entry-limit` - 显示ARP表项学习数目限制
- `display arp log [ interface interface-type interface-number | ip ip-address ]` - 显示ARP日志简要信息

**ARP安全性相关**:
- `display arp user-ip-conflict record` - 显示IP地址冲突记录
- `display arp user-move record` - 显示用户端口迁移记录

**典型验证流程**:

```bash
# 第1层：配置验证
display arp timer aging  # 查看ARP老化时间配置
  # 关键字段：
  # - Current ARP aging time: 动态ARP表项的老化时间（单位：秒）
  # 来源: ARP命令.md 第2275-2317行

# 第2层：表项验证
display arp all  # 查看所有ARP表项
  # 关键字段：
  # - IP address: IP地址
  # - MAC address: MAC地址
  # - VLAN/VSI name: 所属VLAN或VSI
  # - Interface: 出接口
  # - Type: 表项类型（S-Static, D-Dynamic, O-Openflow, R-Rule, I-Invalid）
  # - Aging: 老化时间（秒），Static表项显示为--
  # 来源: ARP命令.md 第1496-1750行

display arp 1.1.1.1 verbose  # 查看指定IP的ARP表项详细信息
  # 关键字段：同上，另外包括：
  # - SVLAN/CVLAN: 服务VLAN/客户VLAN
  # - VPN instance: VPN实例名称
  # - VXLAN ID: VXLAN ID
  # - VSI name: VSI名称
  # 来源: ARP命令.md 第1903-1985行

# 第3层：统计验证
display arp usage  # 查看ARP表项使用率
  # 关键字段：
  # - ARP table upper limit: ARP表项最大数目
  # - Time: 时间点（Current, 1 min ago, ...）
  # - ARP entry count: 当前表项数
  # - Usage: 使用率百分比
  # 来源: ARP命令.md 第2319-2374行

display arp entry-limit  # 查看ARP表项学习数目限制
  # 关键字段：
  # - System ARP entry limit: 系统ARP表项学习数目上限
  # - Slot: 槽位号
  # - Global: 全局ARP表项学习数目上限
  # 来源: ARP命令.md 第1869-1902行

# 第4层：安全性验证
display arp user-ip-conflict record  # 查看IP地址冲突记录
  # 关键字段：
  # - Conflict IP address: 冲突的IP地址
  # - Conflict MAC address: 冲突的MAC地址
  # - Interface: 接口
  # - Time: 检测时间
  # 来源: ARP命令.md 第2385-2527行

display arp user-move record  # 查看用户端口迁移记录
  # 关键字段：
  # - IP address: IP地址
  # - MAC address: MAC地址
  # - Original port: 原始端口
  # - Current port: 当前端口
  # - Last time: 最近迁移时间
  # - Times: 迁移次数
  # 来源: ARP命令.md 第2528-2670行

display arp log  # 查看ARP日志
  # 关键字段：
  # - Operate: 操作类型（ADD/MOD/DEL）
  # - Reason: 日志来源（PKTLEARN/STATICMSG/ADDBYMSG等）
  # - Mac: MAC地址
  # - Interface: 接口
  # - IP: IP地址
  # - Time: 时间
  # 来源: ARP命令.md 第1986-2208行

# 第5层：流量验证
# 使用测试仪发送ARP报文，验证ARP功能
# 步骤1：从测试仪发送ARP请求报文
#   期望：发送10个ARP请求报文
# 步骤2：验证ARP表项学习
#   期望：display arp显示学习到的ARP表项
# 步骤3：从测试仪发送ICMP报文验证连通性
#   期望：ICMP报文成功转发（证明ARP解析成功）
```

### 66. QoS配置
66. QoS配置

**验证层次**: 配置验证 → 策略验证 → 应用验证 → 流量验证

**资料来源**: `/home/h16540/project/press资料/WAN/02-QoS/`

**验证命令**:
- `display qos policy [ policy-name ] [ interface interface-type interface-number | inbound | outbound ]` - 显示QoS策略信息
- `display qos car [ [ car-name ] [ interface interface-type interface-number ] ]` - 显示QoS CAR信息
- `display qos gts [ [ gts-name ] ]` - 显示QoS GTS信息

**典型验证流程**:
```bash
display qos policy  # 查看QoS策略
  # 关键字段：
  # - Policy name: 策略名称
  # - Classifier: 类名
  # - Behavior: 行为
  # 来源: QoS命令.md
```

### 67. GRE配置
67. GRE配置

**验证层次**: 配置验证 → 隧道验证 → 流量验证

**资料来源**: `/home/h16540/project/press资料/WAN/03-GRE/`

**验证命令**:
- `display interface [ tunnel [ interface-number ] ]` - 显示Tunnel接口信息
- `display interface tunnel [ verbose ]` - 显示Tunnel接口详细信息

**典型验证流程**:
```bash
display interface tunnel 0  # 查看GRE隧道接口
  # 关键字段：
  # - Tunnel interface: 隧道接口
  # - Source: 源地址/接口
  # - Destination: 目的地址
  # - Encapsulation: 封装协议（GRE/IPsec）
  # - State: 隧道状态（Up/Down）
  # 来源: GRE命令.md

# 第4层：流量验证
# 使用测试仪发送流量，验证GRE隧道封装和转发功能
# 步骤1：从测试仪发送需要通过GRE隧道的流量
#   期望：发送1000帧
# 步骤2：在测试仪接收端验证流量解封装
#   期望：流量被正确解封装，内容与原始流量一致
```

### 68. IP转发基础配置
68. IP转发基础配置

**验证层次**: 配置验证 → 转发表验证 → 流量验证

**资料来源**: `/home/h16540/project/press资料/WAN/08-IP转发基础/`

**验证命令**:
- `display ip forwarding [ [ ipv4-address ] { mask-length | mask } [ verbose ] ]` - 显示IP转发表信息
- `display fib [ ipv4-address { mask | mask-length } ]` - 显示FIB信息

**典型验证流程**:
```bash
display ip forwarding  # 查看IP转发表
  # 关键字段：
  # - Destination: 目的地址
  # - Mask: 掩码
  # - NextHop: 下一跳
  # - Flag: 路由标志
  # 来源: IP转发基础命令.md
```

### 70. Flowspec配置
70. Flowspec配置

**验证层次**: 配置验证 → 规则验证 → 流量验证

**资料来源**: `/home/h16540/project/press资料/WAN/09-Flowspec/`

**验证命令**:
- `display flowspec { ipv4 | ipv6 } [ address { prefix-id } | vpn-instance vpn-instance-name ]` - 显示Flowspec规则信息

**典型验证流程**:
```bash
display flowspec ipv4  # 查看IPv4 Flowspec规则
  # 关键字段：
  # - Rule ID: 规则ID
  # - Match conditions: 匹配条件
  # - Actions: 动作
  # 来源: Flowspec命令.md
```

### 71. 快速转发配置
71. 快速转发配置

**验证层次**: 配置验证 → 转发表验证 → 流量验证

**资料来源**: `/home/h16540/project/press资料/WAN/09-快速转发/`

**验证命令**:
- `display ip fast-forwarding [ [ ipv4-address ] { mask | mask-length } ]` - 显示IP快速转发信息
- `display fast-forwarding cache [ ipv4-address { mask | mask-length } ]` - 显示快速转发缓存

**典型验证流程**:
```bash
display ip fast-forwarding  # 查看快速转发表
  # 关键字段：
  # - Destination: 目的地址
  # - Mask: 掩码
  # - NextHop: 下一跳
  # - Interface: 出接口
  # 来源: 快速转发命令.md
```

### 72. 邻接表配置
72. 邻接表配置

**验证层次**: 配置验证 → 表项验证 → 流量验证

**资料来源**: `/home/h16540/project/press资料/WAN/11-邻接表/`

**验证命令**:
- `display adjacency [ ipv4-address [ mask-length ] [ slot slot-number ] [ verbose ] ]` - 显示邻接表信息
- `display adjacency { ipv6 } [ ipv6-address [ prefix-length ] [ slot slot-number ] ]` - 显示IPv6邻接表

**典型验证流程**:
```bash
display adjacency  # 查看邻接表
  # 关键字段：
  # - IP address: IP地址
  # - Mask: 掩码长度
  # - Link ID: 链路层ID
  # - Interface: 接口名称
  # 来源: 邻接表命令.md
```

### 73. ARP攻击防御配置
73. ARP攻击防御配置

**验证层次**: 配置验证 → 检测结果验证 → 流量验证

**资料来源**: `/home/h16540/project/press资料/WAN/18-ARP攻击防御/`

**验证命令**:
- `display arp source-suppression [ interface interface-type interface-number ]` - 显示ARP源抑制信息
- `display arp detection statistics [ interface interface-type interface-number ]` - 显示ARP检测统计信息

**典型验证流程**:
```bash
display arp detection statistics  # 查看ARP检测统计
  # 关键字段：
  # - Interface: 接口名称
  # - Received ARP packets: 收到的ARP报文数
  # - Dropped ARP packets: 丢弃的ARP报文数
  # 来源: ARP攻击防御命令.md
```

### 74. IPv6快速转发配置
74. IPv6快速转发配置

**验证层次**: 配置验证 → 转发表验证 → 流量验证

**资料来源**: `/home/h16540/project/press资料/WAN/18-IPv6快速转发/`

**验证命令**:
- `display ipv6 fast-forwarding [ ipv6-address [ prefix-length ] ]` - 显示IPv6快速转发信息
- `display fast-forwarding cache ipv6 [ ipv6-address [ prefix-length ] ]` - 显示IPv6快速转发缓存

**典型验证流程**:
```bash
display ipv6 fast-forwarding  # 查看IPv6快速转发表
  # 关键字段：
  # - Destination: 目的IPv6地址
  # - Prefix length: 前缀长度
  # - NextHop: 下一跳IPv6地址
  # - Interface: 出接口
  # 来源: IPv6快速转发命令.md
```

### 75. BFD配置
75. BFD配置

**验证层次**: 配置验证 → 会话验证 → 统计验证 → 流量验证

**资料来源**: `/home/h16540/project/press资料/WAN/20-BFD/`

**验证命令**:
- `display bfd [ [ session-id ] [ verbose ] ]` - 显示BFD会话信息
- `display bfd session [ [ ipv4-address ] [ [ interface interface-type interface-number ] [ discriminator discriminator ] ] ] [ verbose ]` - 显示BFD会话详细信息
- `display bfd statistics [ [ ipv4-address ] [ interface interface-type interface-number ] ]` - 显示BFD统计信息
- `display bfd interface [ interface-type interface-number ] [ verbose ]` - 显示接口BFD信息

**典型验证流程**:
```bash
display bfd session  # 查看BFD会话信息
  # 关键字段：
  # - Peer IP: 对端IP地址
  # - Interface: 接口名称
  # - Local discriminator: 本地标识符
  # - Remote discriminator: 远端标识符
  # - State: 会话状态（Up/Down/Init/AdminDown）
  # - Type: BFD会话类型（Control/Echo）
  # - WTR Interval: 恢复等待时间
  # - Diagnostic: 诊断码
  # 来源: BFD命令.md 第xxx-xxx行

display bfd session verbose  # 查看BFD会话详细信息
  # 关键字段：
  # - Local discriminator: 本地标识符
  # - Remote discriminator: 远端标识符
  # - State: 会话状态（Up期望/Down异常）
  # - Hold time: 保持时间间隔
  # - Min tx interval: 最小发送间隔
  # - Min rx interval: 最小接收间隔
  # - Actual tx interval: 实际发送间隔
  # - Actual rx interval: 实际接收间隔
  # - Detection mode: 检测模式（Async/Demand）
  # - Protocol: 协议类型
  # 来源: BFD命令.md 第xxx-xxx行

display bfd statistics  # 查看BFD统计信息
  # 关键字段：
  # - Session ID: 会话ID
  # - Up count: 状态变为Up的次数
  # - Down count: 状态变为Down的次数
  # - Authentication failure: 认证失败次数
  # 来源: BFD命令.md

# 第2层：接口BFD验证
display bfd interface gigabitethernet 1/0/1  # 查看接口BFD信息
  # 关键字段：
  # - Interface: 接口名称
  # - Protocol: 协议类型（OSPF/BGP/IS-IS等）
  # - State: BFD状态
  # 来源: BFD命令.md

# 第4层：流量验证
# 使用测试仪发送流量，验证BFD会话检测功能
# 步骤1：建立BFD会话并验证会话状态为Up
#   期望：BFD会话状态为Up
# 步骤2：模拟链路故障（断开链路或停止发送BFD报文）
#   期望：BFD会话快速检测到故障，状态变为Down
# 步骤3：恢复链路
#   期望：BFD会话快速恢复，状态变为Up
```

## SEC (6个模块)

### 76. 安全域配置
76. 安全域配置

**验证层次**: 配置验证 → 域间策略验证 → 流量验证

**资料来源**: `/home/h16540/project/press资料/SEC/01-安全域/`

**验证命令**:
- `display security-zone [ zone-name ]` - 显示安全域配置信息
- `display zone-pair security-zone [ source-zone source-zone-name destination-zone destination-zone-name ]` - 显示域间对信息
- `display zone-pair { source-zone source-zone-name | destination-zone destination-zone-name } [ packet-filter ]` - 显示域间包过滤策略

**典型验证流程**:
```bash
display security-zone  # 查看所有安全域
  # 关键字段：
  # - Zone name: 安全域名称
  # - Priority: 优先级
  # - Member interface: 成员接口
  # 来源: 安全域命令.md

display zone-pair security-zone  # 查看域间对
  # 关键字段：
  # - Source zone: 源安全域
  # - Destination zone: 目的安全域
  # - Packet-filter: 包过滤策略
  # 来源: 安全域命令.md

# 第3层：流量验证（推荐）
# 使用测试仪发送跨域流量，验证安全域功能
# 步骤1：从测试仪发送跨域流量
#   期望：发送1000帧
# 步骤2：验证安全域间策略
#   期望：display security policy显示策略已应用
```

### 77. SSL VPN配置
77. SSL VPN配置

**验证层次**: 配置验证 → SSL上下文验证 → 用户验证 → 流量验证

**资料来源**: `/home/h16540/project/press资料/SEC/18-SSL VPN/`

**验证命令**:
- `display sslvpn context [ context-name ]` - 显示SSL VPN上下文信息
- `display sslvpn user [ username ]` - 显示SSL VPN用户信息
- `display sslvpn online-user [ context context-name ]` - 显示SSL VPN在线用户信息

**典型验证流程**:
```bash
display sslvpn context  # 查看SSL VPN上下文
  # 关键字段：
  # - Context name: 上下文名称
  # - Service port: 服务端口
  # - SSL version: SSL版本
  # 来源: SSL VPN命令.md

display sslvpn online-user  # 查看在线用户
  # 关键字段：
  # - Username: 用户名
  # - IP address: IP地址
  # - Login time: 登录时间
  # 来源: SSL VPN命令.md
```

### 78. APR配置
78. APR配置

**验证层次**: 配置验证 → 策略验证 → 流量验证

**资料来源**: `/home/h16540/project/press资料/SEC/20-APR/`

**验证命令**:
- `display apr policy [ policy-name ]` - 显示APR策略信息
- `display apr statistics [ policy-name ]` - 显示APR统计信息

**典型验证流程**:
```bash
display apr policy  # 查看APR策略
  # 关键字段：
  # - Policy name: 策略名称
  # - Match conditions: 匹配条件
  # - Actions: 动作
  # 来源: APR命令.md
```

### 79. 集群（RBM）配置
79. 集群（RBM）配置

**验证层次**: 配置验证 → 节点状态验证 → 流量组验证 → 通道状态验证

**资料来源**: `/home/h16540/project/press资料/SEC/21-集群（RBM）/`

**验证命令**:

**集群状态相关**:
- `display cluster status` - 显示集群的运行状态信息
- `display cluster sync-check` - 显示集群关键配置信息的一致性检查结果
- `display cluster node status` - 显示集群成员的状态信息

**集群流量组相关**:
- `display cluster traffic-group [ group-id ]` - 显示集群流量组的信息

**集群通道相关**:
- `display cluster channel status` - 显示RBM通道的状态信息

**集群协商统计相关**:
- `display cluster negotiation statistics` - 显示集群成员的协商统计信息

**典型验证流程**:
```bash
# 第1层：配置验证
display cluster status  # 查看集群运行状态
  # 关键字段：
  # - Cluster ID: 集群ID
  # - Local device: 本地设备名称
  # - Local role: 本地角色（Primary/Secondary）
  # - Cluster status: 集群状态
  # 来源: 集群（RBM）配置.md 第1432行

# 第2层：节点状态验证
display cluster node status  # 查看集群成员状态
  # 关键字段：
  # - Node ID: 节点ID
  # - Node status: 节点状态
  # - Management role: 管理角色
  # - Business role: 业务角色
  # 来源: 集群（RBM）配置.md 第1438行

# 第3层：流量组验证
display cluster traffic-group  # 查看集群流量组信息
  # 关键字段：
  # - Traffic group ID: 流量组ID
  # - Traffic group name: 流量组名称
  # - Member count: 成员数量
  # - Active members: 活跃成员数
  # 来源: 集群（RBM）配置.md 第1440行

# 第4层：通道状态验证
display cluster channel status  # 查看RBM通道状态
  # 关键字段：
  # - Channel status: 通道状态
  # - Local IP: 本地IP地址
  # - Remote IP: 远端IP地址
  # - Channel type: 通道类型（控制通道/数据通道）
  # 来源: 集群（RBM）配置.md 第1436行
```

### 80. 会话管理配置
80. 会话管理配置

**验证层次**: 配置验证 → 会话表验证 → 流量验证

**资料来源**: `/home/h16540/project/press资料/SEC/22-会话管理/`

**验证命令**:
- `display session [ { ipv4 | ipv6 } { protocol protocol-name } [ source { ipv4-address | ipv6-address } [ source-port source-port ] ] [ destination { ipv4-address | ipv6-address } [ destination-port destination-port ] ] ]` - 显示会话表信息
- `display session statistics` - 显示会话统计信息
- `display session ipv6 [ verbose ]` - 显示IPv6会话详细信息

**典型验证流程**:
```bash
display session  # 查看会话表
  # 关键字段：
  # - Protocol: 协议类型
  # - Source IP: 源IP地址
  # - Source Port: 源端口
  # - Destination IP: 目的IP地址
  # - Destination Port: 目的端口
  # - VPN: VPN实例
  # - State: 会话状态
  # 来源: 会话管理命令.md

display session statistics  # 查看会话统计
  # 关键字段：
  # - Current sessions: 当前会话数
  # - IPv4 sessions: IPv4会话数
  # - IPv6 sessions: IPv6会话数
  # 来源: 会话管理命令.md

# 第2层：会话详细信息验证
display session verbose  # 查看会话详细信息
  # 关键字段：
  # - Protocol: 协议
  # - Source: 源地址和端口
  # - Destination: 目的地址和端口
  # - VPN: VPN实例
  # - State: 会话状态（init/established等）
  # - Creation time: 创建时间
  # - Last refresh time: 最后刷新时间
  # 来源: 会话管理命令.md

# 第3层：流量验证（推荐）
# 使用测试仪发送流量，验证会话管理功能
# 步骤1：从测试仪发送流量触发会话
#   期望：发送1000帧
# 步骤2：验证会话已建立
#   期望：display session table显示会话已建立
```

### 10. 安全策略配置
10. 安全策略配置

**验证层次**: 配置验证 → 策略命中验证 → 流量验证

**资料来源**: `/home/h16540/project/press资料/SEC/26-安全策略/`

**验证命令**:

- `display security-policy rule`
- `display security-policy statistics`

**典型验证流程**:

```bash
# 第1层：配置验证
display security-policy rule  # 查看安全策略规则
  # 关键字段：
  # - Rule ID: 规则ID
  # - Action: Permit/Deny
  # - Source/Destination: 源/目的地址
  # - Service: 服务类型
  # - Profile: 应用策略
  # 来源: 命令.md

display security-policy rule [rule-id]  # 查看特定规则详情
  # 来源: 命令.md

# 第2层：策略命中验证
display security-policy statistics  # 查看安全策略统计
  # 关键字段：
  # - Hits: 命中次数
  # - Sessions: 会话数
  # - Bytes: 字节数
  # 来源: 命令.md

display security-policy statistics global  # 查看全局统计
  # 来源: 命令.md

# 第3层：流量验证（推荐）
# 使用测试仪发送流量，验证安全策略功能
# 步骤1：从测试仪发送匹配/不匹配策略的流量
#   期望：发送1000帧
# 步骤2：验证策略执行结果
#   期望：display security-policy statistics显示策略命中，流量按预期Permit/Deny
```

---

## SUPPORT (5个模块)

### 40. gRPC配置
40. gRPC配置

**验证层次**: 配置验证 → 连接验证 → 会话验证

**资料来源**: `/home/h16540/project/press资料/SUPPORT/01-gRPC/`

**验证命令**:

**gRPC服务相关**:
- `display grpc server` - 显示gRPC服务器信息
- `display grpc client` - 显示gRPC客户端信息

**gRPC会话相关**:
- `display grpc session` - 显示gRPC会话信息

**典型验证流程**:

```bash
# 第1层：配置验证
display grpc server  # 查看gRPC服务器信息
  # 关键字段：
  # - Status: gRPC服务状态（Enable/Disable）
  # - Port: 监听端口号
  # 来源: gRPC命令.md

display grpc client  # 查看gRPC客户端信息
  # 关键字段：
  # - Client IP: 客户端IP地址
  # - State: 连接状态
  # 来源: gRPC命令.md

# 第2层：会话验证
display grpc session  # 查看gRPC会话信息
  # 关键字段：
  # - Session ID: 会话ID
  # - State: 会话状态
  # 来源: gRPC命令.md
```

### 49. 接口批量配置
49. 接口批量配置

**验证层次**: 配置验证 → 接口状态验证

**资料来源**: `/home/h16540/project/press资料/SUPPORT/02-接口批量配置/`

**验证命令**:

**批量接口相关**:
- `display interface batch [ interface-type ]` - 显示批量接口信息
- `display this [ include-default ]` - 显示当前视图的配置信息

**典型验证流程**:

```bash
# 第1层：配置验证
display interface batch gigabitethernet  # 查看批量接口信息
  # 关键字段：
  # - Interface: 接口名称
  # - Link State: 链路状态
  # 来源: 接口批量配置命令.md

# 第2层：状态验证
display interface brief  # 查看接口简要信息
  # 关键字段：
  # - Interface: 接口名称
  # - Link: 物理状态
  # - Protocol: 协议状态
  # 来源: 接口命令文档
```

### 42. 以太网接口配置
42. 以太网接口配置

**验证层次**: 配置验证 → 状态验证 → 统计验证 → 流量验证

**资料来源**: `/home/h16540/project/press资料/SUPPORT/03-以太网接口/`

**验证命令**:

**以太网接口相关**:
- `display interface [ interface-type [ interface-number ] ]` - 显示接口信息
- `display interface brief [ interface-type ]` - 显示接口简要信息
- `display interface [ interface-type [ interface-number ] ] [ verbose ]` - 显示接口详细信息

**接口统计相关**:
- `display interface [ interface-type [ interface-number ] ] [ | { include regular-expression | exclude regular-expression } ]` - 显示接口统计信息

**典型验证流程**:

```bash
# 第1层：配置验证
display interface gigabitethernet 1/0/1  # 查看接口信息
  # 关键字段：
  # - Interface: 接口名称
  # - Line protocol state: 协议状态
  # - Line physical state: 物理状态
  # - Description: 接口描述
  # - Bandwidth: 带宽
  # 来源: 以太网接口命令.md

display interface brief  # 查看接口简要信息
  # 关键字段：
  # - Interface: 接口名称
  # - Link: 物理状态（Up/Down）
  # - Protocol: 协议状态（Up/Down）
  # - Primary IP: 主IP地址
  # 来源: 以太网接口命令.md

# 第2层：详细状态验证
display interface gigabitethernet 1/0/1 verbose  # 查看接口详细信息
  # 关键字段：
  # - Interface: 接口名称
  # - Current state: 当前状态
  # - Line protocol state: 协议状态
  # - Maximum frame size: 最大帧长
  # - IP packet frame type: IP包帧类型
  # - MAC address: MAC地址
  # 来源: 以太网接口命令.md

# 第3层：统计验证
display interface gigabitethernet 1/0/1 | include "Input\|Output"  # 查看接口统计
  # 关键字段：
  # - Input: 接收的字节数/包数
  # - Output: 发送的字节数/包数
  # - Unicast: 单播包数
  # - Multicast: 组播包数
  # 来源: 以太网接口命令.md

# 第4层：流量验证（可选）
# 使用测试仪发送流量，验证以太网接口功能
# 步骤1：从测试仪发送流量到接口
#   期望：发送1000帧
# 步骤2：验证接口状态和统计
#   期望：接口状态up，统计正常
```

### 43. NETCONF配置
43. NETCONF配置

**验证层次**: 配置验证 → 会话验证 → 流量验证

**资料来源**: `/home/h16540/project/press资料/SUPPORT/04-NETCONF/`

**验证命令**:

**NETCONF服务相关**:
- `display netconf agent` - 显示NETCONF代理信息
- `display netconf session` - 显示NETCONF会话信息
- `display netconf capability` - 显示NETCONF能力集

**典型验证流程**:

```bash
# 第1层：配置验证
display netconf agent  # 查看NETCONF代理信息
  # 关键字段：
  # - Status: NETCONF服务状态
  # - Port: 监听端口号
  # 来源: NETCONF命令.md

# 第2层：会话验证
display netconf session  # 查看NETCONF会话信息
  # 关键字段：
  # - Session ID: 会话ID
  # - User: 用户名
  # - Client IP: 客户端IP地址
  # - State: 会话状态
  # 来源: NETCONF命令.md

display netconf capability  # 查看NETCONF能力集
  # 关键字段：
  # - Capability: 支持的能力
  # 来源: NETCONF命令.md

# 第5层：流量验证（可选）
# 使用测试仪发送NETCONF请求，验证NETCONF功能
# 步骤1：从测试仪发送NETCONF请求
#   期望：发送NETCONF请求报文
# 步骤2：验证NETCONF服务
#   期望：display netconf status显示服务正常
```

### 64. FlexE接口配置
64. FlexE接口配置

**验证层次**: 配置验证 → 接口状态验证 → 统计验证 → 流量验证

**资料来源**: `/home/h16540/project/press资料/SUPPORT/10-FlexE接口/`

**验证命令**:

**FlexE接口相关**:
- `display interface [ flexe interface-number ]` - 显示FlexE接口信息
- `display interface flexe [ verbose ]` - 显示FlexE接口详细信息

**FlexE客户端相关**:
- `display flexe client [ client-id ]` - 显示FlexE客户端信息
- `display flexe client statistics [ client-id ]` - 显示FlexE客户端统计信息

**FlexE统计相关**:
- `display flexe statistics [ interface interface-number ]` - 显示FlexE接口统计信息

**典型验证流程**:

```bash
# 第1层：配置验证
display interface flexe 1/0/1  # 查看FlexE接口信息
  # 关键字段：
  # - FlexE interface: FlexE接口名称（FlexE1/0/1）
  # - Link state: 链路状态（Up/Down/AdminDown）
  # - Speed: 速率
  # - Duplex: 双工模式
  # - Client ID: 客户端ID
  # - Bandwidth: 带宽
  # 来源: FlexE接口命令.md

# 第2层：接口详细信息验证
display interface flexe 1/0/1 verbose  # 查看FlexE接口详细信息
  # 关键字段：
  # - Interface: FlexE接口名称
  # - Current state: 当前状态
  # - Line protocol state: 协议状态
  # - Maximum frame size: 最大帧长
  # - MAC address: MAC地址
  # - Client ID: 客户端标识
  # - Client name: 客户端名称
  # - Slot: 槽位号
  # - Subslot: 子槽位号
  # 来源: FlexE接口命令.md

# 第3层：客户端验证
display flexe client  # 查看FlexE客户端信息
  # 关键字段：
  # - Client ID: 客户端ID
  # - Client name: 客户端名称
  # - Interface: 关联的FlexE接口
  # - Bandwidth: 分配的带宽
  # - Overhead: 开销
  # 来源: FlexE接口命令.md

display flexe client statistics  # 查看FlexE客户端统计信息
  # 关键字段：
  # - Client ID: 客户端ID
  # - Input packets: 输入包数
  # - Output packets: 输出包数
  # - Input bytes: 输入字节数
  # - Output bytes: 输出字节数
  # - Input errors: 输入错误数
  # - Output errors: 输出错误数
  # 来源: FlexE接口命令.md

# 第4层：统计验证
display flexe statistics  # 查看FlexE接口统计信息
  # 关键字段：
  # - Interface: FlexE接口名称
  # - Input packets: 输入包数
  # - Output packets: 输出包数
  # - Input bytes: 输入字节数
  # - Output bytes: 输出字节数
  # - Input errors: 输入错误数
  # - Output errors: 输出错误数
  # - Input dropped: 丢弃的输入包数
  # - Output dropped: 丢弃的输出包数
  # 来源: FlexE接口命令.md

# 第5层：流量验证（可选）
# 使用测试仪发送FlexE接口流量，验证FlexE接口功能
# 步骤1：从测试仪发送FlexE接口流量
#   期望：发送1000帧
# 步骤2：验证FlexE接口状态
#   期望：FlexE接口正常工作
```

---

