---
name: network-conftest-generator
description: 生成并配置用于新华三技术有限公司H3C网络设备自动化的 pytest `conftest.py`，`conftest.py`文件主要负责测试背景搭建和测试背景清理。
---

# 网络测试环境生成器

## 目标
参考工作流程制定`Todo List`, 按照任务列表, 生成 `conftest.py` 文件，该文件是网络设备测试背景的代码文件。它负责测试背景搭建和测试背景清理，确保所有网络测试用例在统一的组网环境中执行并提供设备资源、拓扑配置和测试数据的共享机制。


## 核心资源：：H3C 知识库检索指南
**重要策略：** 检索必须遵循 **“循环迭代”** 和 **“全库扫描”** 的原则。

**可用知识库（每一轮检索都必须覆盖以下所有库）：**
6. **design_ke** (用户设计经验库)
1. **background_ke** (历史背景库，conftest.py代码仓库)
2. **v9_press_example** (常见组网配置库)
3. **example_ke** (测试用例实现库)
4. **cmd_ke** (具体的命令行/配置参数库)
5. **press_config_des** (标准化配置步骤/流程)



**知识库检索脚本：**

使用一下`bash`脚本可以完成指定的知识库检索。
1. **design_ke库检索，存储用户历史测试经验，需要优先重点参考**: 需要配置时间段策略
   ```bash
   /opt/coder/venvs/comware-test/bin/python {当前skill路径}/script/data_search_h3c_example.py --description "IGMP snooping查询组" --indexname "design_ke"
   ```

2. **background_ke库检索，该库有历史背景背景代码conftest.py**: 搭建DPI功能，必须检索
   ```bash
   /opt/coder/venvs/comware-test/bin/python {当前skill路径}/script/data_search_h3c_example.py --description "DPI安全测试" --indexname "background_ke"
   ```

3. **v9_press_example库检索，该库有常见的组网配置**: 配置交换机实现多网段互通
   ```bash
   /opt/coder/venvs/comware-test/bin/python {当前skill路径}/script/data_search_h3c_example.py --description "交换机多网段配置" --indexname "v9_press_example"
   ```

4. **example_ke库检索，该库有测试用例的实现代码，包含部分背景配置代码**: DHCP中继测试用例，必须检索
   ```bash
   /opt/coder/venvs/comware-test/bin/python {当前skill路径}/script/data_search_h3c_example.py --description "DHCP中继" --indexname "example_ke"
   ```

5. **cmd_ke库检索，用于存储网络设备命令行**: 配置接口IP地址
   ```bash
   /opt/coder/venvs/comware-test/bin/python {当前skill路径}/script/data_search_h3c_example.py --description "ip address " --indexname "cmd_ke"

   /opt/coder/venvs/comware-test/bin/python {当前skill路径}/script/data_search_h3c_example.py --description "配置接口IP地址" --indexname "cmd_ke"
   ```

6. **press_config_des库检索，存储标准化的配置步骤说明，提供详细的配置流程和参数说明。**: 需要配置时间段策略
   ```bash
   /opt/coder/venvs/comware-test/bin/python {current_skill_path}/script/data_search_h3c_example.py --description "时间段配置" --indexname "press_config_des"
   ```




## 工作流程

### 步骤 0：加载 Local KE（最高优先级）

**在开始任何工作之前，必须首先加载本地知识库！**

#### 0.0 强制读取 gl_object_properties.md（⭐ 新增）

**⚠️ 最高优先级：必须在开始任何工作前读取！**

1. **强制读取**：
   ```bash
   使用 Read 工具读取 /home/h16540/.claude/skills/network-conftest-generator/knowledge/gl_object_properties.md
   ```

2. **强制遵守原则**：
   - 物理接口的IP地址、MAC地址等属性必须使用gl对象引用
   - 严禁硬编码物理接口的IP地址
   - 必须理解物理接口与逻辑接口的区别

3. **关键属性参考**：
   - 物理接口IP: `gl.DUTx.PORTx.ip` / `gl.DUTx.PORTx.mask`
   - 物理接口名称: `gl.DUTx.PORTx.l3intf` (三层口) / `gl.DUTx.PORTx.l2intf` (二层口)
   - 设备名称: `gl.DUTx.name`
   - 设备IP: `gl.DUTx.ip`

4. **必须理解：interface_connectivity字段语义**：
   - ⚠️ testCase.json中的`interface_connectivity`字段（包括`ip`/`ipv6`/`peer_ip`/`peer_ipv6`）**仅用于测试设计文档**，**不是配置指令**
   - ⚠️ **无论字段名是`ip`还是`ipv6`，处理方式完全相同**：不生成物理接口IP配置命令
   - ✅ 物理接口IP由topox映射到gl对象（`gl.DUTx.PORTx.ip6`），**不需要在conftest.py中配置**
   - ✅ 仅Loopback等逻辑接口需要在conftest.py中创建并配置IP

#### 0.1 强制读取 background/*.md + 读取 background/conftest.py（参考）

**区分读取**：`background/*.md` 是顶层设计文档（强制），`background/conftest.py` 是参考代码。

1. **强制读取 background/*.md**：
   ```bash
   使用 Read 工具读取 /home/h16540/project/h16540/Local KE/background/ 目录下的所有 .md 文件
   ```

2. **参考读取 background/conftest.py**：
   ```bash
   使用 Read 工具读取 /home/h16540/project/h16540/Local KE/background/conftest.py（如果存在）
   ```

3. **智能模块匹配**：
   - 如果当前测试模块名称（如 "OSPF"、"BGP"、"ARP"）与某个 background 文件名匹配，**优先读取该文件**
   - 例如：测试 OSPF 模块时，优先读取 `OSPF.md`、`ospf.md`、`conftest_ospf.py`（如果存在）
   - 如果没有匹配文件，则读取所有 background 文件

4. **强制遵守原则**：
   - `background/*.md` 中的内容是**顶层设计约束**，必须严格遵守
   - 如果 background/*.md 文档中的要求与云端 KE 冲突，以 background/*.md 为准
   - `background/conftest.py` 作为参考代码
   - 不得跳过或忽视 background/*.md 文档中的任何要求

#### 0.2 检索本地命令参考

使用 `grep` 检索 `cmd/cmd.txt` 获取本地命令参考：

```bash
grep -i "<关键词>" /home/h16540/project/h16540/Local\ KE/cmd/cmd.txt | grep -v '^#'
```

**关键词来源**：
- **优先**：从用户输入中提取核心名词（如"OSPF"、"BGP"、"VLAN"）
- **次选**：从当前 topox 文件中提取的协议/功能名称
- **补充**：在步骤2的动态检索循环中，每轮使用新的关键词重新检索

**注意**：
- `cmd/cmd.txt` 是**参考级别**，仅用于命令行提示
- 不需要在步骤 0 读取 `design/`、`example/` 等目录
- Local KE 的设计经验和示例代码由云端 KE 补充

#### 0.3 优先级链

遵循以下优先级链：
1. **强制**：`background/*.md` - 顶层设计约束，必须遵守
2. **参考**：`background/conftest.py` - 历史背景代码，仅参考
3. **强制**：`测试仪操作/` - 最高优先级
4. **参考**：云端 KE（design_ke、example_ke、cmd_ke 等）
5. **参考**：`Local KE/cmd/cmd.txt` - 命令行提示
6. **参考**：`Local KE/design/*.md` - 设计经验（云端检索后的补充）

#### 0.4 Local KE 加载检查清单

- [ ] 使用 Read 工具读取了 `background/*.md`（强制，顶层设计约束）
- [ ] 使用 Read 工具读取了 `background/conftest.py`（参考，如果存在）
- [ ] 使用 grep 检索了 `cmd/cmd.txt` 获取命令参考
- [ ] 应用智能模块匹配：如果模块名匹配文件名，优先读取该文件
- [ ] 理解 background/*.md 中的强制要求，必须严格遵守
- [ ] 理解 background/conftest.py 是参考代码，不强制遵守

---

### 步骤 1：初始化检查
目标：确保工作区内存在一个可用的 `conftest.py` 基准文件。

1. **检查文件**：使用 `Ls` 检查当前工作区是否存在 `conftest.py`。
2. **执行拷贝 (如果缺失)**：
   - **若文件不存在**：
     - 读取模版文件：`{当前skill路径}/templates/conftest.py`。
     - 使用cp命令将该文件拷贝到当前工作区中。
     - *（此时工作区内已确保存在 `conftest.py`，继续执行步骤 2）*
   - **若文件已存在**：
     - 直接跳到步骤 2。

### 步骤 2：深度校验与循环知识检索
目标：**这是最关键的一步**，通过**多轮循环并行检索且每轮都遍历所有数据库**，通过动态调整检索词的循环,从宏观到微观完全吃透业务背景，从各个维度（背景+命令+步骤）深刻理解业务，，对比“当前conftest.py文件能力”与“用户实际需求”。

**严禁事项：**
- **严禁**在检索开始前就制定好所有的检索轮次（例如：“我计划第1轮查BGP，第2轮查邻居...”）。这是错误的！
- **必须**执行完一轮检索，**阅读并分析**返回内容后，才能决定下一轮查什么。

**必做事项**
- **Todo List**：每完成一轮的检索，必须**更新Todo List, 但是不要删除步骤4的校验**。
- **后台并发检索**：每轮内部的多个数据库检索命令后台并行执行。


1. **读取现状**
   - 读取当前工作区下 `conftest.py` 的完整内容。
   - 读取拓扑文件（通常是 .topox），获取物理设备列表（如 DUT1, DUT2），了解各个设备间链接方式。
2. **动态检索循环 (The Dynamic Loop)**：
   请严格按照以下算法执行，直到业务逻辑完全清晰：

   - **初始启动 (Seed)**：
     - 提取用户输入中的核心名词（例如用户输入“BGP add-path”，初始词为“BGP add-path”）。

   - **执行循环 (Start Loop)**：
     1. **全库扫描 (Action)**：
        - 使用当前的“关键词”，**后台并发执行 6 次检索命令**，遍历所有 6 个数据库。

     2. **结果分析 (Observation)**：
        - 仔细阅读 6 个库的返回内容。
        - **寻找“未知的已知”**：注意那些在返回结果中出现，但你还不知道具体配置方法的**新术语**。
          - *示例*：你搜索了“BGP”，结果中提到了“需要配置 Route-Reflector 才能生效”。此时，“Route-Reflector”就是检索结果暴露出的新盲区。

     3. **决策判定 (Decision)**：
        - 问自己：我是否已经掌握了完成用户需求所需的每一个具体的命令行、参数取值和配置顺序？
        - **YES** -> 退出循环，进入步骤 3。
        - **NO** -> **更新关键词**。
          - **关键规则**：新的关键词必须**直接来源于上一轮的检索结果**，而不是用户的原始输入。
          - *示例*：下一轮的关键词应调整为“配置 BGP Route-Reflector 命令”，而不是继续搜“BGP”。

     4. **重返第一步**：使用新关键词再次执行全库扫描。

3. **需求对比**：
   - 基于完全理解的业务背景，分析用户的具体测试需求，
   - 检查当前代码内容是否已包含用户所需的逻辑。
   - *注意：如果是刚拷贝的默认模版，通常因缺乏特定配置（如只有单设备）而被判定为“不符合”。*

### 步骤 3：决策与执行
根据步骤 2 的对比结果执行：

#### 情况 A：内容不符合 (Mismatch)
1.  **制定计划 (Todo List)**：
    - 向用户简述修改计划。

⭐ **禁止连通性检查**：
   严禁在 `conftest.py` 中添加任何形式的端口连通性检查，包括但不限于：
   - 端口连通性验证
   - DUT 之间的端口连通性测试
   - DUT 与测试仪之间的端口连通性测试

   **原因**：
   - 端口连通性检查不应该是conftest.py需要做的

2.  **重构代码与查漏补缺**：
    - 在编写具体代码行时，如果发现步骤 2 的检索仍有遗漏，**必须再次触发全库扫描**。
    - 针对 Todo List 中的每一项，确保有明确的数据库检索结果作为支撑，**严禁臆造配置，严禁删除步骤4**。
3.  **覆盖写入**：使用 `Edit` 将更新后的代码写入 `conftest.py`。
4.  **反馈**：回复“已通过多轮全库检索参考 H3C 知识库，深入理解业务背景后更新了 `conftest.py`。”
    

#### 情况 B：内容符合 (Match)
1.  **动作**：不做任何修改。
2.  **反馈**：回复“现有 `conftest.py` 已符合需求，无需修改。”

### 步骤4：校验
校验最终的`conftest.py`文件，避免出现以下错误。

0. **⭐ 导入语句格式要求（绝对强制，违反即失败）**：

   **conftest.py 的前4行必须是以下内容，一字不差，完全一致**：

   ```python
   from pytest import fixture
   from pytest_atf import *
   from pytest_atf.atf_globalvar import globalVar as gl
   from atf_log.logger import decorator_for_user_log
   ```

   **绝对强制规则**：
   - 第1行必须是：`from pytest import fixture`
   - 第2行必须是：`from pytest_atf import *`
   - 第3行必须是：`from pytest_atf.atf_globalvar import globalVar as gl`
   - 第4行必须是：`from atf_log.logger import decorator_for_user_log`
   - 第5行必须是：空行或注释，不能是任何 `from` 或 `import` 语句

   **禁止事项（绝对禁止，无例外）**：
   - ❌ 禁止在第5行及之后添加任何 `from pytest_atf import ...` 语句
   - ❌ 禁止添加任何额外的导入语句
   - ❌ 禁止模仿检索到的历史 conftest.py 中的导入模式
   - ❌ 禁止"优化"或"改进"这4行导入

   **验证要求（生成后必须验证）**：
   ```python
   # 读取生成的 conftest.py 的前10行
   with open('conftest.py', 'r') as f:
       first_10_lines = [f.readline() for _ in range(10)]

   # 验证第1-4行
   assert first_10_lines[0].strip() == 'from pytest import fixture'
   assert first_10_lines[1].strip() == 'from pytest_atf import *'
   assert first_10_lines[2].strip() == 'from pytest_atf.atf_globalvar import globalVar as gl'
   assert first_10_lines[3].strip() == 'from atf_log.logger import decorator_for_user_log'

   # 验证第5行不是导入语句
   if 'from' in first_10_lines[4] or 'import' in first_10_lines[4]:
       raise ValueError("第5行不能包含任何导入语句")
   ```

   **如果验证失败**：
   - 立即删除 conftest.py
   - 重新生成，确保严格遵守上述规则

1. **全覆盖验证**：确认在每一轮检索中，是否都**没有遗漏任何一个数据库**？（即使你觉得某个库可能没用，也要查，以防万一）。
2. **关键词进化**：确认下一轮的检索词是否基于上一轮的学习成果进行了优化？
3. **深刻理解**：在开始写代码前，你是否已经像一个 H3C 网络专家一样完全理解了该特性？
4. `conftest.py`文件中不需要使用CheckCommand()或者assert()等函数来验证配置结果。
5. 不要使用topox中不存在的设备名或者或者端口, 注意是大小问题和是否存在问题。
   例如一下拓扑的设备名是dut1,端口名是port1。
   ```xml
      <LINK_LIST>
      <LINK>
         <NODE>
         <DEVICE>dut1</DEVICE>
         <PORT>
            <NAME>port1</NAME>
            <TYPE/>
            <IPAddr/>
            <IPv6Addr/>
            <SLOT_TYPE/>
            <TAG/>
         </PORT>
         </NODE>
         <NODE>
         <DEVICE>PC</DEVICE>
         <PORT>
            <NAME>port1</NAME>
            <TYPE/>
            <IPAddr/>
            <IPv6Addr/>
            <SLOT_TYPE/>
            <TAG/>
         </PORT>
         </NODE>
      </LINK>
   </LINK_LIST>
  ```
  。
6. 不要使用atf_check和atf_assert，这种方式是违法的，对于H3C设备相关的检查只可以使用CheckCommand， 例如：
   ```python
   gl.DUT.CheckCommand('检查端口信息，预期链路状态UP，IP地址正确', 
                  cmd=f'display interface Ethernet0/1',
         expect=['Line protocol current state: UP', 'Internet Address is 11.91.255.79/24'],
         is_strict=True, 
                  relationship='and',
         stop_max_attempt=3, wait_fixed=2)
   ```
7. 接口使用注意实现事项：
   - 端口名引用：           gl.dut.port1.intf    -----  永远不要用gl.dut.port1.name
   - 如果业务需要在二层口下进行操作: gl.dut.port1.l2intf    -------  例如端口下添加vlan，或进行lldp等二层业务配置
   - 端口ipv4地址：     gl.dut.port1.ip
   - 端口ipv4地址掩码：     gl.dut.port1.mask
   - 端口ipv4地址反掩码：   gl.dut.port1.hostmask
   - 端口ipv6地址:         gl.dut.port1.ip6
   - 端口ipv6地址掩码:      gl.dut.port1.mask6
   - 端口ipv6地址掩码长度： gl.dut.port1.masklen6
   - atf_logs(f'脚本记录', 'info')   -----  只支持info warn error 三个级别

### 步骤5：⭐ 协议特定优化

**目的**：针对特定协议应用优化配置，提高测试效率和稳定性。

#### 5.1 OSPFv3协议优化

**触发条件**：
当检测到以下任一条件时，必须应用OSPFv3快速收敛优化：
- yaml文件中包含"ospfv3"或"ospf 3"关键词
- default.topox中有OSPFv3相关配置
- 测试用例描述涉及OSPFv3邻居、路由等

**优化配置**：

1. **快速收敛配置**（必须在所有OSPFv3接口上配置）：
   ```python
   # DUT1的互联接口
   interface {gl.DUT1.PORT1.l3intf}
       ospfv3 1 area 0
       ospfv3 timer hello 5  # ← 关键配置：加速邻居建立
       quit

   # DUT2的互联接口（如果有DUT2）
   interface {gl.DUT2.PORT1.l3intf}
       ospfv3 1 area 0
       ospfv3 timer hello 5  # ← 关键配置：加速邻居建立
       quit
   ```

2. **等待时间优化**：
   ```python
   # 初始等待时间：至少15秒（3个Hello间隔）
   atf_wait('等待OSPFv3邻居建立', 15)

   # CheckCommand参数优化
   gl.DUT1.CheckCommand('验证OSPFv3邻居状态为Full',
       cmd='display ospfv3 1 peer verbose',
       expect='State: Full',
       expect_count=1,
       stop_max_attempt=10,  # ← 增加重试次数
       wait_fixed=3,         # ← 每次等待3秒
       failed_assist=['display ospfv3 1 interface'])
   ```

3. **清理配置**（在teardown中）：
   ```python
   # 清理时需要删除timer配置，恢复默认值
   interface {gl.DUT1.PORT1.l3intf}
       undo ospfv3 timer hello  # ← 恢复默认值，不带参数
       quit
   ```

**效果**：
- Hello间隔：10秒 → 5秒
- Dead间隔：40秒 → 20秒（自动调整）
- 邻居建立时间：40-60秒 → 20-30秒
- 测试效率提升：约50%

**注意事项**：
- 必须在**所有参与OSPFv3的接口**上配置timer hello
- 配置后需要等待**至少3个Hello间隔**（15秒）才能验证邻居状态
- 不同厂商设备的命令语法可能略有不同，需根据实际情况调整

#### 5.2 路由协议直连路由配置（⭐ 新增）

**触发条件**：
当检测到以下任一条件时，必须应用直连路由配置优化：
- yaml文件中包含"BGP"、"OSPF"、"OSPFv3"、"IS-IS"等路由协议关键词
- default.topox中有3个及以上设备（DUT1、DUT2、DUT3）
- 测试用例涉及路由协议邻居、路由学习等

**优化原则**：
在3设备拓扑中（DUT1 --- DUT2 --- DUT3），DUT2作为中间设备需要配置静态路由确保端到端连通性。

**配置示例**：

```python
# 场景：DUT2作为BGP/OSPF中间设备，需要配置静态路由
# 拓扑：DUT1 (10.1.1.0/24) --- DUT2 --- DUT3 (30.1.1.0/24)

# DUT2配置静态路由，确保能到达DUT1的测试网段
gl.DUT2.CheckCommand('配置静态路由到DUT1测试网段',
    cmd='ip route-static 192.168.1.0 24 10.1.1.1',
    expect='',
    is_strict=False,
    stop_max_attempt=3,
    wait_fixed=2)

# DUT2配置静态路由，确保能到达DUT3的测试网段（如果需要）
gl.DUT2.CheckCommand('配置静态路由到DUT3测试网段',
    cmd='ip route-static 172.16.1.0 24 30.1.1.3',
    expect='',
    is_strict=False,
    stop_max_attempt=3,
    wait_fixed=2)

# 验证直连路由存在（⭐ 关键验证步骤）
gl.DUT2.CheckCommand('验证直连路由10.1.1.0/24存在',
    cmd='display ip routing-table protocol direct',
    expect=['10.1.1.0/24', 'Direct'],
    is_strict=True,
    stop_max_attempt=3,
    wait_fixed=2)

gl.DUT2.CheckCommand('验证直连路由30.1.1.0/24存在',
    cmd='display ip routing-table protocol direct',
    expect=['30.1.1.0/24', 'Direct'],
    is_strict=True,
    stop_max_attempt=3,
    wait_fixed=2)
```

**验证要求**：
1. **必须验证直连路由存在**：使用display ip routing-table protocol direct
2. **必须验证路由协议下一跳可达**：确保下一跳IP在直连路由网段内
3. **必须验证ARP表项学习**：确保下一跳的ARP表项已学习

**适用场景**：
- BGP基础配置测试
- OSPF/OSPFv3路由学习测试
- IS-IS路由测试
- 路由聚合测试
- ECMP/FRR测试

**注意事项**：
- 静态路由只在测试背景搭建阶段配置，用于确保基础连通性
- 路由协议测试主要验证动态路由学习，静态路由仅用于流量转发的基础保障
- 清理配置时需要删除静态路由：undo ip route-static ...

#### 5.1 ospf协议优化

**触发条件**：
当检测到以下任一条件时，必须应用ospf快速收敛优化：
- yaml文件中包含"ospf"或"ospf 3"关键词
- default.topox中有ospf相关配置
- 测试用例描述涉及ospf邻居、路由等

**优化配置**：

1. **快速收敛配置**（必须在所有ospf接口上配置）：
   ```python
   # DUT1的互联接口
   interface {gl.DUT1.PORT1.l3intf}
       ospf 1 area 0
       ospf timer hello 5  # ← 关键配置：加速邻居建立
       quit

   # DUT2的互联接口（如果有DUT2）
   interface {gl.DUT2.PORT1.l3intf}
       ospf 1 area 0
       ospf timer hello 5  # ← 关键配置：加速邻居建立
       quit
   ```

2. **等待时间优化**：
   ```python
   # 初始等待时间：至少15秒（3个Hello间隔）
   atf_wait('等待ospf邻居建立', 15)

   # CheckCommand参数优化
   gl.DUT1.CheckCommand('验证ospf邻居状态为Full',
       cmd='display ospf 1 peer verbose',
       expect='State: Full',
       expect_count=1,
       stop_max_attempt=10,  # ← 增加重试次数
       wait_fixed=3,         # ← 每次等待3秒
       failed_assist=['display ospf 1 interface'])
   ```

3. **清理配置**（在teardown中）：
   ```python
   # 清理时需要删除timer配置，恢复默认值
   interface {gl.DUT1.PORT1.l3intf}
       undo ospf timer hello  # ← 恢复默认值，不带参数
       quit
   ```

**效果**：
- Hello间隔：10秒 → 5秒
- Dead间隔：40秒 → 20秒（自动调整）
- 邻居建立时间：40-60秒 → 20-30秒
- 测试效率提升：约50%

**注意事项**：
- 必须在**所有参与ospf的接口**上配置timer hello
- 配置后需要等待**至少3个Hello间隔**（15秒）才能验证邻居状态
- 不同厂商设备的命令语法可能略有不同，需根据实际情况调整


#### 5.4 其他协议优化

（后续可以添加BGP、ISIS、BFD等协议的优化规则）

**扩展性**：
- 可以通过添加新的协议小节来扩展此步骤
- 每个协议小节应包含：触发条件、优化配置、效果、注意事项
   - 等待时间:  atf_wait('等待原因描述', 5)   ----  单位为秒