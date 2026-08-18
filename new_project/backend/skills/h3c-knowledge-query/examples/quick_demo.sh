#!/bin/bash
# 快速演示 h3c-knowledge-query 的核心功能

echo "========================================"
echo "H3C Press 文档搜索 - 快速演示"
echo "========================================"

# 进入项目根目录
cd /home/g23702/project/case_desiginer_harness

echo ""
echo "📚 支持的索引库:"
echo "   1. cmd_ke             - 命令手册库"
echo "   2. press_config_des   - 配置步骤库"
echo "   3. v9_press_example   - 组网配置库"
echo "   4. design_ke          - 设计文档库"

echo ""
echo "========================================"
echo "演示 1: 搜索命令 (cmd_ke)"
echo "========================================"

python scripts/search_h3c.py \
    --index cmd_ke \
    --description "display arp"

echo ""
echo "========================================"
echo "演示 2: 搜索配置步骤 (press_config_des)"
echo "========================================"

python scripts/search_h3c.py \
    --index press_config_des \
    --description "ARP固化"

echo ""
echo "========================================"
echo "演示 3: 搜索组网示例 (v9_press_example)"
echo "========================================"

python scripts/search_h3c.py \
    --index v9_press_example \
    --description "OSPF配置"

echo ""
echo "========================================"
echo "演示 4: 导出 JSON 格式"
echo "========================================"

OUTPUT_DIR="/tmp/h3c_search_demo"
mkdir -p "$OUTPUT_DIR"

echo "正在生成示例文件到: $OUTPUT_DIR"

python scripts/search_h3c.py \
    --index cmd_ke \
    --description "ospf" \
    --output "$OUTPUT_DIR/ospf_cmd.json"

if [ -f "$OUTPUT_DIR/ospf_cmd.json" ]; then
    echo "✅ 已生成: $OUTPUT_DIR/ospf_cmd.json"
    echo "   内容预览:"
    head -20 "$OUTPUT_DIR/ospf_cmd.json"
else
    echo "❌ 生成失败"
fi

echo ""
echo "========================================"
echo "✅ 演示完成！"
echo "========================================"
echo ""
echo "📖 更多使用方法:"
echo "   1. 查看 examples/EXAMPLES.md - 完整的命令行示例"
echo "   2. 查看 examples/README.md - 使用说明"
echo "   3. 直接运行搜索命令，无需Python代码"
echo ""
echo "🚀 开始使用:"
echo "   python scripts/search_h3c.py --help"
echo ""