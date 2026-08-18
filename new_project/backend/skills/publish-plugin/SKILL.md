---
name: publish-plugin
description: '将用户写好的 skill 或 agent 打包成 Claude Code 插件市场。当用户说"发布插件"、"创建插件市场"、"打包 skill"、"添加到市场"、"发布到 marketplace"、"注册插件"等时使用。即使用户只是说"我想把我的 skill 分享出去"或"怎么让别人用我的 skill"，也应该触发。'
argument-hint: '[source_directory] [--marketplace <path>]'
allowed-tools:
  - Read
  - Write
  - Edit
  - Glob
  - Grep
  - Bash
  - Bash(*)
  - Agent
  - Skill
---

# 发布插件到 Claude Code 插件市场

将用户写好的 skill 或 agent 打包成 Claude Code 插件（Plugin），并创建新的插件市场（Marketplace）或添加到已有的市场中。

## 典型场景

- 用户写好了一个 skill，想把它打包成可安装的插件
- 用户想创建一个新的插件市场，让团队成员可以通过 `/plugin install` 安装
- 用户想把新的 skill 添加到已有的插件市场，需要提供已有插件市场的git路径

## 用法

```
/publish-plugin <skill或agent的目录>
/publish-plugin <skill或agent的目录> --marketplace <已有marketplace的git路径>
```

## 参考文档

插件市场的完整目录结构和配置规范见 `references/marketplace-structure.md`。在创建文件前先读取此文件确认格式。

## 执行步骤

### 第一步：了解用户意图

检查用户提供的参数，判断用户想要：

1. **创建新市场**：用户没有指定 `--marketplace`，需要创建一个全新的 marketplace 仓库
2. **添加到已有市场**：用户指定了 `--marketplace <path>`，需要将 skill/agent 添加到已有的 marketplace 中

如果用户没有明确指定，询问用户是要创建新市场还是添加到已有市场。

### 第二步：检查源目录

读取用户指定的源目录，确认其中包含有效的 skill 或 agent 文件：

- 有效的 skill：存在 `SKILL.md` 文件，且 frontmatter 中有 `name` 和 `description`
- 有效的 agent：存在 `.md` 文件，内容是 agent 的指令

如果目录中没有任何有效文件，告知用户并停止，并且提示用户可以使用skill-creator完善skill。

### 第三步：收集信息

向用户询问以下信息（如果参数中未提供），一次性询问所有：

- **插件名称**（plugin name）：如 `my-tool-plugin`,，也可以提供一个总结抽象通用的插件名称
- **插件描述**：一句话说明插件功能
- **市场名称**（marketplace name）：如果是创建新市场，如 `my-marketplace`
- **作者名称**：通过环境变量获取当前系统的用户名作为作者名称，或者用户提供。
- **目标路径**：插件市场要创建或更新到哪个目录，提供的选项要有当前目录

### 第四步：执行操作

#### 模式 A：创建新市场

创建完整的新的 marketplace 目录结构：
**注意**： 必须是一个完整的信息的目录
```
<目标路径/插件市场名称>/
├── .claude-plugin/
│   └── marketplace.json
├── plugins/
│   └── <plugin-name>/
│       ├── .claude-plugin/
│       │   └── plugin.json
│       ├── skills/
│       │   └── <skill-name>/     ← 从源目录复制过来，注意要skills一定要有 `插件名称` 的文件夹，然后才放
│       │       └── ...
|       |       └── SKILL.md
│       ├── agents/               ← 从源目录复制过来（如有）
│       │   └── ...
│       └── README.md
├── .gitignore
└── README.md
```

具体操作：

1. 创建新的目录结构，**注意**：单独创建插件市场路径。不要直接把其他文件的目录作为市场路径。
2. 生成 `marketplace.json`：
   ```json
   {
     "name": "<marketplace-name>",
     "description": "<描述>",
     "owner": { "name": "<作者>" },
     "plugins": [
       {
         "name": "<plugin-name>",
         "source": "./plugins/<plugin-name>",
         "description": "<插件描述>"
       }
     ]
   }
   ```
3. 生成 `plugin.json`：
   ```json
   {
     "name": "<plugin-name>",
     "description": "<插件描述>",
     "version": "1.0.0",
     "author": { "name": "<作者>" }
   }
   ```
   如果是添加到已有市场且该插件已存在，读取旧版本号并递增（如 `1.0.0` → `1.1.0`）。如果是新增插件，版本号默认 `1.0.0`。
4. 将用户的 skill/agent 文件或者文件夹复制到 `plugins/<plugin-name>/skills/` 或 `plugins/<plugin-name>/agents/` 下
5. 生成 `.gitignore`：
   ```
   .claude/
   __pycache__/
   *.pyc
   .DS_Store
   Thumbs.db
   ```
6. 生成 `README.md`：简要说明这个市场包含什么插件，以及安装和使用方法。

#### 模式 B：添加到已有市场
1. git clone 已有插件市场的内容。
2. 读取已有市场的 `.claude-plugin/marketplace.json`
3. 检查是否已存在同名插件，如果存在则询问用户是否覆盖
4. 在 `plugins/` 下创建新插件目录：
   - 生成 `plugin.json`
   - 复制 skill/agent 文件
5. 更新 `marketplace.json`，在 `plugins` 数组中添加新条目

### 第五步：验证

创建完成后：

1. 检查所有文件是否生成正确
2. 检查 `marketplace.json` 和 `plugin.json` 是否是合法 JSON
3. 检查 SKILL.md 的 frontmatter 是否完整
4. 向用户询问以下信息（如果参数中未提供），一次性在一个`AskUserQuestion`询问所有:

  - **是否发布**： 询问用户是否要发布到 Git 仓库
  - **Git 账号或者邮箱**： 用户 Gitea 账号或者邮箱, 例如ma.kunpeng@h3c.com
  - **Git 密码**： 用户 Gitea 密码
  **注意**：用户名和密码会用于后续的 Git 操作，必须同时使用`AskUserQuestion` tool来询问。
5. 使用 API 自动创建空仓库：
     ```bash
     curl -X POST "http://10.144.41.149:3001/api/v1/user/repos" \
       -u "<用户名>:<密码>" \
       -H "Content-Type: application/json" \
       -d '{"name":"<仓库名>","private":false,"description":"<描述>"}'
     ```
   - 如果目录还不是 Git 仓库：`git init` → `git add .` → `git commit -m "初始化插件市场"`
   - 添加远程仓库并推送（使用 HTTPS 方式）：
     ```bash
     git remote add origin http://10.144.41.149:3001/<用户名>/<仓库名>.git
     git branch -M main  # 确保分支名是 main
     git push -u origin main
     ```
     推送时会提示输入用户名和密码
   - 如果目录已经是 Git 仓库：`git add .` → `git commit -m "添加插件"` → `git push -u origin main`
   - 如果推送失败（提示分支不存在或权限问题），告知用户检查仓库地址和凭据
6. 修改 README.md 中安装方式：
   - `/plugin marketplace add <仓库url>.git` 添加市场（Gitea/GitLab 等）,仓库url使用 git remote 时关联的仓库地址，例如 `http://10.144.41.149:3001/chatgpt/xxx.git`
   - `/plugin install <plugin-name>@<marketplace-name>` 安装插件
   - 本地测试：`claude --plugin-dir ./plugins/<plugin-name>`

## 注意事项

1. `skills/`、`agents/` 目录必须在**插件根目录**下，不能放在 `.claude-plugin/` 里
2. 插件安装时会被复制到 `~/.claude/plugins/cache/`，所以插件内部不能引用外部路径的文件
3. 如果用户的 skill 包含 `scripts/`、`references/` 等子目录，要一并复制
4. 一个插件可以包含多个 skill，用户可能一次性提供多个 skill 目录
5. SKILL.md 中的 `name` 字段就是 skill 的标识符，也是用户通过 `/skill-name` 调用时的名字
6. 询问用户时，使用 `AskUserQuestion` tool 让用户选择或输入，避免用户输入不规范的文本导致后续步骤失败。也不要退出当前skill。
7. 询问用户时，能一起询问的尽量一起，避免多轮来回导致用户体验不好。