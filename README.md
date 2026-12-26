# human-friendly-output

这是一个通用 **Agent Skill**，专门解决 AI 文档与回答难读的问题。它零项目依赖，可跨 Claude Code、Codex 与 Antigravity 使用。

## 30 秒核心结论

- **解决什么痛点**：AI 受“冗长偏置”驱动，容易输出文字墙、9 列宽表、裸编号与流水账，导致人类审阅疲劳。
- **核心解法**：**人机分轨**（人只看决策摘要与风险，明细收入折叠区）；同时保证**零信息丢失**（只改层次与载体，不删规则与证据）。
- **怎么接入**：安装本 Skill 管住文档生成。若要管住平时短问答，把 [always-on-rule-snippet.md](templates/always-on-rule-snippet.md) 贴进项目的 `AGENTS.md` 或 `CLAUDE.md`。

## 快速安装

### 方式一：使用 Skills CLI（推荐）

```bash
npx skills add aLivableDedode/human-friendly-output
```

### 方式二：手动克隆到项目或全局目录

```bash
git clone https://github.com/aLivableDedode/human-friendly-output.git .agents/skills/human-friendly-output
```

- 如果你的项目使用 `.claude/skills/` 或全局 `~/.gemini/config/skills/`，克隆或软链到对应目录即可。
- 如需约束日常短问答，复制 [always-on-rule-snippet.md](templates/always-on-rule-snippet.md) 到项目的 `AGENTS.md` / `CLAUDE.md`。

## 4 种工作模式

| 模式 | 适用场景 | 产物或动作 |
|---|---|---|
| **Author** | 新写方案、汇报、说明 | 套用「30 秒决策头」与具象先行表达 |
| **Distill** | 把长文/文字墙改成人话 | 结论与风险置顶，细节收入 `<details>` 折叠 |
| **Audit** | 审查现有文档可读性 | 运行 `lint_readability.py` 并输出 Before/After |
| **Digest** | 关联文档 ≥ 3 份，切屏太累 | 生成单页只读 HTML 审阅看板（支持筛选/折叠） |

## 效果对比

- 示范正例：[examples/good-human-first.md](examples/good-human-first.md)（30 秒决策头 + 异常置顶 + 折叠明细，零信息丢失）
- 反例测试夹具：[tests/fixtures/bad-wall-of-text.md](tests/fixtures/bad-wall-of-text.md)（仅用于脚本测试，包含 8 列宽表与文字墙）

## 本地检查与测试

使用 Python 3.9+ 标准库即可运行，无需额外依赖：

```bash
python3 -B scripts/lint_readability.py examples/good-human-first.md --strict --require-decision-header
python3 -B -m unittest discover -s tests -v
```

<details>
<summary>仓库目录结构与开源协议（点击展开）</summary>

```text
human-friendly-output/
├── SKILL.md                              # Skill 主入口（精简路由与核心红线）
├── README.md                             # 项目说明
├── LICENSE                               # MIT License
├── references/
│   ├── presentation-rules.md             # 展现规范（渐进披露、载体选型、眼动扫描）
│   ├── expression-rules.md               # 表达规范（BLUF、先例后规、去僵尸名词）
│   └── html-digest-guide.md              # 多文档单页 HTML 审阅看板规范
├── templates/
│   ├── always-on-rule-snippet.md         # 可复制的 10 行常驻对话规则
│   ├── decision-header.md.tpl            # 30 秒决策头模板
│   └── review-digest.html.tpl            # 零依赖只读 HTML 审阅看板模板
├── scripts/
│   └── lint_readability.py               # Markdown 可读性自动检查脚本
├── examples/
│   └── good-human-first.md               # 唯一示范正例（零信息丢失改造）
└── tests/
    ├── fixtures/
    │   └── bad-wall-of-text.md           # 仅供测试的反例夹具（禁止模仿）
    └── test_lint_readability.py          # 单元测试与自检回归
```

</details>
