# Claude Code 插件市场模板

这是一个 GitHub 模板仓库，用于快速创建 Claude Code 插件市场（Plugin Marketplace）。


## 目录结构

```
my-plugin-marketplace/
├── .claude-plugin/
│   └── marketplace.json          # 市场清单（列出所有插件）
├── plugins/
│   └── my-plugin/                # 你的插件
│       ├── .claude-plugin/
│       │   └── plugin.json       # 插件元数据
│       ├── skills/               # Skill 目录
│       │   └── my-skill/
│       │       └── SKILL.md      # Skill 定义
│       ├── agents/               # Agent 目录（可选）
│       │   └── my-agent.md 
│       └── README.md
├── .gitignore
├── LICENSE
└── README.md
```

## 配置文件说明

### marketplace.json（必需）

位于 `.claude-plugin/marketplace.json`，定义市场的名称和包含的插件列表：

```json
{
  "name": "my-plugin-marketplace",
  "description": "市场描述",
  "owner": { "name": "your-name" },
  "plugins": [
    {
      "name": "my-plugin",
      "source": "./plugins/my-plugin",
      "description": "插件描述"
    }
  ]
}
```

### plugin.json（必需）

位于每个插件的 `.claude-plugin/plugin.json`：

```json
{
  "name": "my-plugin",
  "description": "插件描述",
  "version": "1.0.0",
  "author": { "name": "your-name" }
}
```

### SKILL.md（必需）

位于 `skills/<skill-name>/SKILL.md`，支持两种类型：

**自动触发的 skill**（Claude 根据上下文自动使用）：

```yaml
---
name: my-skill
description: '描述触发条件和使用场景'
---
```

**用户调用的 skill**（通过 `/skill-name` 手动触发）：

```yaml
---
name: my-skill
description: '简短描述，显示在 /help 中'
argument-hint: '[directory_path] [--options]'
---
```

## 如何添加新插件

1. 在 `plugins/` 下创建新目录：`plugins/my-new-plugin/`
2. 创建 `.claude-plugin/plugin.json`
3. 创建 `skills/` 目录，添加 SKILL.md
4. 在根目录的 `marketplace.json` 的 `plugins` 数组中添加条目：

```json
{
  "name": "my-new-plugin",
  "source": "./plugins/my-new-plugin",
  "description": "新插件描述"
}
```

## 如何添加新 Skill

1. 在插件的 `skills/` 下创建目录：`skills/my-new-skill/`
2. 创建 `SKILL.md`，填写 frontmatter 和正文
3. 如需脚本支持，在 skill 目录下创建 `scripts/` 子目录

### SKILL.md frontmatter 字段

| 字段 | 必需 | 说明 |
|------|------|------|
| `name` | 是 | Skill 标识符 |
| `description` | 是 | 触发条件描述（决定 Claude 何时使用此 skill） |
| `argument-hint` | 否 | 参数提示（仅用户调用型 skill 需要） |

### Skill 可包含的子目录

```
skills/my-skill/
├── SKILL.md          # 主定义（必需）
├── scripts/          # 脚本（可选）
├── references/       # 参考文档（可选）
├── agents/           # 子 Agent（可选）
└── assets/           # 模板等静态资源（可选）
```

## 用户安装方式

将仓库推到 GitHub 后，用户通过以下命令添加市场并安装插件：

```bash
# 添加市场
/plugin marketplace add http://10.144.41.149:3001/your-github-username/your-repo-name

# 安装插件
/plugin install my-plugin@my-plugin-marketplace
```


## 团队预配置

在项目的 `.claude/settings.json` 中可以预配置市场，团队成员克隆项目后自动提示安装：

```json
{
  "extraKnownMarketplaces": {
    "my-marketplace": {
      "source": "your-username/your-repo",
      "path": "/path/to/local/cache"
    }
  },
  "enabledPlugins": {
    "my-plugin@my-marketplace": true
  }
}
```

## 注意事项

1. `plugins/`、`skills/`、`agents/` 目录必须放在**插件根目录**下，不能放在 `.claude-plugin/` 里
2. 插件安装时会被完整复制到 `~/.claude/plugins/cache/` 目录，所以插件内部不能引用外部路径的文件
3. skill 的 `description` 是触发机制的核心，写得越具体、覆盖越多触发场景越好
