# YAML 审计报告模板

## 文档说明

本模板用于生成 YAML 审计报告。使用中文描述，示例保持英文。

---

## 报告模板

### 第 N 轮审计报告

#### 基本信息
- **测试用例**: [测试用例名称]
- **轮次**: 第 N 轮
- **生成时间**: [时间戳]

---

#### YAML 格式正确性检查（⭐ 关键检查）

##### 1. 键名语言检查

**检查项**: 确认所有 YAML 键名使用英文

**正确示例**:
```yaml
metadata:        # ✅ 英文
schema:          # ✅ 英文
test_background: # ✅ 英文
tasks:           # ✅ 英文
```

**错误示例**:
```yaml
测试背景:         # ❌ 中文
拓扑网:          # ❌ 中文
行为:            # ❌ 中文
```

**检查结果**:
- [ ] 所有顶层键都是英文
- [ ] 所有嵌套键都是英文
- [ ] 没有中文键名

---

##### 2. YAML 结构完整性检查

**检查项**: 确认包含所有必需的 YAML 段

**必需段**:
- [ ] `metadata:` 段存在
- [ ] `schema:` 段存在
- [ ] `test_background:` 段存在
- [ ] `tasks:` 段存在
- [ ] `teardown:` 段存在（可选但推荐）

---

##### 3. 孤立内容检查

**检查项**: 确保没有孤立的文本行

**错误示例**:
```yaml
# 第5行
测试用例描述: undo sub-ip 测试
行为                                    # ← 孤立文本
验证接口B借用接口A时，重新配置未指定 sub-ip 的行为
# from_input: ...
测试背景:                              # ← 中文键名
```

**检查结果**:
- [ ] 文件中没有孤立的文本行
- [ ] 所有内容都在正确的 YAML 结构下

---

##### 4. YAML 语法验证

**验证方法**:
```python
import yaml

with open('test_case.yaml', 'r') as f:
    try:
        data = yaml.safe_load(f)
        print("✅ YAML 语法正确")
    except yaml.YAMLError as e:
        print(f"❌ YAML 语法错误: {e}")
```

**检查结果**:
- [ ] 文件可以被 yaml.safe_load() 正确解析
- [ ] 没有缩进错误
- [ ] 没有语法错误

---

#### Schema 完整性检查

**检查项**: 确认 schema 段完整且正确

**检查内容**:
- [ ] metadata 存在且包含必要字段
  - [ ] test_case_id
  - [ ] test_case_name
  - [ ] description

- [ ] schema 存在且有 parameters 定义
  - [ ] 每个参数有 type
  - [ ] 必需参数标记为 required: true
  - [ ] 有合理的 default 值

- [ ] 参数类型正确
  - [ ] string
  - [ ] int
  - [ ] bool
  - [ ] list

---

#### Tasks 覆盖率检查

**检查项**: 确认测试步骤被完整覆盖

**检查内容**:
- [ ] tasks 数量 >= 测试步骤数量
- [ ] 每个配置步骤都有对应的 task
- [ ] commands 列表完整（system-view → ... → return）

---

#### Verify 字段充分性检查

**检查项**: 确认验证字段完整

**检查内容**:
- [ ] 需要验证的配置步骤都有 verify 字段
- [ ] verify 字段中的验证动作完整
- [ ] cmd 命令完整不截断
- [ ] 包含所有必需字段：
  - [ ] name
  - [ ] action: check_cmd
  - [ ] device
  - [ ] cmd (完整命令)
  - [ ] expect_match (正则表达式)
  - [ ] is_strict: false
  - [ ] stop_max_attempt: 3
  - [ ] wait_fixed: 2

---

#### Description 字段完整性检查（⭐ 强制要求）

**检查项**: 确认每个 task 都包含 description 字段

**检查内容**:
- [ ] **每个 task 都必须包含 `description` 字段**
- [ ] description 内容详细描述了：
  - [ ] 操作目的
  - [ ] 预期结果
  - [ ] 验证要点
- [ ] description 可以是多行字符串（使用 `|` 表示）

**正确示例**:
```yaml
- name: "配置候选路径及 SID 列表"
  description: |
    RT1 配置候选路径及 SID 列表，配置 preference 100，引用 segment-list list1，
    index 10 指定 SID 为 A3:3::100（RT3 的 End SID）。
    命令序列: candidate-path preference 100 -> segment-list list1 ->
    index 10 sid ipv6 A3:3::100 -> exit
  action: send_cmd
  device: "RT1"
  commands: [...]
```

---

#### TestMaster 步骤正确性检查（⭐ 重要）

**检查项**: 确认测试仪步骤的 device 字段正确

**识别条件**: 命令以 `_testmaster_` 开头

**检查内容**:
- [ ] **识别 TestMaster 步骤**: 命令以 `_testmaster_` 开头
- [ ] **device 字段正确**: TestMaster 步骤的 device 必须是 `"TestMaster"`
- [ ] **description 完整**: TestMaster 步骤必须有详细的 description

**正确示例**:
```yaml
# ✅ 正确示例
- name: "配置测试仪发送 ARP Request 流"
  device: "TestMaster"    # 正确：测试仪操作
  commands:
    - "_testmaster_config: port=Port1, stream=arp_request, ..."
```

**错误示例**:
```yaml
# ❌ 错误示例
- name: "配置测试仪发送 ARP Request 流"
  device: "DUT1"    # 错误：应该是 TestMaster
  commands:
    - "_testmaster_config: port=Port1, stream=arp_request, ..."
```

---

#### 质量分数计算

**计算公式**:
```
质量分数 = YAML 格式正确性(0.30) + Schema 完整性(0.20) + Tasks 覆盖率(0.25) + Verify 字段充分性(0.10) + Description 完整性(0.10) + TestMaster 正确性(0.05)
```

**权重说明**:
- **YAML 格式正确性**（0.30）：权重最高，因为格式错误会导致文件无法解析
- **Schema 完整性**（0.20）：检查元数据和参数定义
- **Tasks 覆盖率**（0.25）：检查测试步骤覆盖
- **Verify 字段充分性**（0.10）：检查验证字段
- **Description 完整性**（0.10）：检查描述字段
- **TestMaster 正确性**（0.05）：检查测试仪步骤

**评分标准**:
- 0.0-0.4: 需要大量改进
- 0.4-0.7: 基本可用，有改进空间
- 0.7-0.9: 质量良好
- 0.9-1.0: 优秀

---

#### 改进建议

根据以上检查项，生成具体的改进建议：

**如果 YAML 格式正确性 < 0.7**:
1. ⭐ **立即修正**: 将所有中文键名改为英文
2. ⭐ **立即修正**: 补充所有必需的 YAML 段
3. ⭐ **立即修正**: 删除所有孤立文本行
4. 确保 YAML 文件可以被 yaml.safe_load() 正确解析

**如果 Schema 完整性 < 0.7**:
1. 补充缺失的 metadata 字段
2. 完善参数定义
3. 添加合理的默认值

**如果 Tasks 覆盖率 < 0.7**:
1. 补充缺失的测试步骤
2. 确保 commands 列表完整
3. 添加必要的验证步骤

**如果 Verify 字段充分性 < 0.7**:
1. 在需要验证的配置步骤后添加 verify 字段
2. 确保 verify 字段中的验证动作完整
3. 确保 display 命令完整

**如果 Description 完整性 < 0.7**:
1. 为每个 task 添加 description 字段
2. 详细描述操作目的、预期结果和验证要点

**如果 TestMaster 正确性 < 0.7**:
1. 修正 TestMaster 步骤的 device 字段为 "TestMaster"
2. 添加详细的 description

---

## 使用说明

本模板用于生成 YAML 审计报告。使用中文描述，示例保持英文。

生成报告时，请按照本模板的结构逐项检查，并填写相应的结果。
