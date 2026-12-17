# qin-claude-skills

秦的通用工程 Skills（Claude Code 版）。整套打包为一个插件，安装一次即可在本机所有项目中使用。English: [README.md](README.md)。

| Skill | 用途 |
| --- | --- |
| `task-analyze-skill` | 开始、恢复、收尾项目任务：最终结果与验收标准、计划、恢复中断任务、收尾时报告 **Skills used / Memory used** |
| `workflow-skill` | Git 交付、分支与 worktree、并行与后台任务、项目 `Cache/temp-*` 临时文件与清理 |
| `code-skill` | 按所有权与可维护性规则编写、修复、重构、审查代码；Python 规范与检查脚本 |
| `verify-skill` | 用最小的真实检查证明改动有效；回归测试与交付质量控制 |
| `prompt-skill` | 设计、优化、测试 Prompt、CLAUDE.md、Skill 等 AI 指令 |
| `optimization-skill` | 性能、工作流与 Token/上下文成本优化，指令精简，前后对比测量 |
| `project-memory-skill` | 在共享 Obsidian 知识库（qin-llm-wiki）中检索和记录长期项目知识 |
| `management-skill` | 创建、安装、升级、发布 Skills 与插件；项目 AI 索引 |

另含一个简短的 `SessionStart` hook（运行规则 + Cache / AI 索引提示）和用于独立验证的 `qin-verifier` 子代理。

## 安装

要求：Claude Code 2.1 及以上，Python 3.9+。详见 [docs/COMPATIBILITY.md](docs/COMPATIBILITY.md)。

```bash
python3 -B tools/install.py
```

安装器把 `plugin/` 复制到 `~/.claude/skills/qin-claude-skills/`（若设置了 `$CLAUDE_CONFIG_DIR` 则在其下）。下一个会话起（或执行 `/reload-plugins` 后），Claude Code 会在所有项目中以插件 `qin-claude-skills@skills-dir` 加载它。安装记录和备份放在 `~/.claude/qin-skill-packs/`；安装器不会覆盖非自己安装的目录，会报告重名 Skill，不修改 `settings.json`、`CLAUDE.md` 或任何 Codex 目录。

### 从 GitHub 安装

不需要本地仓库，Claude Code 可以直接从本仓库安装：

```bash
claude plugin marketplace add qinbatista/qin-claude-skills
claude plugin install qin-claude-skills@qin-claude-skills
```

更新：先 `claude plugin marketplace update qin-claude-skills`，再 `claude plugin update qin-claude-skills@qin-claude-skills`。
同一台电脑只用一种方式安装：GitHub 安装和 `tools/install.py` 安装同时存在会让 Skill 加载两次，`tools/status.py` 会报告冲突。

| 操作 | 命令 |
| --- | --- |
| 从本仓库更新 | `python3 -B tools/update.py`（`--pull` 先快进拉取本仓库） |
| 查看状态、差异、冲突 | `python3 -B tools/status.py` |
| 回滚到上一次安装 | `python3 -B tools/rollback.py` |
| 卸载 | `python3 -B tools/uninstall.py`（`--purge-backups` 同时删除备份与记录） |
| 验证源码与安装 | `python3 -B tools/verify.py [--installed]` |

暂时停用但不卸载：`claude plugin disable qin-claude-skills@skills-dir`。

## 使用

Skill 会根据自然语言自动触发，例如“继续上次没完成的任务”“检查这段代码”“优化这个 Prompt”“分析上一个项目的技术决策”“更新 Claude Skills”。也可手动调用：`/qin-claude-skills:<skill>`，例如 `/qin-claude-skills:verify-skill`。

Unity 技能包 `qin-claude-unity-skill` 是独立仓库、独立安装，可与本包同时使用。

## 共享知识库

`project-memory-skill` 使用现有的 qin-llm-wiki 知识库（默认 `~/Documents/Obsidian/LLM Memory`，可用 `CLAUDE_OBSIDIAN_VAULT` 覆盖），与 Codex 共用同一份数据。它不会新建第二个知识库，按项目区分记忆，通过知识库自带的加锁工具写入，Claude 专属的行为规则只记在 Claude 自己的记忆中，不写入共享知识库。

qin-llm-wiki 本身没有 Claude 版本，所有 AI 客户端共用同一个 [qin-llm-wiki](https://github.com/qinbatista/qin-llm-wiki)。本包跟随它的版本（`tools/qin-llm-wiki.json`），qin-llm-wiki 更新时本包一起更新，见 [docs/UPGRADE.md](docs/UPGRADE.md#follow-qin-llm-wiki)。

## 仓库文档

- [CLAUDE.md](CLAUDE.md)：在本仓库工作的规则
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)：目录结构与移植约定
- [docs/AUTHORING.md](docs/AUTHORING.md)：Skill 开发规范
- [docs/UPGRADE.md](docs/UPGRADE.md)：适配新版 Claude Code
- [docs/CODEX_PARITY.md](docs/CODEX_PARITY.md)：每天首次启动时与 Codex 版自动对齐，以及两版的对应关系
- [CONTRIBUTING.md](CONTRIBUTING.md)、[CHANGELOG.md](CHANGELOG.md)
