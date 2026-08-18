# 命令 API 参考模板

> 本模板存储通过 `match_command.py` 获取的命令信息，作为 CheckCommand 修复的依据

---

## 使用方式

1. 从报错信息中提取 `cmd` 参数
2. 调用 `match_command.find_command_info(cmd)`
3. 记录返回结果到本模板
4. 根据命令输出格式修复 `expect`

---

## 示例：display interface

### match_command.py 返回结果

```json
{
  "command_proto": "display interface interface-type interface-number",
  "heading": "display interface 命令",
  "title1": "基础配置",
  "title2": "接口管理",
  "content": "【命令功能】\ndisplay interface 命令用来显示当前接口的配置和状态信息。\n【命令格式】\ndisplay interface [ interface-type interface-number ]\n【参数说明】\ninterface-type interface-number：显示指定接口类型和接口编号的信息。如果不指定接口，则显示所有接口的信息。\n【命令视图】\n任意视图\n【使用指导】\n该命令主要用于查看接口的当前状态，包括：\n- 接口物理状态（current state）\n- 协议状态（Line protocol current state）\n- 接口描述（Description）\n- MTU 值\n- IP 地址\n- MAC 地址\n- 速率、双工模式等",
  "precision": 0.95
}
```

### 典型输出格式

```
<Sysname>display interface GigabitEthernet1/0/1
GigabitEthernet1/0/1 current state: UP
Line protocol current state: UP
Description: GigabitEthernet1/0/1 Interface
The Maximum Transmit Unit is 1500
Internet Address is 192.168.1.1/24 (Primary)
IP Packet Frame Type: PKTFMT_ETHNT_2, Hardware Address: 5866-ba85-59cf
```

### CheckCommand 修复示例

```python
# 错误：期望 'Line protocol current state: UP' 但实际是 DOWN
gl.DUT.CheckCommand('检查端口状态',
    cmd='display interface GigabitEthernet1/0/1',
    expect=['Line protocol current state: UP'])

# 修复：根据实际状态修改 expect
gl.DUT.CheckCommand('检查端口状态',
    cmd='display interface GigabitEthernet1/0/1',
    expect=['Line protocol current state: DOWN'])
```

---

## 示例：display ip routing-table

### match_command.py 返回结果

```json
{
  "command_proto": "display ip routing-table [ ip-address [ mask | mask-length ] ]",
  "heading": "display ip routing-table 命令",
  "title1": "IP 路由",
  "title2": "路由表管理",
  "content": "【命令功能】\ndisplay ip routing-table 命令用来显示 IPv4 路由表的信息。\n【命令格式】\ndisplay ip routing-table [ ip-address [ mask | mask-length ] ]\n【参数说明】\nip-address：目的 IP 地址\nmask：子网掩码\nmask-length：子网掩码长度\n【命令视图】\n任意视图\n【使用指导】\n该命令显示 IPv4 路由表的完整信息，包括：\n- 目的网络（Destination/Mask）\n- 协议类型（Proto）\n- 优先级（Pre）\n- 开销（Cost）\n- 下一跳（NextHop）\n- 出接口（Interface）",
  "precision": 0.98
}
```

### 典型输出格式

```
<Sysname>display ip routing-table

Destinations : 10       Routes : 10

Destination/Mask    Proto  Pre  Cost        NextHop         Interface
0.0.0.0/32          Direct 0    0            127.0.0.1       InLoop0
1.1.1.0/24          Static 60   0            192.168.47.4    GE1/0/1
127.0.0.0/8         Direct 0    0            127.0.0.1       InLoop0
```

### CheckCommand 修复示例

```python
# 错误：列名错误，应该是 "Destination/Mask" 而不是 "Destination"
gl.DUT.CheckCommand('检查路由表',
    cmd='display ip routing-table',
    expect=['_table(Destination, NextHop, 0.0.0.0/32, 127.0.0.1)'])

# 修复：使用正确的列名
gl.DUT.CheckCommand('检查路由表',
    cmd='display ip routing-table',
    expect=['_table(Destination/Mask, NextHop, 0.0.0.0/32, 127.0.0.1)'])
```

---

## 常见命令速查

| 命令 | 功能 | 典型检查项 |
|------|------|-----------|
| `display interface` | 查看接口状态 | current state, Line protocol, IP 地址 |
| `display interface brief` | 查看接口简要信息 | Interface, Link, Protocol, IP |
| `display ip routing-table` | 查看路由表 | Destination/Mask, NextHop, Interface |
| `display ospf peer` | 查看 OSPF 邻居 | Router ID, State, Priority |
| `display bgp peer` | 查看 BGP 邻居 | Peer, AS, State, Up/Down |
| `display vlan` | 查看 VLAN 信息 | VLAN ID, Ports |
| `display current-configuration` | 查看当前配置 | 配置项 |

---

## 记录模板

### 命令：{命令名称}

**时间**: {日期}
**来源**: match_command.py

#### match_command.py 返回结果

```json
{
  "command_proto": "{命令原型}",
  "heading": "{命令标题}",
  "title1": "{一级章节}",
  "title2": "{二级章节}",
  "content": "{命令详细内容}",
  "precision": {精度}
}
```

#### 实际命令输出

```
{粘贴实际 display 命令输出}
```

#### CheckCommand 修复

```python
# 修复前
gl.DUT.CheckCommand('...',
    cmd='{cmd}',
    expect=[{错误的 expect}])

# 修复后
gl.DUT.CheckCommand('...',
    cmd='{cmd}',
    expect=[{正确的 expect}])
```

#### 修复依据

- 命令原型: {command_proto}
- 章节: {title1} > {title2}
- 实际输出: {输出中的关键字段}
