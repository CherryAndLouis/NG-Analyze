# 测试仪模拟SRv6自定义流量构造和检查方法
- 测试仪可以构造SRv6自定义流量，手动通过scapy构造带SRH（Segment Routing Header）的IPv6报文，并通过测试仪端口发送

## 1. 测试仪模拟SRv6自定义流量业务介绍

1. **测试仪构造SRv6自定义流量方法**
   - 测试仪支持custom流量，利用scapy库手动构造SRv6报文（含外层IPv6头、SRH扩展头、内层IPv6载荷）
   - 构造完成后将报文序列化为十六进制字节串，通过 `CreateCustomStream` 接口注入测试仪端口发送
   - 难点：需要正确使用scapy的 `IPv6ExtHdrSegmentRouting` 构造SRH，设置 `segleft`、`addresses`、`len`、`lastentry`、`nh` 等字段

2. **KE作者**
   - 作者: qianxin 57185

---

## 2. 测试仪创建SRv6持续流量

- 注意：网络拓扑中DUTx/RTx为网络设备，TM/SMB/TC等一般为网络测试仪
- 创建的流为持续发送流（L3_CONTINUOUS_MODE）
- SRv6流量需先用scapy构造好报文字节，再通过 `CreateCustomStream` 下发

---

### 2.1 测试仪构造SRv6 BSID引流的custom流量

- 本节说明如何构建携带SRH（Segment Routing Header）的SRv6报文，并通过测试仪发送，用于验证SR-Policy BSID引流功能
- 外层IPv6目的地址设为 BSID，SRH中携带Segment List，内层IPv6为业务报文
- 本示例流为持续流量

#### 2.1.1 **脚本片段测试组网（设备+连接）**

- 测试网络拓扑和脚本代码片段如下：
- 示例构造报文流向为 TM.PORT1 -> DUT1 -> DUT2/DUT3/DUT4 -> TM.PORT2

```python
devices:
    DUT1, DUT2, DUT3, DUT4, TM                  #待测设备
ports:                                            #待测设备的接口
    DUT1[PORT1]
    DUT1[PORT2]
    DUT2[PORT1]
    DUT2[PORT2]
    DUT3[PORT1]
    DUT3[PORT2]
    DUT4[PORT1]
    TM[PORT1]
    TM[PORT2]
links:                                            #设备间的接口连线
    link1: DUT1.PORT1 to TM.PORT1
    link2: DUT1.PORT2 to DUT2.PORT1
    link3: DUT2.PORT2 to DUT3.PORT1
    link4: DUT3.PORT2 to DUT4.PORT1
    link5: DUT4.PORT1 to TM.PORT2
```

#### 2.1.2 **脚本片段示例**

```python
from scapy.all import Ether, IPv6, bytes_hex, IPv6ExtHdrSegmentRouting

## 使用scapy构造SRv6报文
## 报文结构：Ether / 外层IPv6（dst=BSID, nh=43/SRH） / SRH扩展头 / 内层IPv6（业务载荷）
## 提取DUT1 PORT2接口的MAC地址，作为以太帧目的地址（走三层转发）
data = Ether(
    dst=IPAddress.format_mac_address(gl.DUT1.PORT2.mac, splitchar=':'),   # 必选，DUT1 PORT2接口的MAC地址
    src=IPAddress.format_mac_address(CVars.mac1, splitchar=':')           # 可选，自定义源MAC
) / \
IPv6(
    dst=CVars.bsid,       # 必选，str。外层IPv6目的地址，即SR-Policy的BSID
    src='123::4',         # 可选，str。外层IPv6源地址
    nh=43                 # 必选，int。Next Header=43，表示后跟Segment Routing扩展头
) / \
IPv6ExtHdrSegmentRouting(
    segleft=2,            # 必选，int。当前剩余待访问的Segment数量（初始值=地址总数-1）
    addresses=["C::1", "D::1", "E::1"],  # 必选，list。Segment List（逆序填写，索引0为当前激活SID）
    len=6,                # 必选，int。SRH长度字段（单位：8字节，计算公式：2*N，N为地址数）
    lastentry=2,          # 必选，int。Segment List中最后一个条目的索引（=地址数-1）
    nh=41                 # 必选，int。Next Header=41，表示后跟内层IPv6报文
) / \
IPv6(
    dst='5::1',           # 必选，str。内层IPv6目的地址（业务报文目的）
    src='6::6'            # 可选，str。内层IPv6源地址（业务报文源）
)

## 将scapy报文对象序列化为十六进制字节串
data = bytes_hex(data).decode()

## 在TM.PORT1端口创建SRv6 custom持续流量
gl.TM.PORT1.CreateCustomStream(
    Name='uni1',                              # 必选，str。流量名称
    FrameRate=CVars.frameRate * CVars.num,    # 必选，int。发送速率（fps）
    FrameLen=CVars.frameLen,                  # 可选，int。报文帧长（字节,seglist多的话,这个值要足够大）
    TxMode='L3_CONTINUOUS_MODE',             # 必选，str。发送模式，持续发送为 L3_CONTINUOUS_MODE
    ProHeader=data                            # 必选，str。报文内容（十六进制字节串）
)

## 启动TM.PORT1端口流量发送
gl.TM.PORT1.Run()

## 检查DUT2侧测试仪接收端（TM.PORT2）收包速率是否符合预期
gl.TM.PORT2.CheckPortStats(
    '检查DUT2侧测试仪收包速度',
    rx_rate=CVars.frameRate,      # 必选，int。期望接收速率（fps）
    errors=5,                     # 可选，int。允许误差范围（fps）
    stop_max_attempt=13,          # 可选，int。最大重试次数
    wait_fixed=2                  # 可选，int。每次重试等待时间（秒）
)
```

#### 2.1.3 **约束条件**

- 上述仅为脚本片段，实际生成时**需转为实际组网中的接口和设备**
- **SRH字段说明**：
  - `segleft`：当前激活Segment的倒计索引，初始值通常 = 地址总数 - 1
  - `addresses`：Segment List按**逆序**填写（索引0为当前激活SID，即最近一跳的SID）
  - `len`：SRH长度，计算公式为 `2 × 地址数`，每个IPv6地址占16字节（2个8字节单位）
  - `lastentry`：Segment List最大索引，= 地址数 - 1
  - `nh=43`（外层IPv6 Next Header）表示SRH扩展头，`nh=41`（SRH Next Header）表示内层IPv6
- **注意**：外层IPv6目的地址必须为SRv6-Policy的BSID，以触发DUT的Policy引流
- **注意**：以太帧目的MAC必须为测试仪连接的设备接口MAC，以走三层转发
- **注意**：`CreateCustomStream` 的 `ProHeader` 参数必须为十六进制字节串（由 `bytes_hex(data).decode()` 生成）
- **注意**：流量检查不要自创封装函数，严格按照以上脚本片段样式去生成

---

### 2.2 测试仪构造多Segment SRv6流量（Segment List超过3跳）

- 本节说明如何构建携带更多Segment（超过3跳）的SRv6报文，适用于验证多跳SR-Policy路径
- 本示例流为持续流量

#### 2.2.1 **脚本片段测试组网（设备+连接）**

- 测试网络拓扑和脚本代码片段如下：
- 示例构造报文流向为 TM.PORT1 -> DUT1 -> 多跳路径 -> TM.PORT2

```python
devices:
    DUT1, DUT2, DUT3, DUT4, TM                  #待测设备
ports:                                            #待测设备的接口
    DUT1[PORT1]
    DUT1[PORT2]
    DUT2[PORT1]
    DUT2[PORT2]
    DUT3[PORT1]
    DUT3[PORT2]
    DUT4[PORT1]
    TM[PORT1]
    TM[PORT2]
links:                                            #设备间的接口连线
    link1: DUT1.PORT1 to TM.PORT1
    link2: DUT1.PORT2 to DUT2.PORT1
    link3: DUT2.PORT2 to DUT3.PORT1
    link4: DUT3.PORT2 to DUT4.PORT1
    link5: DUT4.PORT1 to TM.PORT2
```

#### 2.2.2 **脚本片段示例**

```python
from scapy.all import Ether, IPv6, bytes_hex, IPv6ExtHdrSegmentRouting

## 构造多跳（4个Segment）SRv6报文
## Segment List共4个地址，segleft=3，len=8，lastentry=3
segment_list = [
    CVars.seg1,   # 索引0，当前激活SID（最近一跳）
    CVars.seg2,
    CVars.seg3,
    CVars.seg4,   # 索引3，最后一个SID（最远一跳）
]

data = Ether(
    dst=IPAddress.format_mac_address(gl.DUT1.PORT2.mac, splitchar=':'),
    src=IPAddress.format_mac_address(CVars.mac1, splitchar=':')
) / \
IPv6(
    dst=CVars.bsid,
    src=CVars.srcIpv6,
    nh=43
) / \
IPv6ExtHdrSegmentRouting(
    segleft=3,                    # 4个Segment，初始segleft=3
    addresses=segment_list,       # Segment List（逆序填写）
    len=8,                        # 4个地址，len=2*4=8
    lastentry=3,                  # 最大索引=4-1=3
    nh=41
) / \
IPv6(
    dst=CVars.innerDst,
    src=CVars.innerSrc
)

## 序列化为十六进制字节串
data = bytes_hex(data).decode()

## 创建并发送SRv6 custom流量
gl.TM.PORT1.CreateCustomStream(
    Name='srv6_multi_seg',
    FrameRate=CVars.frameRate * CVars.num,
    FrameLen=CVars.frameLen,
    TxMode='L3_CONTINUOUS_MODE',
    ProHeader=data
)

gl.TM.PORT1.Run()

## 检查接收端收包速率
gl.TM.PORT2.CheckPortStats(
    '检查TM.PORT2收包速率（多跳SRv6）',
    rx_rate=CVars.frameRate,
    errors=5,
    stop_max_attempt=13,
    wait_fixed=2
)
```

#### 2.2.3 **约束条件**

- 上述仅为脚本片段，实际生成时**需转为实际组网中的接口和设备**
- **多Segment计算规则**：
  - `segleft` = 地址总数 - 1
  - `len` = 2 × 地址总数
  - `lastentry` = 地址总数 - 1
- **注意**：`addresses` 中Segment的顺序遵循SRv6规范，**逆序**排列（索引0为当前激活SID，最高索引为最终目的SID）
- **注意**：流量检查不要自创封装函数，严格按照以上脚本片段样式去生成

---

## 3. 约束条件

1. **参考条件**
   - KE仅为代码片段，脚本片段与上文的脚本片段测试组网强相关，新生成的脚本必须基于conftest的上下文
   - 注意，**本示例针对测试仪端口没有对应routeblock情况下，通过scapy自定义构造SRv6报文发送**

2. **scapy SRv6关键字段速查表**

   | 字段 | 所属层 | 含义 | 典型值（3 Segment） |
   |------|--------|------|---------------------|
   | `nh=43` | 外层IPv6 | Next Header = SRH | 43 |
   | `segleft` | SRH | 剩余Segment数（倒计） | 地址数-1 |
   | `addresses` | SRH | Segment List（逆序填写） | ["C::1","D::1","E::1"] |
   | `len` | SRH | SRH长度（单位8字节） | 2×地址数 |
   | `lastentry` | SRH | Segment List最大索引 | 地址数-1 |
   | `nh=41` | SRH | Next Header = 内层IPv6 | 41 |

3. **`CreateCustomStream` 关键参数说明**
   - `ProHeader`：必须为十六进制字节串，通过 `bytes_hex(data).decode()` 从scapy报文对象转换
   - `TxMode`：持续流量使用 `'L3_CONTINUOUS_MODE'`
   - 流量发送前必须调用 `gl.TM.PORT1.Run()` 启动端口

4. **注意**：本文档中 `CVars.xxx` 均来自 `conftest.py` 中 `CVarsAndFuncs` 类，实际使用时需根据conftest上下文填写正确变量名
