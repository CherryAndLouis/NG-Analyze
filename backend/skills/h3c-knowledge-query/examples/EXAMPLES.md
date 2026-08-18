# H3C Press 搜索 - 命令行使用示例

> 简单直接的命令行调用方式，无需编写Python代码

## 🚀 快速开始

### 基础搜索

```bash
# 搜索命令
python skills/h3c-knowledge-query/scripts/search_h3c.py \
    --index cmd_ke \
    --description "display ospf peer"

# 搜索配置步骤
python skills/h3c-knowledge-query/scripts/search_h3c.py \
    --index press_config_des \
    --description "ARP固化"

# 搜索组网示例
python skills/h3c-knowledge-query/scripts/search_h3c.py \
    --index v9_press_example \
    --description "OSPF组网"

# 搜索设计文档
python skills/h3c-knowledge-query/scripts/search_h3c.py \
    --index design_ke \
    --description "locator路由"
```

## 📚 知识库选择指南

| 索引名称 | 内容 | 适用场景 |
|---------|------|----------|
| `cmd_ke` | 命令参考手册 | 查找命令语法、参数、视图 |
| `press_config_des` | 配置步骤文档 | 获取配置流程、步骤说明 |
| `v9_press_example` | 组网配置示例 | 查询完整组网配置案例 |
| `design_ke` | 测试设计文档 | 获取测试点、约束条件 |

## 🎯 常见使用场景

### 场景1: 查找命令参考

```bash
# 查找OSPF命令
python skills/h3c-knowledge-query/scripts/search_h3c.py \
    --index cmd_ke \
    --description "display ospf peer" \
    --format json \
    --output ospf_cmd.json
```

### 场景2: 获取配置步骤

```bash
# 获取ARP固化配置步骤
python skills/h3c-knowledge-query/scripts/search_h3c.py \
    --index press_config_des \
    --description "ARP固化"
```

### 场景3: 生成测试用例

```bash
# 搜索设计文档获取测试点
python skills/h3c-knowledge-query/scripts/search_h3c.py \
    --index design_ke \
    --description "locator路由发布" \
    --format json > locator_test.json
```

### 场景4: 批量查询

```bash
#!/bin/bash
# 批量搜索脚本

keywords=("ARP固化" "OSPF配置" "VLAN配置" "ACL配置")

for keyword in "${keywords[@]}"; do
    echo "搜索: $keyword"
    python skills/h3c-knowledge-query/scripts/search_h3c.py \
        --index press_config_des \
        --description "$keyword" \
        --format json \
        --output "${keyword}.json"
done
```

## 💡 实用技巧

### 1. 使用更精确的关键词

```bash
# ✅ 好的关键词
--description "display ospf peer"
--description "OSPF邻居配置"
--description "ARP固化功能"

# ❌ 太模糊
--description "配置"
--description "命令"
```

### 2. 输出格式说明

默认输出格式为JSON（带缩进，人类也可读）：

```bash
# 默认JSON格式（适合agent和人类）
python skills/h3c-knowledge-query/scripts/search_h3c.py \
    --index cmd_ke \
    --description "ospf"

# 保存到文件
python skills/h3c-knowledge-query/scripts/search_h3c.py \
    --index cmd_ke \
    --description "ospf" \
    --output result.json
```

### 3. 结果过滤和提取

```bash
# 只看搜索结果数量
python skills/h3c-knowledge-query/scripts/search_h3c.py \
    --index cmd_ke \
    --description "ospf" \
    --format json | jq '.result_count'

# 提取第一个结果的命令
python skills/h3c-knowledge-query/scripts/search_h3c.py \
    --index cmd_ke \
    --description "ospf" \
    --format json | jq '.results[0].cmd'
```

## 🔧 高级用法

### 自动化脚本示例

```bash
#!/bin/bash

FEATURE_NAME="$1"

if [ -z "$FEATURE_NAME" ]; then
    echo "用法: $0 <功能名称>"
    exit 1
fi

echo "生成测试用例: $FEATURE_NAME"

# 搜索配置步骤
CONFIG_RESULT=$(python skills/h3c-knowledge-query/scripts/search_h3c.py \
    --index press_config_des \
    --description "$FEATURE_NAME" \
    --format json)

# 搜索验证命令
CMD_RESULT=$(python skills/h3c-knowledge-query/scripts/search_h3c.py \
    --index cmd_ke \
    --description "$FEATURE_NAME" \
    --format json)

# 生成测试用例（这里可以扩展更复杂的逻辑）
echo "{
  \"test_case_name\": \"$FEATURE_NAME\",
  \"config_steps\": $CONFIG_RESULT,
  \"verify_commands\": $CMD_RESULT
}" > "${FEATURE_NAME}_test_case.json"

echo "测试用例已生成: ${FEATURE_NAME}_test_case.json"
```

### 跨知识库搜索

```bash
#!/bin/bash
# all_in_one_search.sh - 全库搜索

QUERY="$1"

echo "在所有知识库中搜索: $QUERY"
echo "================================"

for index in cmd_ke press_config_des v9_press_example design_ke; do
    echo ""
    echo "📚 知识库: $index"
    echo "--------------------------------"

    python skills/h3c-knowledge-query/scripts/search_h3c.py \
        --index "$index" \
        --description "$QUERY"
done
```

## 📖 完整示例参考

### 查找display命令的完整信息

```bash
# 1. 搜索命令
python skills/h3c-knowledge-query/scripts/search_h3c.py \
    --index cmd_ke \
    --description "display ipv6 routing-table" \
    --format json \
    --output display_routing.json

# 2. 查看结果摘要
cat display_routing.json | jq '{
    command: .results[0].cmd,
    view: .results[0].view,
    parameters: .results[0].parameters | length,
    examples: .results[0].examples | length
}'

# 3. 查看命令变体
cat display_routing.json | jq '.results[0].variant_analysis'
```

### 生成完整功能文档

```bash
#!/bin/bash
# generate_feature_doc.sh - 生成功能完整文档

FEATURE="$1"
OUTPUT_DIR="./docs/$FEATURE"

mkdir -p "$OUTPUT_DIR"

echo "生成功能文档: $FEATURE"

# 1. 获取命令参考
echo "1. 获取命令参考..."
python skills/h3c-knowledge-query/scripts/search_h3c.py \
    --index cmd_ke \
    --description "$FEATURE" \
    --format json > "$OUTPUT_DIR/commands.json"

# 2. 获取配置步骤
echo "2. 获取配置步骤..."
python skills/h3c-knowledge-query/scripts/search_h3c.py \
    --index press_config_des \
    --description "$FEATURE" \
    --format json > "$OUTPUT_DIR/config_steps.json"

# 3. 获取组网示例
echo "3. 获取组网示例..."
python skills/h3c-knowledge-query/scripts/search_h3c.py \
    --index v9_press_example \
    --description "$FEATURE" \
    --format json > "$OUTPUT_DIR/network_examples.json"

# 4. 获取测试设计
echo "4. 获取测试设计..."
python skills/h3c-knowledge-query/scripts/search_h3c.py \
    --index design_ke \
    --description "$FEATURE" \
    --format json > "$OUTPUT_DIR/test_design.json"

echo "文档生成完成: $OUTPUT_DIR"
```

## 🛠️ 故障排除

### 未找到结果

```bash
# 尝试不同的关键词
python skills/h3c-knowledge-query/scripts/search_h3c.py --index cmd_ke --description "OSPF"  # 更通用
```

### 连接问题

```bash
# 检查Elasticsearch状态
curl -X GET "localhost:9200/_cat/indices?v"

# 查看可用索引
python skills/h3c-knowledge-query/scripts/search_h3c.py --help
```

### 输出格式问题

```bash
# 使用jq格式化JSON输出
python skills/h3c-knowledge-query/scripts/search_h3c.py --index cmd_ke --description "ospf" --format json | jq '.'
```

## 📚 相关文档

- [SKILL.md](../SKILL.md) - 技能主文档
- [INDEX_FORMATS.md](../INDEX_FORMATS.md) - 索引字段说明
- [REFERENCE.md](../REFERENCE.md) - 高级功能参考

---

💡 **提示**: 大部分操作都可以通过命令行完成，无需编写Python代码。如果需要复杂的自动化，可以将上述命令组合成shell脚本。