# test-script-generate Examples 目录

## 文档说明

本目录包含测试仪代码生成的精选示例。所有示例都来自云端Elasticsearch KE库的实际代码和文档。

---

## 设计原则

### 轻量化
- 只精选高频场景（10个示例）
- 总大小约45KB（避免膨胀）
- 快速加载，降低Token消耗

### 高质量
- 所有示例来自云端KE库
- 包含完整的代码和说明
- 参考云端完整KE文档

### 高覆盖
- 覆盖80%的测试仪使用场景
- 配合云端检索达到100%覆盖

---

## 文件列表

### 1. basic_traffic_examples.md
**用途**: 基础流量代码示例
**语言**: 中文描述 + 英文代码
**使用场景**: YAML包含 `_testmaster_config` 且 `traffic_type` 为基础流量

**包含的场景**:
- 示例1: IPv4单播流量发送与统计
- 示例2: 批量流量发送（多端口）
- 示例3: 带VLAN的流量发送
- 示例4: IPv6流量发送
- 示例5: 流量统计清除

**覆盖API**:
- CreateIPStream
- CreateIPv6Stream
- CheckStreamStats
- DeleteAllStream
- Run / Stop
- Clear

**何时使用**:
- 测试仪需要发送流量验证转发功能
- 需要检查流量统计
- 需要测试端口吞吐量

---

### 2. protocol_router_examples.md
**用途**: 协议Router代码示例
**语言**: 中文描述 + 英文代码
**使用场景**: YAML包含 `router_type` (bgp*, ospf*)

**包含的场景**:
- 示例1: BGP IPv4 Router（完整生命周期）
- 示例2: OSPFv3 Router（完整生命周期）
- 示例3: BGP IPv6 Router

**覆盖协议**:
- BGP IPv4/IPv6
- OSPFv2/v3
- Router生命周期管理

**参考云端**:
- `design_ke`: "测试仪模拟BGP_IP46方法KE"（完整文档）
- `design_ke`: "测试仪模拟OSPFv3方法KE"（完整文档）

**何时使用**:
- 需要建立协议邻居关系
- 需要验证路由学习
- 需要测试协议特性

---

### 3. user_simulation_examples.md
**用途**: 用户模拟代码示例
**语言**: 中文描述 + 英文代码
**使用场景**: YAML包含 `router_type` (dhcpclient, 802_1x, portal)

**包含的场景**:
- 示例1: DHCPv4 Client（完整生命周期）
- 示例2: 802.1X Client（完整生命周期）
- 示例3: Portal Client（完整生命周期）
- 示例4: DHCPv6 Client

**覆盖协议**:
- DHCP IPv4/IPv6
- 802.1X认证
- Portal认证

**参考云端**:
- `design_ke`: "测试仪模拟DHCP客户端方法KE"（完整文档）
- `design_ke`: "802.1X_配置基于MAC地址对接入用户进行认证KE"（完整文档）
- `design_ke`: "portal基础测试"（完整文档）

**何时使用**:
- 需要模拟用户上线/下线
- 需要验证认证功能
- 需要测试用户接入

**注意**: PPPoE Client在云端缺失，需从本地KE库补充

---

### 4. engine_stats_examples.md
**用途**: Engine Statistics API 代码示例（GetPortStats、GetStreamStats）
**语言**: 中文描述 + 英文代码
**使用场景**: 需要获取端口或流量统计信息

**包含的场景**:
- 示例1: GetPortStats - 获取单个统计项（返回 `[value]`，使用 `[0]`）
- 示例2: GetPortStats - 获取多个统计项（返回元组，直接使用）
- 示例3: GetStreamStats - 获取单个统计项（返回 `[value]`，使用 `[0]`）
- 示例4: GetStreamStats - 获取多个统计项（返回元组，直接使用）
- 示例5: 清除统计

**覆盖API**:
- GetPortStats（单个参数、多个参数）
- GetStreamStats（单个统计项、多个统计项）
- CleanPortStats

**参考文档**:
- `/home/h16540/project/h16540/测试仪操作/HLAPI_协议接口/22_Engine.ke.md`

**何时使用**:
- 需要获取端口级统计信息（帧数、速率、字节数等）
- 需要获取特定流量流的统计信息
- 需要验证流量转发（丢包、时延等）

**⚠️ 重要**:
- **返回值类型规则**：
  - GetPortStats: 单个参数返回 `[value]`，多个参数返回元组
  - GetStreamStats: 单个统计项返回 `[value]`，多个统计项返回元组
- **常见错误**：
  - 单个参数/统计项时直接使用 `int()` → TypeError
  - 多个参数/统计项时使用 `[0]` → TypeError

---

## 使用方式

### 方式1: 直接引用示例（推荐）

当生成的代码与示例场景匹配时，直接使用示例代码：

```python
# 识别场景: IPv4单播流量
if traffic_type == "ipv4_unicast":
    # 直接引用 basic_traffic_examples.md 示例1
    # 生成对应的代码...
```

### 方式2: 检索云端KE库

当示例不够详细或场景不匹配时，检索云端KE库：

```bash
# 检索更多示例
python .claude/agents/script/data_search_h3c_example.py \
  --description "CreateIPStream 统计" \
  --indexname "example_ke"

python .claude/agents/script/data_search_h3c_example.py \
  --description "测试仪模拟BGP Router" \
  --indexname "design_ke"
```

### 方式3: 参考本地KE库（兜底）

当云端KE库也找不到时，检索本地KE库：

```bash
# 检索本地KE库（如PPPoE）
ls /home/h16540/project/h16540/测试仪操作/*PPPoE*
```

---

## 示例检索流程

```python
def find_testcenter_example(yaml_step):
    """查找合适的测试仪示例"""

    # 1. 确定场景类型
    if 'traffic_type' in yaml_step.params:
        scenario = 'basic_traffic'
    elif 'router_type' in yaml_step.params:
        router_type = yaml_step.params['router_type']
        if router_type in ['bgpv4router', 'bgpv6router', 'ospfv2router', 'ospfv3router']:
            scenario = 'protocol_router'
        elif router_type in ['dhcpclient', 'dhcpv6client', '802_1x', 'portal']:
            scenario = 'user_simulation'
        else:
            scenario = 'unknown'

    # 2. 查找本地examples
    if scenario == 'basic_traffic':
        return search_local_examples('basic_traffic_examples.md', yaml_step)
    elif scenario == 'protocol_router':
        return search_local_examples('protocol_router_examples.md', yaml_step)
    elif scenario == 'user_simulation':
        return search_local_examples('user_simulation_examples.md', yaml_step)

    # 3. 检索云端KE库
    result = search_cloud_ke(yaml_step)
    if result:
        return result

    # 4. 兜底：本地KE库
    return search_local_ke(yaml_step)
```

---

## 示例格式规范

### 基本结构

每个示例文件遵循统一格式：

```markdown
## 示例X: [场景名称]

**场景**: [场景描述]
**API**: [涉及的API]
**参考云端**: [云端KE来源]

### YAML输入示例
```yaml
# YAML示例
```

### 生成的Python代码
```python
# 代码示例
```

### 关键点说明
- [ ] 说明1
- [ ] 说明2
```

### 代码质量标准

1. **完整性**: 包含完整的生命周期（创建→配置→启动→验证→清理）
2. **可运行**: 代码可以直接运行，无需额外修改
3. **注释清晰**: 关键步骤有中文注释说明
4. **错误处理**: 包含必要的验证和检查

---

## 维护指南

### 添加新示例

当发现高频场景缺失时：

1. **确认云端是否有**:
   ```bash
   python .claude/agents/script/data_search_h3c_example.py \
     --description "关键词" \
     --indexname "design_ke"
   ```

2. **如果云端有**:
   - 提取关键代码
   - 添加到对应示例文件
   - 标注云端来源

3. **如果云端没有**:
   - 从本地KE库提取
   - 考虑上传到云端

### 更新现有示例

当云端KE库更新时：

1. 验证示例代码是否仍是最新的
2. 如果有更好的实现，更新示例
3. 保持示例的简洁性（不要变得太复杂）

---

## 与云端KE库的关系

```
examples目录 (45KB, 高频精选)
├── 快速加载
├── 低Token消耗
└── 覆盖80%场景

云端KE库 (design_ke + example_ke)
├── 完整KE文档（BGP、OSPF、DHCP、802.1X、Portal等）
├── 大量代码示例
└── 覆盖70-80%场景

本地KE库 (264KB, 完整知识)
├── 29个KE文件
├── 包含PPPoE等云端缺失的内容
└── 兜底使用
```

**检索优先级**:
1. examples/（快速，80%覆盖）
2. 云端KE库（完整，70-80%覆盖）
3. 本地KE库（兜底，100%覆盖）

---

## 统计信息

| 文件 | 大小 | 示例数量 | 覆盖API |
|-----|------|---------|---------|
| basic_traffic_examples.md | ~15KB | 5个 | CreateIPStream, CheckStreamStats等 |
| protocol_router_examples.md | ~18KB | 3个 | CreateRouter, BgpV4SetSession等 |
| user_simulation_examples.md | ~20KB | 4个 | CreateRouter, CreateHost等 |
| engine_stats_examples.md | ~12KB | 5个 | GetPortStats, GetStreamStats等 |
| **总计** | **~65KB** | **17个** | **35+ API** |

---

**说明**:
- 本目录精选12个高频测试仪示例
- 所有示例来自云端KE库（design_ke、example_ke）
- 配合云端检索和本地KE库，实现100%覆盖
- 建议定期更新以保持与云端KE库同步

**更新时间**: 2026-03-30
