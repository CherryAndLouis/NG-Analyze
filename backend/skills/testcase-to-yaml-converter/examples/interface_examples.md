# 接口类型使用示例文档

## 文档说明

本文档包含从 SKILL.md 步骤1.6提取的接口类型完整示例。
所有代码示例保持英文，描述性文字使用中文。

---

## 1. 物理接口使用示例

### 从 topox 提取物理接口

```python
import xml.etree.ElementTree as ET

def parse_topox_interfaces(topox_file: str) -> Dict:
    """
    从 topox 文件中提取设备端口映射

    Args:
        topox_file: topox 文件路径

    Returns:
        设备端口映射字典
        {
            "RT1": ["PORT1", "PORT2"],
            "RT2": ["PORT1", "PORT2"]
        }
    """
    tree = ET.parse(topox_file)
    root = tree.getroot()

    interfaces = {}
    for device in root.findall('.//DEVICE'):
        device_name = device.find('.//NAME').text
        ports = device.findall('.//PORT')
        port_names = [p.find('.//NAME').text for p in ports]
        interfaces[device_name] = port_names

    return interfaces

# 使用示例
interfaces = parse_topox_interfaces("default.topox")
print(f"设备端口映射: {interfaces}")
```

### 物理接口参数生成

```yaml
schema:
  parameters:
    interface_name:
      type: string
      required: true
      description: "RT1的PORT1接口（从topox获取）"
      default: "{gl.RT1.PORT1.intf}"    # 使用花括号占位符
```

### tasks 中的使用

```yaml
tasks:
  - device: "RT1"
    commands:
      - "system-view"
      - "interface {gl.RT1.PORT1.intf}"    # 会被替换为实际接口
      - "ip address 192.168.1.1 24"
```

---

## 2. 虚拟接口使用示例

### 虚拟接口类型

常见的虚拟接口类型：
- LoopBack 接口：`LoopBack0`, `LoopBack1`
- VLAN 接口：`Vlan-interface10`, `Vlan-interface100`
- 聚合接口：`Route-Aggregation1`, `Bridge-Aggregation1`
- 子接口：`10GE1/0/1.100`

### 虚拟接口参数生成

```yaml
schema:
  parameters:
    loopback_name:
      type: string
      required: true
      description: "Loopback 接口名称"
      default: "LoopBack0"    # 直接使用接口名
```

### tasks 中的使用

```yaml
tasks:
  - device: "RT1"
    commands:
      - "system-view"
      - "interface LoopBack0"    # 直接使用接口名
      - "ip address 1.1.1.1 32"
```

---

## 3. 接口类型判断流程

### 判断标准

**标准 1**: 检查是否明确指定虚拟接口类型
```bash
grep -i "LoopBack\|Vlan-interface\|Route-Aggregation\|Bridge-Aggregation" test_case.yaml
```
- ✅ 包含 `LoopBack` → 使用虚拟接口 `LoopBack0`
- ✅ 包含 `Vlan-interface` → 使用虚拟接口 `Vlan-interface100`

**标准 2**: 检查是否为纯配置测试
```bash
grep -E "配置|修改|删除|验证" test_case.yaml
```
- ✅ 纯配置、验证测试 → 优先使用虚拟接口

**标准 3**: 默认使用物理接口
- ✅ 以上标准都不满足 → 使用 topox 中的物理接口

### 流程图

```
1. 读取 default.topox，提取设备端口列表
   └─ RT1: [PORT1, PORT2], RT2: [PORT1, PORT2]

2. 判断接口类型
   ├─ 测试用例明确需要虚拟接口？
   │  └─ 是 → 使用虚拟接口（LoopBack0、Vlan-interface100等）
   └─ 否 → 使用物理接口（从 topox 提取）

3. 生成接口参数
   ├─ 物理接口：default: "{gl.RT1.PORT1.intf}"
   └─ 虚拟接口：default: "LoopBack0"

4. 验证接口可用性
   ├─ 物理接口：确保在 topox 中定义
   └─ 虚拟接口：需要在脚本中创建
```

---

## 4. 完整示例对比

### 示例 1: 使用物理接口

**测试用例**: OSPF 邻居状态验证

```yaml
schema:
  parameters:
    interface_name:
      type: string
      required: true
      description: "RT1 的 PORT1 接口"
      default: "{gl.RT1.PORT1.intf}"

tasks:
  - name: "配置 OSPF"
    action: send_cmd
    device: "RT1"
    commands:
      - "system-view"
      - "ospf 1"
      - "area 0"
      - "quit"
      - "interface {gl.RT1.PORT1.intf}"    # 使用物理接口
      - "ospf enable 1 area 0"
      - "return"
```

### 示例 2: 使用虚拟接口

**测试用例**: Loopback 接口配置

```yaml
schema:
  parameters:
    loopback_name:
      type: string
      required: true
      description: "Loopback 接口名称"
      default: "LoopBack0"

tasks:
  - name: "配置 Loopback 接口"
    action: send_cmd
    device: "RT1"
    commands:
      - "system-view"
      - "interface LoopBack0"    # 使用虚拟接口
      - "ip address 1.1.1.1 32"
      - "return"
```

---

## 使用说明

本文档中的代码示例可以直接参考使用。所有代码保持英文格式，符合编程规范。

如需了解更多细节，请参考 SKILL.md 中的步骤1.6。
