---
name: testcase-auto-gen
description: 为工程目录下的test_json文件夹中的内容生成对应的测试点，支持模块级结构检测和共享test_background
---

# 自动生成测试用例

## 目标
根据用户指定的json文件路径，生成对应的测试点

## 注意事项
如果bash下执行程序等待超时，请不要主动关闭程序

## 🆕 新功能 (2026-04-01)

### 模块级结构检测
- ✅ 自动检测测试用例是否属于同一模块
- ✅ 支持共享test_background（从第一个测试用例提取）
- ✅ 提高测试用例生成效率
- ✅ 减少重复配置

### 输出结构升级

**新版本输出格式**：
```json
{
  "module_name": "OSPF路由协议",
  "test_background": {
    "topology": {...},
    "interface_connectivity": [...],
    "base_config": {...}
  },
  "test_cases": [...]
}
```

**旧版本输出格式**（向后兼容）：
```json
{
  "test_cases": [...]
}
```

### testCase.md升级

新版本会生成包含测试背景的完整文档：
- 拓扑信息
- 接口连接
- 基础配置
- 测试用例列表

## ⚡ 快速开始

### 场景1：从配置手册生成测试点

示例:
  # 处理单个JSON文件（默认3轮生成+审计）必须后台运行
  ```bash
  /opt/coder/venvs/comware-test/bin/python {当前skill路径}/script/main_testcase.py --module_path 测试点json文件路径 --user username --workspace 用户创建的工作区名字存放生成结果默认不指定为testcasegen
  ```

# 批量处理文件夹，当用户指定文件夹时
  ```bash
  /opt/coder/venvs/comware-test/bin/python {当前skill路径}/script/main_testcase.py --module__path 测试点json文件夹路径 --user username --press_command_json 命令json文件 --workspace 用户创建的工作区名字存放生成结果默认不指定为testcasegen
  ```

## 🎯 模块级结构说明

### 什么是模块级结构？

当多个测试用例属于同一个功能模块时，它们通常共享相同的测试背景（拓扑、接口连接等）。

模块级结构会：
1. 从第一个测试用例提取 `test_background`
2. 将其提升到模块级别
3. 所有测试用例共享这个背景
4. 避免重复配置

### 示例

**输入**：3个OSPF测试用例，每个都包含相同的test_background

**输出**：
```json
{
  "module_name": "OSPF路由协议",
  "test_background": {
    "topology": {
      "type": "双臂路由",
      "devices": ["DUT1", "DUT2"]
    }
  },
  "test_cases": [
    {"id": "TC001", "description": "OSPF邻居建立", ...},
    {"id": "TC002", "description": "OSPF路由计算", ...},
    {"id": "TC003", "description": "OSPF认证配置", ...}
  ]
}
```

### 优势

- ✅ 减少重复：test_background只定义一次
- ✅ 易于维护：修改背景只需改一处
- ✅ 结构清晰：明确区分模块和用例
- ✅ 提高效率：减少配置时间

## 📖 输出文件说明

### testCase.json

包含完整的模块级结构和所有测试用例

### testCase.md

人类可读的Markdown文档，包含：
- 模块名称
- 测试背景（拓扑、接口、配置）
- 测试用例列表（含步骤）

### generation_summary.md

生成过程的汇总报告

## ⚠️ 注意事项

1. **test_background提取**：从第一个测试用例提取
2. **向后兼容**：旧的输出格式仍然支持
3. **模块识别**：基于配置手册自动识别模块