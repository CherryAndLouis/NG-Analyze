# 用户模拟代码示例

**概述**: 本文件包含测试仪模拟用户（客户端）的典型代码示例。所有示例来自云端design_ke索引的完整KE文档。

**云端KE来源**:
- `design_ke`索引（包含完整的DHCP、802.1X、Portal KE文档）
- 参考标题："测试仪模拟DHCP客户端方法KE"、"802.1X_配置基于MAC地址对接入用户进行认证KE"等

**适用场景**: YAML中包含 `_testmaster_config` 且 `router_type` 为用户模拟类型

---

## 示例1: DHCPv4 Client

**场景**: 测试仪模拟DHCPv4客户端，验证DHCP服务器功能
**API**: CreateRouter (dhcpclient), SetSession, Enable, Renew, Release
**参考云端**: `design_ke` - "测试仪模拟DHCP客户端方法KE"

### YAML输入示例

```yaml
- step_id: "1.1"
  description: "测试仪创建DHCPv4客户端"
  action: "_testmaster_config"
  device: "TC"
  interface: "PORT1"
  params:
    router_type: "dhcpclient"
    router_name: "dhcp_host1"
    count: "13"
    local_mac: "0010-0010-0001"
    vlan_id: "1"
  expected:
    - "DHCP客户端创建成功"

- step_id: "1.2"
  description: "DHCP客户端上线"
  action: "_testmaster_control"
  device: "TC"
  params:
    control_type: "enable"
  expected:
    - "客户端上线成功"

- step_id: "1.3"
  description: "检查DHCP服务器显示在线客户端"
  action: "_check_device_state"
  device: "DUT1"
  check_command: "display dhcp server ip-in-use"
  expected_patterns:
    - "Auto\\(C\\)"
  expected_count: "13"
  max_attempts: "6"
  wait_interval: "3"

- step_id: "1.4"
  description: "DHCP客户端续约"
  action: "_testmaster_control"
  device: "TC"
  params:
    control_type: "renew"
  expected:
    - "客户端续约成功"

- step_id: "1.5"
  description: "DHCP客户端下线"
  action: "_testmaster_control"
  device: "TC"
  params:
    control_type: "release"
  expected:
    - "客户端下线成功"
```

### 生成的Python代码（基于云端design_ke）

```python
def test_step_1_dhcp_client_online(self):
    """步骤1: DHCP客户端上线"""
    atf_logs('步骤1: DHCP客户端上线', 'info')

    # 参考云端design_ke: "测试仪模拟DHCP客户端方法KE"
    # 设置客户端mac和上线vlan
    mac1 = "00:00:00:19:85:10"
    dut2_snooping_vlan = 1001

    # 创建DHCP Client
    dhcphost1 = gl.TC.PORT1.CreateRouter(
        RouterName="dhcphost1",
        RouterType="dhcpclient"
    )

    # 配置DHCP Client
    dhcphost1.SetSession(
        Count=13,
        AutoRetryNum=1,
        LocalMac=mac1,
        VlanType1="0x8100",
        VlanId1=dut2_snooping_vlan,
        VlanIdModifier1=0,
        FlagGateway=True,
        FlagBroadcast=True,
    )

    # 客户端1上线
    dhcphost1.Enable()

    # 等待客户端1上线完成
    atf_wait('等待客户端1上线完成', 10)

    # 业务检查: 验证上线成功
    gl.DUT1.CheckCommand(
        '检查DHCP服务器上线成功',
        cmd='display dhcp server ip-in-use',
        expect=['Auto(C)'],
        expect_count=13,
        stop_max_attempt=6,
        wait_fixed=3
    )

    atf_logs('13个DHCP客户端上线成功', 'info')


def test_step_2_dhcp_client_renew(self):
    """步骤2: DHCP客户端续约"""
    atf_logs('步骤2: DHCP客户端续约', 'info')

    # 参考云端design_ke
    # 客户端1 renew
    dhcphost1.Renew()

    # 等待客户端1续约完成
    atf_wait('等待客户端1续约完成', 5)

    # 验证续约成功（检查IP仍在用）
    gl.DUT1.CheckCommand(
        '检查DHCP客户端续约成功',
        cmd='display dhcp server ip-in-use',
        expect=['Auto(C)'],
        expect_count=13,
        stop_max_attempt=3,
        wait_fixed=2
    )

    atf_logs('DHCP客户端续约成功', 'info')


def test_step_3_dhcp_client_rebind(self):
    """步骤3: DHCP客户端rebind"""
    atf_logs('步骤3: DHCP客户端rebind', 'info')

    # 客户端1 rebind
    dhcphost1.Rebind()

    # 等待客户端1 rebind完成
    atf_wait('等待客户端1 rebind完成', 5)

    # 验证rebind成功
    gl.DUT1.CheckCommand(
        '检查DHCP客户端rebind成功',
        cmd='display dhcp server ip-in-use',
        expect=['Auto(C)'],
        expect_count=13,
        stop_max_attempt=3,
        wait_fixed=2
    )


def test_step_4_dhcp_client_offline(self):
    """步骤4: DHCP客户端下线"""
    atf_logs('步骤4: DHCP客户端下线', 'info')

    # 客户端1下线（释放地址）
    dhcphost1.Release()

    # 等待客户端1下线完成
    atf_wait('等待客户端1下线完成', 5)

    # 业务检查: 验证下线成功
    gl.DUT1.CheckCommand(
        '检查DHCP服务器显示客户端下线',
        cmd='display dhcp server ip-in-use',
        expect=[],
        not_expect=['Auto(C)'],
        expect_count=0,
        stop_max_attempt=6,
        wait_fixed=3
    )

    atf_logs('DHCP客户端下线成功', 'info')


def teardown_class(cls):
    """清理DHCP Client"""
    atf_logs('清理DHCP Client', 'info')

    # 停止Router
    gl.TC.PORT1.StopRouter()

    # 销毁Router
    gl.TC.PORT1.DestroyRouter()
```

### 关键点说明

1. **Router类型**:
   - `RouterType="dhcpclient"` - DHCPv4客户端
   - `RouterType="dhcpv6client"` - DHCPv6客户端

2. **设备选择**:
   - DHCP Client通常使用 `gl.TC.*` (TestCenter)

3. **生命周期**:
   - `Enable()` - 上线
   - `Renew()` - 续约
   - `Rebind()` - 重新绑定
   - `Release()` - 下线

---

## 示例2: 802.1X Client

**场景**: 测试仪模拟802.1X客户端，验证802.1X认证功能
**API**: CreateHost, Config, StartAuthentication, Logout, DestroyHost
**参考云端**: `design_ke` - "802.1X_配置基于MAC地址对接入用户进行认证KE"

### YAML输入示例

```yaml
- step_id: "1.1"
  description: "测试仪创建802.1X客户端"
  action: "_testmaster_config"
  device: "STM"
  interface: "PORT1"
  params:
    host_name: "host1"
    host_type: "802_1x"
    connect_rate: "100"
    ipv4_addr: "1.1.1.1"
    local_mac: "1-1-1"
    eap_auth_method: "md5"
    user_id: "testmaster"
    password: "testmaster"
  expected:
    - "802.1X客户端创建成功"

- step_id: "1.2"
  description: "开始802.1X认证"
  action: "_testmaster_control"
  device: "STM"
  params:
    control_type: "start_authentication"
  expected:
    - "认证成功"

- step_id: "1.3"
  description: "检查802.1X认证状态"
  action: "_check_device_state"
  device: "DUT1"
  check_command: "display dot1x connection"
  expected_patterns:
    - "Success"
    - "testmaster"
  max_attempts: "6"
  wait_interval: "3"
```

### 生成的Python代码（基于云端design_ke）

```python
def test_step_1_8021x_authentication(self):
    """步骤1: 802.1X认证上线"""
    atf_logs('步骤1: 802.1X认证上线', 'info')

    # 参考云端design_ke: "802.1X_配置基于MAC地址对接入用户进行认证KE"
    # 测试仪配置1x上线名为host1的认证方式

    # 创建802.1x Host
    TestClass.host1 = gl.STM.PORT1.CreateHost(
        HostName='host1',
        HostType='802_1x',
        ConnectRate=100,
        Ipv4Addr='1.1.1.1',
        LocalMac='1-1-1'
    )

    # 配置802.1x Host
    TestClass.host1.Config(
        EapAuthMethod="md5",
        UserId="testmaster",
        Password="testmaster"
    )

    # 开始认证
    TestClass.host1.StartAuthentication()

    # 验证认证成功
    gl.DUT1.CheckCommand(
        '检查802.1X用户认证成功',
        cmd='display dot1x connection',
        expect=['Success', 'testmaster'],
        expect_count=1,
        stop_max_attempt=6,
        wait_fixed=3
    )

    atf_logs('802.1X认证成功', 'info')


def test_step_2_8021x_traffic(self):
    """步骤2: 802.1X认证后流量测试"""
    atf_logs('步骤2: 802.1X认证后流量测试', 'info')

    # 创建1x认证后的流量
    gl.STM.PORT1.CreateIPStream(
        Name='P1_1',
        FrameLen=256,
        TxMode='L3_SINGLE_BURST_MODE',
        BurstCount=100,
        DesMac=list(CVarsAndFuncs.P2_host.values())[0],
        SrcMac=list(CVarsAndFuncs.P1_host.values())[0]
    )

    # 测试仪上线用户，启动流量
    gl.STM.PORT1.StartTraffic(StreamNameList=['P1_1'])

    # 等待流量发送完成
    atf_wait('等待流量发送完成', 5)

    # 验证流量统计
    gl.STM.PORT2.CheckStreamStats(
        '验证流量接收',
        stream='P1_1',
        rcv_pkt=100,
        stop_max_attempt=3,
        wait_fixed=2
    )

    # 清除流量配置
    gl.STM.PORT1.DeleteAllStream()


def test_step_3_8021x_logout(self):
    """步骤3: 802.1X用户登出"""
    atf_logs('步骤3: 802.1X用户登出', 'info')

    # 登出
    TestClass.host1.Logout()

    # 验证登出成功
    gl.DUT1.CheckCommand(
        '检查802.1X用户登出',
        cmd='display dot1x connection',
        expect=[],
        not_expect=['testmaster'],
        stop_max_attempt=3,
        wait_fixed=2
    )

    atf_logs('802.1X用户登出成功', 'info')


def teardown_class(cls):
    """清理802.1X配置"""
    atf_logs('清理802.1X配置', 'info')

    # 清除测试仪1x配置
    gl.STM.PORT1.DestroyHost(HostName='host1')
```

### 关键点说明

1. **Host vs Router**:
   - 802.1X使用 `CreateHost` 而非 `CreateRouter`
   - `HostType='802_1x'` - 802.1X认证

2. **设备选择**:
   - 802.1X Client通常使用 `gl.STM.*` (SMB测试仪)

3. **生命周期**:
   - `Config()` - 配置认证参数
   - `StartAuthentication()` - 开始认证
   - `Logout()` - 登出
   - `DestroyHost()` - 销毁Host

---

## 示例3: Portal Client

**场景**: 测试仪模拟Portal客户端，验证Portal认证功能
**API**: CreateHost, Config, StartAuthentication, DestroyHost
**参考云端**: `design_ke` - "portal基础测试 portal 用户上线 portal 用户下线"

### 生成的Python代码（基于云端design_ke）

```python
def test_step_1_portal_authentication(self):
    """步骤1: Portal认证上线"""
    atf_logs('步骤1: Portal认证上线', 'info')

    # 参考云端design_ke: "portal基础测试"
    # 测试仪端口reset
    gl.STM.PORT1.Reset()

    # 创建portal用户
    host_portal = gl.STM.PORT1.CreateHost(
        HostName='host1',
        HostType='portal',
        ConnectRate=100,
        Ipv4Addr='1.1.1.1',
        LocalMac='1-1-1'
    )

    # 配置portal用户
    host_portal.Config(
        UserId="testmaster",
        Password="testmaster"
    )

    # 开始认证
    host_portal.StartAuthentication()

    # 验证认证成功
    gl.DUT1.CheckCommand(
        '检查Portal用户认证成功',
        cmd='display portal user',
        expect=['testmaster', 'Online'],
        expect_count=1,
        stop_max_attempt=6,
        wait_fixed=3
    )

    atf_logs('Portal认证成功', 'info')


def test_step_2_portal_traffic(self):
    """步骤2: Portal认证后流量测试"""
    atf_logs('步骤2: Portal认证后流量测试', 'info')

    # 创建流量
    gl.STM.PORT1.CreateIPStream(
        Name='portal_stream',
        FrameLen=128,
        FrameRate=1000,
        TxMode='L3_SINGLE_BURST_MODE',
        BurstCount=1000,
        DesMac='0002-0002-0002',
        SrcMac='0001-0001-0001',
        DesIP='192.168.2.1',
        SrcIP='192.168.1.1'
    )

    # 发送流量
    gl.STM.PORT1.Run()
    gl.STM.PORT1.WaitFor_TxStop(timeout=60)

    # 验证流量
    gl.STM.PORT2.CheckStreamStats(
        '验证流量接收',
        stream='portal_stream',
        rcv_pkt=1000,
        stop_max_attempt=3,
        wait_fixed=2
    )

    # 清理
    gl.STM.PORT1.Stop()
    gl.STM.PORT1.DeleteAllStream()


def teardown_class(cls):
    """清理Portal配置"""
    atf_logs('清理Portal配置', 'info')

    # 清除测试仪portal配置
    gl.STM.PORT1.DestroyHost(HostName='host1')
```

### 关键点说明

1. **Host类型**:
   - `HostType='portal'` - Portal认证

2. **设备选择**:
   - Portal Client通常使用 `gl.STM.*`

3. **特殊操作**:
   - `Reset()` - 重置端口（Portal认证前需要）

---

## 示例4: DHCPv6 Client

**场景**: 测试仪模拟DHCPv6客户端
**API**: CreateRouter (dhcpv6client), SetSession, Enable

### 生成的Python代码

```python
def test_step_1_dhcpv6_client_online(self):
    """步骤1: DHCPv6客户端上线"""
    atf_logs('步骤1: DHCPv6客户端上线', 'info')

    # 创建DHCPv6 Client
    dhcphost1 = gl.TC.PORT1.CreateRouter(
        RouterName="dhcphost1",
        RouterType="dhcpv6client"
    )

    # 配置DHCPv6 Client
    dhcphost1.SetSession(
        Count=10,
        LocalMac='00:00:00:19:85:11',
        IaPd=True,  # 请求前缀委托
        FlagGateway=True,
        FlagBroadcast=True
    )

    # 客户端上线
    dhcphost1.Enable()
    atf_wait('等待客户端上线完成', 10)

    # 验证上线成功
    gl.DUT1.CheckCommand(
        '检查DHCPv6服务器上线成功',
        cmd='display dhcpv6 server ip-in-use',
        expect=['IA_NA', 'IA_PD'],
        expect_count=10,
        stop_max_attempt=6,
        wait_fixed=3
    )


def teardown_class(cls):
    """清理DHCPv6 Client"""
    gl.TC.PORT1.StopRouter()
    gl.TC.PORT1.DestroyRouter()
```

---

## 通用生命周期模板

### 模板1: DHCP Client完整流程

```python
# 1. 创建DHCP Client
dhcphost1 = gl.TC.PORT1.CreateRouter(
    RouterName="{CLIENT_NAME}",
    RouterType="dhcpclient"  # 或 "dhcpv6client"
)

# 2. 配置DHCP Client
dhcphost1.SetSession(
    Count={COUNT},
    AutoRetryNum=1,
    LocalMac='{LOCAL_MAC}',
    VlanId1={VLAN_ID},
    FlagGateway=True,
    FlagBroadcast=True
)

# 3. 客户端上线
dhcphost1.Enable()
atf_wait('等待客户端上线完成', 10)

# 4. 验证上线
gl.DUT1.CheckCommand(
    '检查DHCP客户端上线',
    cmd='display dhcp server ip-in-use',
    expect=['Auto(C)'],
    expect_count={COUNT}
)

# 5. 客户端续约
dhcphost1.Renew()

# 6. 客户端下线
dhcphost1.Release()

# 7. 清理
gl.TC.PORT1.StopRouter()
gl.TC.PORT1.DestroyRouter()
```

### 模板2: 802.1X Client完整流程

```python
# 1. 创建802.1X Host
host1 = gl.STM.PORT1.CreateHost(
    HostName='{HOST_NAME}',
    HostType='802_1x',
    ConnectRate=100,
    Ipv4Addr='{IP_ADDR}',
    LocalMac='{MAC_ADDR}'
)

# 2. 配置认证参数
host1.Config(
    EapAuthMethod="md5",
    UserId="{USER_ID}",
    Password="{PASSWORD}"
)

# 3. 开始认证
host1.StartAuthentication()

# 4. 验证认证成功
gl.DUT1.CheckCommand(
    '检查802.1X认证',
    cmd='display dot1x connection',
    expect=['Success']
)

# 5. 登出
host1.Logout()

# 6. 清理
gl.STM.PORT1.DestroyHost(HostName='{HOST_NAME}')
```

---

## 用户模拟类型映射表

| 协议 | RouterType/HostType | 设备类型 | 说明 |
|-----|-------------------|---------|------|
| DHCPv4 | `dhcpclient` | TC | DHCP IPv4客户端 |
| DHCPv6 | `dhcpv6client` | TC | DHCP IPv6客户端 |
| 802.1X | `802_1x` (Host) | STM | 802.1X认证 |
| Portal | `portal` (Host) | STM | Portal认证 |
| PPPoE | `PPPoEClient` | STM | PPPoE客户端（云端缺失） |

---

## 云端KE检索提示

当需要更多用户模拟示例时，检索以下关键词：

```bash
# 检索DHCP Client（完整KE文档）
python .claude/agents/script/data_search_h3c_example.py \
  --description "测试仪模拟DHCP Client 上线 续约 下线" \
  --indexname "design_ke"

# 检索802.1X Client（完整KE文档）
python .claude/agents/script/data_search_h3c_example.py \
  --description "测试仪模拟802.1X Client CreateHost" \
  --indexname "design_ke"

# 检索Portal Client（完整KE文档）
python .claude/agents/script/data_search_h3c_example.py \
  --description "测试仪模拟Portal Client portal认证" \
  --indexname "design_ke"
```

---

**文件说明**:
- 本文件精选了4个高频用户模拟示例（DHCP、802.1X、Portal）
- 所有代码来自云端`design_ke`索引的完整KE文档
- 包含完整的客户端生命周期：创建→配置→上线→验证→下线→清理
- **注意**: PPPoE Client在云端缺失，需要从本地KE库补充

**更新时间**: 2026-03-30
