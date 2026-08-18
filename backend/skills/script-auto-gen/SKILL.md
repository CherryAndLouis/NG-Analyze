---
name: script-auto-gen
description: 为指定文件夹下的测试点生成对应的脚本并尝试多轮修复，支持本地KE库和多用户环境
---


# 自动生成脚本

## 目标
根据用户指定的测试点文件路径，为每个测试点生成测试脚本，并尝试多轮修复脚本直到运行成功

## 注意事项
如果bash下执行程序等待超时，请不要主动关闭程序

## 🆕 新功能 (2026-04-01)

### 本地KE库支持（多用户环境）
- ✅ 支持用户自定义本地KE库
- ✅ 本地KE库路径：`/home/{username}/project/localke/`
- ✅ 支持本地命令参考库、测试背景库、测试示例库
- ✅ 本地KE库优先，后台KE库作为Fallback
- ✅ 自动检测当前用户，无需手动配置
- ✅ 首次使用自动创建目录结构

### 用户隔离
- ✅ 每个用户的本地KE库完全独立
- ✅ 互不影响，互不干扰
- ✅ 支持个性化配置

### 向后兼容
- ✅ 如果本地KE库为空或不存在，自动使用后台KE库
- ✅ 新功能作为可选模块，不影响现有功能

## ⚡ 快速开始

### 首次使用（自动创建本地KE库）

首次使用时，系统会自动在您的home目录下创建本地KE库：

```bash
# 自动创建目录结构
/home/{YOUR_USERNAME}/project/localke/
├── cmd/              # 命令参考库
├── background/       # 测试背景库
├── example/          # 测试示例库
├── design/           # 设计参考库
├── users/            # 用户级私有库
└── logs/             # 日志文件
```

### 添加自定义命令

```bash
# 编辑本地命令库
vim ~/project/localke/cmd/cmd.txt

# 添加命令（格式: 命令 | 说明）
display ospf peer | 显示OSPF邻居信息
system-view | 进入系统视图
```

### 场景1：从测试点生成脚本

示例:
  # 生成脚本任务启动方式必须后台运行
  ```bash
  /opt/coder/venvs/comware-test/bin/python {当前skill路径}/script/main_yaml_to_script.py --testcasedir 测试点json文件路径 --user username --workspace 用户创建的工作区名字存放生成结果默认不指定为scriptgen
  ```

  # 当用户需要指定version-path时
  ```bash
  /opt/coder/venvs/comware-test/bin/python {当前skill路径}/script/main_yaml_to_script.py --testcasedir 测试点json文件路径 --user username --workspace 用户创建的工作区名字存放生成结果默认不指定为scriptgen --version-path h3c设备的版本路径（默认值为系统默认版本路径）
  ```

## 👥 多用户支持

每个用户的本地KE库位于：

```
/home/{YOUR_USERNAME}/project/localke/
```

例如：
- h16540用户: `/home/h16540/project/localke/`
- s07262用户: `/home/s07262/project/localke/`
- x05999用户: `/home/x05999/project/localke/`

系统会自动识别当前用户，使用对应的本地KE库。

## 📖 本地KE库目录说明

### cmd/ - 命令参考库

格式：每行一个命令，使用 `|` 分隔命令和说明

```txt
display ospf peer | 显示OSPF邻居信息
display bgp peer | 显示BGP对等体信息
system-view | 进入系统视图
```

### background/ - 测试背景库

存放 `conftest.py` 文件和测试背景相关的文档

### example/ - 测试示例库

存放测试脚本示例（`.py`）和文档（`.md`）

### design/ - 设计参考库

存放设计文档和规格说明（`.md`, `.txt`）

## 🔧 配置文件

本地KE库配置位于：`config/ke_config.yaml`

```yaml
local_ke:
  # 本地KE库根目录（支持用户占位符）
  base_dir: "/home/{USER}/project/localke"
  enabled: true
```

系统会自动将 `{USER}` 替换为当前用户名。

## ⚠️ 注意事项

1. **文件编码**: 所有文件必须使用 UTF-8 编码
2. **命令格式**: 必须使用 `|` 分隔命令和说明
3. **目录权限**: 确保有读写权限
4. **降级使用**: 本地为空时自动使用后台KE库

## 🐛 故障排查

### 问题1: 本地KE库目录不存在

**解决方案**: 系统会自动创建，无需手动操作。

### 问题2: 权限不足

**解决方案**:
```bash
chmod -R 755 ~/project/localke/
```

### 问题3: 检索不到本地命令

**解决方案**:
1. 检查命令格式是否正确（`命令 | 说明`）
2. 检查文件编码是否为UTF-8
3. 查看日志：`~/project/localke/logs/ke_manager.log`