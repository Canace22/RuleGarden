# RuleGarden

*RuleGarden — A self-evolving rule system that grows from experience.*

一套通用的、能够自我生长和持续演化的规则体系，给 AI 编程助手（Cursor、Claude Code、Codex）用。

**规则不是被静态维护的，而是在实践、反馈、纠错中不断生长的。**

把规则当作可以播种、生长、修剪、淘汰的知识。所以它叫 Garden：强调的是演化（Evolution）、生长（Growth）、涌现（Emergence），而不是同步或保管。

![规则萌芽 → 实践验证 → 迭代演化 → 修剪淘汰](assets/lifecycle.png)

**自生长不等于无限累积**。一套真正有价值的自生长规则体系，还应该能够识别错误规则、解决冲突、主动淘汰过时规则。

适合这样的你：用 AI 写代码，发现规则文件越写越长、很快过时，或者每开一个新项目都要重写一遍。

## 怎么开始

个人使用推荐用户级安装：**方法装一次，项目经验各自保存**。支持原生 skill 的 AI 可以按需加载；换设备、产品或独立云端环境，需要在对应环境接入。安装提供可调用能力，自动触发仍取决于宿主与模型。

### 复制接入版：把下面整段发给 AI

适合能够读取仓库并写入用户配置的 Codex、Claude Code 等编程助手。下面的提示词只负责接入，通用方法仍只维护在同一份标准 skill 中。

```text
请为当前 AI 产品接入 RuleGarden，让规则沉淀与复核方法可以跨项目使用。
仓库：https://github.com/Canace22/RuleGarden
标准 skill 目录：skills/skill-harvest/（包含 SKILL.md 与 scripts/）
安装说明：INSTALL.md

请直接完成以下工作：
1. 读取仓库的 INSTALL.md 和标准 skill；确认当前产品、运行环境、
   官方支持的用户级 skill 位置及写权限。只安装 skill-harvest，
   不安装项目骨架、其他共享 skill 或扫描所有项目。
2. 检查产品实际加载的用户级目录和当前项目里的同名 skill。
   同内容不重复安装；不同内容保留定制与项目版本，不擅自覆盖或删除。
   无法判断差异时，展示差异和接入建议，明确尚未完成的部分。
3. 将完整标准 skill 安装到所选用户级目录，保留 name: skill-harvest。
   一并复制 scripts/ 中的更新检查器，按安装说明登记来源基线；
   已有安装需更新时，先核对上游版本与本地定制，不直接覆盖。
   不要将仓库克隆到当前业务项目中，不修改其他产品的配置。
4. 在该产品支持的用户级指令中，合并 INSTALL.md 中的简短提醒，
   保留原内容并避免重复；不支持写入时提供可手动粘贴的提醒。
   不把全部 skill 正文塞进每次会话的指令。
5. 经验留在对应项目；先读取项目规则、沿用目录与验证约定。
   单次经验不升级为全局要求，重要修订先做案例对照，
   反复被推翻先复核，用户明确纠正立即遵从。
6. 核对安装文件与来源一致，并说明安装路径、来源版本、提醒状态、
   同名处理结果、调用及更新方式。能查看技能列表时确认发现结果；
   不能时说明“文件已安装，宿主发现待验证”，不要假称已全局生效。
   临时下载与验证文件用完清理，保留用户定制和来源版本记录。

如果没有网络、文件写入或持久安装能力，请说明限制，
只提供当前会话可用的方法或手动安装步骤，不声称跨会话安装成功。
```

### 标准 skill 版：直接安装或交给原生安装器

[`skills/skill-harvest/`](skills/skill-harvest/SKILL.md) 就是完整的标准 skill：包含 `name`、`description` 和工作流正文，可独立安装，无需另外四个共享 skill；可选的每日更新检查需要 Python 3（标准库，无第三方包）。Codex、Claude Code 与其他支持 Agent Skills 的产品共用这份正文，差异只在安装位置和调用入口。

安装位置、调用方法、简短提醒，以及更新与卸载见 [INSTALL.md](INSTALL.md)。完成后可以说“沉淀一下”，让 AI 先说明当前项目、采用的 skill 和经验准备保存的位置，再处理实际经验。

### 每天首次使用时检查更新

启用新版 skill 后，AI 在首次使用时运行随包的检查器，按本机日历日缓存结果。同一安装在多个项目使用，共享当天记录；它不是后台服务，未使用 skill 时不会联网。

- **发现上游变化**：显示已安装和最新提交，再按授权更新；检测过程不覆盖任何 skill 文件。
- **有本地定制**：保留内容并列出修改文件，先给出合并方案。没有旧版基线时也不会直接覆盖。
- **断网或 GitHub 限流**：继续使用本地版，当天不自动重试，次日首次使用再检查。

检查器需要 Python 3，无第三方依赖；缺少运行条件时沉淀与复核仍可使用，但不能声称更新检查已启用。已安装旧版的用户需先更新完整 skill 目录和全局提醒，才能获得此机制。手动检查、缓存位置和来源登记见 [INSTALL.md](INSTALL.md#每日更新检测)。

### 项目版：团队共同维护规则

团队需要把规则随项目一起提交时，保留原有项目接入方式。已经使用用户级版的个人无需为每个项目再安装一遍；接入已有项目时先核对同名版本。

```bash
git clone https://github.com/Canace22/RuleGarden.git
bash RuleGarden/scripts/garden.sh init /path/to/your-project
```

Windows 原生 PowerShell（5.1 或 7）无需 WSL、管理员权限或符号链接：

```powershell
git clone https://github.com/Canace22/RuleGarden.git
powershell -NoProfile -ExecutionPolicy Bypass -File .\RuleGarden\scripts\garden.ps1 init 'D:\work\your-project'
```

已有复杂规则体系的项目，可以只接入 `skill-harvest`，沿用项目自己的正文目录和工具适配入口。`init` 会铺设全部项目骨架；只想使用沉淀机制时选择上面的用户级版或按 [INSTALL.md](INSTALL.md) 单独安装。

初始化后，打开项目里的 `AGENTS.md`，填上项目概述、常用命令和常见入口。`init` 不覆盖已有文件；项目已经有 `AGENTS.md` 时，只需把 [`template/AGENTS.md`](template/AGENTS.md) 的“Skills”一节合并进去，并核对同名 skill 与现有约定。

## 项目版会放入哪些文件

| 文件 | 作用 |
|---|---|
| `AGENTS.md` | 规则主干。每次对话都会全量加载，所以要保持短 |
| `CLAUDE.md` | 一行指针，让 Claude Code 也读到 `AGENTS.md` |
| `.agents/skills/` | 按需加载的工作流（skill），自带 5 个共享 skill 和一份索引 |
| `.claude/skills` | Bash 在目录不存在时创建符号链接；PowerShell 为每个新共享 skill 建立只含引用的入口，保留已有目录与技能 |

## 规则怎么长

| 阶段 | 发生什么 | 谁决定 |
|---|---|---|
| Seed 萌芽 | AI 做完一个有实质内容的任务，把值得记下的做法或坑连同适用条件和证据写进项目 skill | AI 直接写，写完用一句话告诉你 |
| Grow 验证 | 同一条经验在不同模块或情境中得到验证，再提议升为 `AGENTS.md` 的约定 | AI 提议，你确认 |
| Evolve 演化 | 违反了会出实际问题的，升为基本约束；在其他项目也得到验证的，回流到这个仓库的共享 skill | AI 提议，你确认 |
| Prune 修剪 | 规则过时、矛盾或被反复推翻时先复核，再决定保留、收窄、合并、替换或退役 | 项目 skill 由 AI 直接改，其余由 AI 提议 |

新经验先落在 skill 里，是因为 skill 按需加载，多长一些成本很低；`AGENTS.md` 每次对话都要读，只留经过验证的少数几条。

沉淀时说明“发生了什么、什么情况下适用、怎样验证”，区分已验证结果和推测；正文保留可执行流程，较多案例放进对应项目 skill 的参考资料并按需查阅。

重要修订先比较原问题、反例和相邻正常场景的前后结果。不能实际验证时，标明推演或待验证并保留候选，不把未验证的重要修订直接应用；用户明确纠正的要求立即遵从。规则被推翻两次只触发复核，用户偏好和硬约束仍由用户决定。具体权限与流程见 [`skills/skill-harvest`](skills/skill-harvest/SKILL.md)。

## 自带的 5 个共享 skill

| Skill | 什么时候用 |
|---|---|
| [`skill-harvest`](skills/skill-harvest/SKILL.md) | 做完任务后判断要不要沉淀成 skill；发现规则过时或矛盾时提议修剪 |
| [`safe-change-workflow`](skills/safe-change-workflow/SKILL.md) | 改代码前后：定向搜索 → 看懂相关代码 → 最小化改动 → 列 3-5 条 case |
| [`pre-commit-secrets`](skills/pre-commit-secrets/SKILL.md) | 提交前扫描密钥、token、`.env`、私钥 |
| [`mermaid-verify`](skills/mermaid-verify/SKILL.md) | 画完 Mermaid 图后自检能否渲染、暗色下是否清晰 |
| [`human-readable-docs`](skills/human-readable-docs/SKILL.md) | 写 README 等给人看的文档时，切到“第一次来的人”的视角 |

只有 `skill-harvest` 是自生长机制必需的，其余四个不想要可以从项目里删掉。

## 项目版的同步

下面命令只同步项目版。用户级安装按 [INSTALL.md](INSTALL.md) 更新一次即可，无需遍历项目。

项目版的共享 skill 更新后，在每个项目里同步一次：

```bash
cd RuleGarden && git pull
bash scripts/garden.sh sync /path/to/your-project
```

Windows 同步：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\RuleGarden\scripts\garden.ps1 sync 'D:\work\your-project'
```

PowerShell 初始化可用 `-ExcludeSkill` 跳过不适用的共享 skill。例如项目禁止 Mermaid 时：

```powershell
& .\RuleGarden\scripts\garden.ps1 init 'D:\work\your-project' -ExcludeSkill mermaid-verify
```

初始化不会自动合并已有 `AGENTS.md` 或改写技能索引，排除技能后也要手动同步索引。共享 skill 中的示例和默认偏好仍须服从项目约束；有冲突时应沿用项目规则或只接入适用流程。

同步的规则很简单：

- 只覆盖共享 skill，`AGENTS.md` 和项目自己的 skill 永远不动。
- 只更新项目里已有的共享 skill，你删掉的不会被加回来。
- 同步会直接覆盖，所以不要在项目里改共享 skill。要定制就另写一个项目 skill；通用的改进提交回这个仓库。

## 需要知道的

- 模板里带着作者的默认偏好，比如“改完列 3-5 条 case”“默认不主动跑测试”。不合适的话，fork 这个仓库后改 `template/` 和对应的 skill。
- 规则只是写给 AI 的要求，它是否每次都照做取决于模型。发现它该沉淀时没提，可以直接说“沉淀一下”；用户级简短提醒用于提高触发概率，不保证每次自动执行。
- macOS、Linux、WSL 使用 Bash；Windows 使用 `scripts/garden.ps1`，支持 PowerShell 5.1 / 7。PowerShell 同步遇到技能目录中的符号链接或 junction 会停止，避免误改链接目标。
- Windows 密钥检查使用 `scan-secrets.ps1 -Mode staged`，也可选择 `working` / `all`。只报告文件与行号，不回显疑似密钥；staged 模式读取暂存版本，working 模式包含未跟踪文件。FAIL 返回 1，执行错误返回 2，WARN 返回 0、需人工复核。
- 内容目前只有中文。
