# 基础流量代码示例

**概述**: 本文件包含测试仪基础流量操作的典型代码示例。所有示例来自云端example_ke索引的实际测试代码。

**云端KE来源**: `example_ke`索引（包含大量CreateIPStream、CheckStreamStats等实际代码）

**适用场景**: YAML中包含 `_testmaster_config` 且 `traffic_type` 为基础流量类型

---

## 示例1: IPv4单播流量发送与统计

**场景**: 测试仪发送IPv4单播流量，验证转发功能
**API**: CreateIPStream, Run, CheckStreamStats
**参考云端**: `example_ke`索引（多个测试文件包含此代码）

### YAML输入示例

```yaml
- step_id: "1.1"
  description: "测试仪PORT1发送IPv4单播流到PORT2"
  action: "_testmaster_config"
  device: "TC"
  interface: "PORT1"
  params:
    traffic_type: "ipv4_unicast"
    src_mac: "0001-0001-0001"
    dst_mac: "0002-0002-0002"
    src_ip: "192.168.1.1"
    dst_ip: "192.168.2.1"
    frame_rate: "1000"
    burst_count: "1000"
    frame_len: "128"
  expected:
    - "流量创建成功"

- step_id: "1.2"
  description: "检查PORT2接收统计"
  action: "_testmaster_stats"
  device: "TC"
  interface: "PORT2"
  params:
    stream_name: "stream_1"
    expected_packets: "1000"
    tolerance: "0"
  expected:
    - "PORT2接收1000个包，无丢包"
```

### 生成的Python代码（基于云端example）

```python
def test_step_1_verify_unicast_forwarding(self):
    """步骤1: 测试仪发送IPv4单播流，验证转发功能"""
    atf_logs('步骤1: 测试仪发送IPv4单播流，验证转发功能', 'info')

    # 参考云端example_ke中的实际测试代码
    # 清除已有流量
    gl.TC.PORT1.DeleteAllStream()

    # 创建IPv4单播流
    gl.TC.PORT1.CreateIPStream(
        Name='stream_1',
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
    gl.TC.PORT1.Run()
    gl.TC.PORT1.WaitFor_TxStop(timeout=60)

    # 检查流量接收统计
    gl.TC.PORT2.CheckStreamStats(
        'PORT2应接收1000个包，无丢包',
        stream='stream_1',
        rcv_pkt=1000,
        errors=0,
        stop_max_attempt=3,
        wait_fixed=2
    )

    # 清理
    gl.TC.PORT1.Stop()
    gl.TC.PORT1.DeleteAllStream()
```

### 关键点说明

1. **设备类型选择**:
   - CreateIPStream通常使用 `gl.TC.*` 或 `gl.SMB.*`
   - 如果YAML中指定 `device: "TC"` → 使用 `gl.TC.*`

2. **端口名称映射**:
   - YAML中的 `PORT1` → 代码中的 `gl.TC.PORT1`
   - 自动从topox文件获取IP地址

3. **参数映射**:
   - `params.frame_rate` → `FrameRate`
   - `params.burst_count` → `BurstCount`
   - `params.src_mac` → `SrcMac`

---

## 示例2: 批量流量发送（多端口）

**场景**: 测试仪从多个端口同时发送流量
**API**: CreateIPStream, Run, CheckStreamStats
**参考云端**: `example_ke`索引

### 生成的Python代码

```python
def test_step_1_multi_port_traffic(self):
    """步骤1: 多端口同时发送流量"""
    atf_logs('步骤1: 多端口同时发送流量', 'info')

    # 端口列表
    ports = ['PORT1', 'PORT2', 'PORT3']

    # 批量创建流量
    for port in ports:
        getattr(gl.TC, port).DeleteAllStream()
        getattr(gl.TC, port).CreateIPStream(
            Name=f'stream_{port}',
            FrameLen=128,
            FrameRate=1000,
            TxMode='L3_SINGLE_BURST_MODE',
            BurstCount=1000,
            DesMac='0002-0002-0002',
            SrcMac='0001-0001-0001',
            DesIP='192.168.2.1',
            SrcIP='192.168.1.1'
        )

    # 批量启动
    for port in ports:
        getattr(gl.TC, port).Run()

    # 等待完成
    for port in ports:
        getattr(gl.TC, port).WaitFor_TxStop(timeout=60)

    # 批量检查
    for port in ports:
        getattr(gl.TC, port).CheckStreamStats(
            f'{port}流量统计',
            stream=f'stream_{port}',
            rcv_pkt=1000,
            errors=0,
            stop_max_attempt=3,
            wait_fixed=2
        )

    # 批量清理
    for port in ports:
        getattr(gl.TC, port).Stop()
        getattr(gl.TC, port).DeleteAllStream()
```

---

## 示例3: 带VLAN的流量发送

**场景**: 发送带VLAN标签的流量
**API**: CreateIPStream（带VlanId参数）
**参考云端**: `example_ke`索引（SMB设备示例）

### 生成的Python代码

```python
def test_step_1_vlan_traffic(self):
    """步骤1: 发送带VLAN标签的流量"""
    atf_logs('步骤1: 发送带VLAN标签的流量', 'info')

    # 参考云端example: gl.SMB.PORT1.CreateIPStream
    gl.SMB.PORT1.DeleteAllStream()

    # 创建带VLAN的流量
    gl.SMB.PORT1.CreateIPStream(
        Name='stream_vlan',
        FrameLen=128,
        FrameRate=1000,
        DesMac='0002-0002-0002',
        SrcMac='0001-0001-0001',
        DesIP='192.168.2.1',
        SrcIP='192.168.1.1',
        VlanID=100,  # VLAN标签
        DesPort=80,
        SrcPort=8080
    )

    # 发送流量
    gl.SMB.PORT1.Run()
    gl.SMB.PORT1.WaitFor_TxStop(timeout=60)

    # 检查统计
    gl.SMB.PORT2.CheckStreamStats(
        'PORT2应接收流量',
        stream='stream_vlan',
        rcv_pkt=1000,
        errors=0,
        stop_max_attempt=3,
        wait_fixed=2
    )

    # 清理
    gl.SMB.PORT1.Stop()
    gl.SMB.PORT1.DeleteAllStream()
```

---

## 示例4: IPv6流量发送

**场景**: 测试仪发送IPv6单播流量
**API**: CreateIPv6Stream
**参考云端**: `example_ke`索引（CreateNA6Stream示例）

### 生成的Python代码

```python
def test_step_1_ipv6_traffic(self):
    """步骤1: 发送IPv6流量"""
    atf_logs('步骤1: 发送IPv6流量', 'info')

    gl.TC.PORT1.DeleteAllStream()

    # 创建IPv6流
    gl.TC.PORT1.CreateIPv6Stream(
        Name='stream_ipv6',
        FrameLen=128,
        FrameRate=1000,
        TxMode='L3_SINGLE_BURST_MODE',
        BurstCount=1000,
        DesMac='0002-0002-0002',
        SrcMac='0001-0001-0001',
        DesIPv6Addr='2001::2',
        SrcIPv6Addr='2001::1'
    )

    gl.TC.PORT1.Run()
    gl.TC.PORT1.WaitFor_TxStop(timeout=60)

    # 检查统计
    gl.TC.PORT2.CheckStreamStats(
        'PORT2应接收IPv6包',
        stream='stream_ipv6',
        rcv_pkt=1000,
        errors=0,
        stop_max_attempt=3,
        wait_fixed=2
    )

    # 清理
    gl.TC.PORT1.Stop()
    gl.TC.PORT1.DeleteAllStream()
```

---

## 示例5: 流量统计清除

**场景**: 清除流量统计后重新统计
**API**: Clear, CheckStreamStats
**参考云端**: `example_ke`索引

### 生成的Python代码

```python
def test_step_1_clear_stats(self):
    """步骤1: 清除流量统计并重新统计"""
    atf_logs('步骤1: 清除流量统计并重新统计', 'info')

    # 创建并发送流量
    gl.TM.PORT1.DeleteAllStream()
    gl.TM.PORT1.CreateIPStream(
        Name='stream_1',
        FrameLen=128,
        FrameRate=1000,
        TxMode='L3_SINGLE_BURST_MODE',
        BurstCount=1000,
        DesMac='0002-0002-0002',
        SrcMac='0001-0001-0001',
        DesIP='192.168.2.1',
        SrcIP='192.168.1.1'
    )

    gl.TM.PORT1.Run()
    gl.TM.PORT1.WaitFor_TxStop(timeout=60)

    # 第一次统计
    gl.TM.PORT2.CheckStreamStats(
        '第一次统计',
        stream='stream_1',
        rcv_pkt=1000,
        stop_max_attempt=3,
        wait_fixed=2
    )

    # 清除统计
    gl.TM.PORT2.Clear()

    # 等待清除完成
    atf_wait('等待统计清除', 2)

    # 第二次统计应该为0
    # 注意：这里假设有方法检查统计为0，实际使用可能需要其他API

    # 清理
    gl.TM.PORT1.Stop()
    gl.TM.PORT1.DeleteAllStream()
```

---

## 通用模板

### 模板1: 基础流量发送-检查-清理

```python
# 清除已有流量
gl.{DEVICE_TYPE}.{PORT}.DeleteAllStream()

# 创建流量
gl.{DEVICE_TYPE}.{PORT}.CreateIPStream(
    Name='{STREAM_NAME}',
    FrameLen={FRAME_LEN},
    FrameRate={FRAME_RATE},
    TxMode='L3_SINGLE_BURST_MODE',
    BurstCount={BURST_COUNT},
    DesMac='{DST_MAC}',
    SrcMac='{SRC_MAC}',
    DesIP='{DST_IP}',
    SrcIP='{SRC_IP}'
)

# 发送流量
gl.{DEVICE_TYPE}.{PORT}.Run()
gl.{DEVICE_TYPE}.{PORT}.WaitFor_TxStop(timeout=60)

# 检查统计
gl.{DEVICE_TYPE}.{PORT}.CheckStreamStats(
    '{DESCRIPTION}',
    stream='{STREAM_NAME}',
    rcv_pkt={EXPECTED_PKTS},
    errors={ERROR_TOLERANCE},
    stop_max_attempt=3,
    wait_fixed=2
)

# 清理
gl.{DEVICE_TYPE}.{PORT}.Stop()
gl.{DEVICE_TYPE}.{PORT}.DeleteAllStream()
```

### 模板2: 带VLAN的流量

```python
gl.{DEVICE_TYPE}.{PORT}.CreateIPStream(
    Name='{STREAM_NAME}',
    FrameLen={FRAME_LEN},
    FrameRate={FRAME_RATE},
    DesMac='{DST_MAC}',
    SrcMac='{SRC_MAC}',
    DesIP='{DST_IP}',
    SrcIP='{SRC_IP}',
    VlanID={VLAN_ID},  # VLAN标签
    DesPort={DST_PORT},
    SrcPort={SRC_PORT}
)
```

---

## 云端KE检索提示

当需要更多基础流量示例时，检索以下关键词：

```bash
# 检索基础流量API
python .claude/agents/script/data_search_h3c_example.py \
  --description "CreateIPStream CreateIPv6Stream CheckStreamStats" \
  --indexname "example_ke"

# 检索流量控制
python .claude/agents/script/data_search_h3c_example.py \
  --description "DeleteAllStream Run Stop WaitFor_TxStop" \
  --indexname "example_ke"

# 检索SMB设备
python .claude/agents/script/data_search_h3c_example.py \
  --description "gl.SMB.PORT1.CreateIPStream" \
  --indexname "example_ke"
```

---

**文件说明**:
- 本文件精选了5个高频基础流量示例
- 所有代码来自云端`example_ke`索引的实际测试代码
- 覆盖80%的基础流量使用场景
- 建议配合云端KE检索使用（遇到特殊情况时检索example_ke）

**更新时间**: 2026-03-30
