# 命令校验报告模板

## 文档说明

本模板用于生成命令校验报告。使用中文描述，示例保持英文。

---

## 报告模板

### 命令校验报告

#### 执行摘要

- **生成时间**: [时间戳]
- **测试用例**: [测试用例 ID]
- **总命令数**: [数量]
- **正确命令**: [数量]
- **错误命令**: [数量]
- **修正率**: [百分比]

---

#### 校验流程

1. ✅ 步骤 1.4：从 testCase.md 提取命令列表
2. ✅ 步骤 1.5：轻量级预校验（检索核心命令）
3. ✅ 步骤 2：完整检索验证
4. ✅ 步骤 3：使用修正后命令生成 YAML

---

#### 错误详情

##### 错误 1：非法参数（⭐ 参数级校验）

**位置**: [测试用例步骤]

**原命令**:
```
display segment-routing ipv6 te policy name test_policy_1 verbose
```

**问题**: `verbose` 参数不在允许列表中

**修正后命令**:
```
display segment-routing ipv6 te policy name test_policy_1
```

**参数级校验结果**:
```json
{
  "is_valid": false,
  "errors": [
    {
      "parameter": "verbose",
      "issue": "参数不在允许列表中",
      "allowed_params": ["odn", "pce", "name", "down", "up", "color", "end-point"],
      "suggestion": "删除 verbose 参数"
    }
  ]
}
```

**cmd_ke 参考**:
```
命令格式：display segment-routing ipv6 te policy [ odn | pce ] [ name policy-name | down | up | { color color-value | end-point { ipv4 ipv4-address | ipv6 ipv6-address } } * ]

参数说明：
  - odn：显示由 ODN 创建的 SRv6 TE Policy 信息
  - pce：显示由 PCE 计算 SID 列表的 SRv6 TE Policy 信息
  - name policy-name：显示指定 SRv6 TE Policy 的信息
  - down：显示状态为 down 的 SRv6 TE Policy 信息
  - up：显示状态为 up 的 SRv6 TE Policy 信息
  - color color-value：显示指定 Color 属性的 SRv6 TE Policy 信息
  - end-point ipv6 ipv6-address：显示指定目的节点的 SRv6 TE Policy 信息
```

**验证状态**: ✅ 已通过参数级校验，删除非法参数

---

##### 错误 2：参数顺序错误

**位置**: [测试用例步骤]

**原命令**:
```
binding-sid ipv6 A1:1::1:1 color 100 end-point ipv6 3.3.3.3
```

**问题**: 参数顺序错误，color 应该在 end-point 之后

**修正后命令**:
```
binding-sid ipv6 A1:1::1:1 end-point ipv6 3.3.3.3 color 100
```

**cmd_ke 参考**:
```
命令格式：binding-sid { ipv6 ipv6-addr | mpls label } [ end-point ipv6 ipv6-addr ] [ color color-value ]

参数说明：
  - ipv6 ipv6-addr：指定 IPv6 类型的 BSID
  - end-point ipv6 ipv6-addr：指定端点地址
  - color color-value：指定 Color 属性
```

**验证状态**: ✅ 已通过完整检索验证

---

##### 错误 3：缺少必需参数

**位置**: [测试用例步骤]

**原命令**:
```
policy test_conflict -> binding-sid ipv6 A1:1::100
```

**问题**: 缺少 end-point 参数

**修正后命令**:
```
policy test_conflict -> binding-sid ipv6 A1:1::100 end-point ipv6 3.3.3.3
```

**cmd_ke 参考**:
```
命令格式：binding-sid ipv6 ipv6-addr end-point ipv6 ipv6-addr

说明：end-point 为必需参数，不能省略
```

**验证状态**: ✅ 已通过完整检索验证

---

#### 修正汇总

| 位置 | 原命令 | 修正后命令 | 错误类型 |
|------|--------|-----------|---------|
| TC001-步骤3 | display segment-routing ipv6 te policy name test_policy_1 verbose | display segment-routing ipv6 te policy name test_policy_1 | 非法参数 |
| TC001-步骤3 | display segment-routing ipv6 te policy name test_policy_1 | display segment-routing ipv6 te policy test_policy_1 | 多余关键字 |
| TC001-步骤1 | binding-sid ipv6 A1:1::1:1 color 100 end-point ipv6 3.3.3.3 | binding-sid ipv6 A1:1::1:1 end-point ipv6 3.3.3.3 color 100 | 参数顺序错误 |
| TC003-步骤1 | policy test_conflict -> binding-sid ipv6 A1:1::100 | policy test_conflict -> binding-sid ipv6 A1:1::100 end-point ipv6 3.3.3.3 | 缺少必需参数 |

---

#### 建议

1. ✅ 所有命令已修正，YAML 文件使用修正后的命令
2. ⚠️  建议审查 testCase.md，修正原始命令
3. ⭐ 后续生成脚本时，使用修正后的命令确保执行成功

---

#### 附件

- 修正命令映射表：`rounds/corrected_commands.json`
- 提取命令列表：`rounds/extracted_commands.json`

---

## 使用说明

本模板用于生成命令校验报告。使用中文描述，示例保持英文。

生成报告时，请按照本模板的结构逐项填写，并生成修正汇总表。
