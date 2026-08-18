# CheckCommand失败细分方案

## 数据来源
基于 `log\smart_analysis_result_pylog_final.xlsx` 分析，共726条CheckCommand失败记录。

## 细分统计

| 序号 | 细分分类 | 数量 | 占比 | 匹配特征 | 处理建议 |
|-----|---------|------|------|---------|---------|
| 1 | **SNMP检查失败** | 103 | 14.2% | 期望内容包含SNMP OID，如`hh3cPTPPacketLossRecover(1.3.6.1.4.1.25506...)` | 检查SNMP配置是否正确，确认Trap是否被正确发送和接收 |
| 2 | **BFD会话检查失败** | 53 | 7.3% | 期望内容包含BFD会话状态 | 检查BFD配置参数、链路连通性、路由可达性 |
| 3 | **邻居关系检查失败** | 40 | 5.5% | 期望内容包含`peer`、`Full`、`Established`、`BGP current state` | 检查协议配置、邻居关系建立状态、网络连通性 |
| 4 | **Ping/Tracert检查失败** | 31 | 4.3% | 期望内容包含`packet loss`、`ping`、`tracert` | 检查网络连通性、路由配置、ACL策略、接口状态 |
| 5 | **命令行帮助检查失败** | 28 | 3.9% | 期望内容包含`enable`、`Enable the feature`等帮助信息 | 检查设备版本支持的命令格式和提示信息 |
| 6 | **VPN检查失败** | 23 | 3.2% | 期望内容包含`VPN instance`、`Object group` | 检查VPN配置、实例状态、隧道建立情况 |
| 7 | **接口状态检查失败** | 11 | 1.5% | 期望内容包含`Interface`、`hh3cIf`等接口属性 | 检查接口配置、物理连接、协议状态 |
| 8 | **版本信息检查失败** | 10 | 1.4% | 期望内容包含`version`、版本信息 | 确认设备版本是否支持所需特性 |
| 9 | **Path MTU检查失败** | 8 | 1.1% | 期望内容包含`Path MTU` | 检查网络MTU配置、隧道封装开销、接口MTU设置 |
| 10 | **VLAN检查失败** | 7 | 1.0% | 期望内容包含VLAN相关 | 检查VLAN配置、接口VLAN分配、VLAN互通 |
| 11 | **路由表检查失败** | 6 | 0.8% | 期望内容包含`route`、`FIB` | 检查路由学习状态、路由协议配置、FIB表同步 |
| 12 | **SDWAN检查失败** | 6 | 0.8% | 期望内容包含`SDWAN`、`EVT_INQA` | 检查SDWAN配置、SLA策略、隧道状态 |
| 13 | **Session状态检查失败** | 5 | 0.7% | 期望内容包含`Session State: Up/Down` | 检查会话建立状态、配置参数、资源限制 |
| 14 | **日志检查失败** | 5 | 0.7% | 期望内容包含日志关键字如`OVERLAY/7/UNBIND` | 检查日志配置、日志级别、日志输出方向 |
| 15 | **ARP检查失败** | 4 | 0.6% | 期望内容包含`ARP`、`dynamic ARP` | 检查ARP学习状态、ARP表项限制、网络连通性 |
| 16 | **配置检查失败** | 4 | 0.6% | 期望内容包含`Event configure logging` | 检查配置命令、配置状态、配置生效情况 |
| 17 | **QoS检查失败** | 3 | 0.4% | 期望内容包含`QoS`、`IpPre`、`QosLocalID` | 检查QoS策略配置、优先级标记、队列调度 |
| 18 | **用户认证检查失败** | 1 | 0.1% | 期望内容包含`User access state`、`Auth-fail` | 检查认证配置、用户状态、认证服务器 |
| 19 | **NTP检查失败** | 1 | 0.1% | 期望内容包含`NTP`、`NTP_TIMEOFFSET` | 检查NTP配置、时间同步状态、NTP服务器可达性 |
| 20 | **其他CheckCommand失败** | 377 | 51.9% | 不符合以上特征的通用CheckCommand失败 | 根据具体失败原因进一步分析 |

## 实施说明

### 1. 新增FailureCategory分类
在 `smart_batch_analyzer.py` 的 `FailureCategory` 枚举中新增19个细分分类：
- `CHECKCOMMAND_SNMP`
- `CHECKCOMMAND_BFD`
- `CHECKCOMMAND_PEER`
- `CHECKCOMMAND_PING`
- `CHECKCOMMAND_HELP`
- `CHECKCOMMAND_VPN`
- `CHECKCOMMAND_INTERFACE`
- `CHECKCOMMAND_VERSION`
- `CHECKCOMMAND_PATHMTU`
- `CHECKCOMMAND_VLAN`
- `CHECKCOMMAND_ROUTE`
- `CHECKCOMMAND_SDWAN`
- `CHECKCOMMAND_SESSION`
- `CHECKCOMMAND_LOG`
- `CHECKCOMMAND_ARP`
- `CHECKCOMMAND_CONFIG`
- `CHECKCOMMAND_QOS`
- `CHECKCOMMAND_AUTH`
- `CHECKCOMMAND_NTP`

### 2. 新增匹配规则
在 `CLASSIFICATION_RULES` 列表中，在通用CheckCommand规则之前添加19条细分匹配规则。

### 3. 匹配优先级
细分规则按优先级排序，具体特征越明确的规则放在前面，通用规则放在最后。

### 4. 效果预期
实施后将把48.1%的CheckCommand失败从"其他"类别中细分出来，便于针对性修复。
