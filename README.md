# AI Agent 实习任务包 · 设备停机检修判定

> AI Agent Intern Assignment — Data Center Equipment Maintenance Judgment

本仓库是「机房设备停机检修判定」AI Agent 实习任务的完整交付物：在原任务包基础上补齐了**评分表（Rubric）**、**程序化评分器（Verifier）**、**增量型工作方法 Skill**，并附带两组受控运行记录用于验证评分器的区分力。

## 目录结构

```text
ai_agent_intern_assignment_complete/
└── 任务包/
    ├── 材料/                    原有任务材料（只读，未修改）
    ├── 任务书.md                任务说明（未修改）
    ├── gold/                    Gold 标准判定（未修改）
    ├── environment/Dockerfile   运行环境（未修改）
    ├── run.sh                   任务 Agent 运行脚本（未修改）
    ├── README.md                任务包详细说明（本仓库内容的中文详解）
    ├── rubric.md                100 分评分表
    ├── verifier/verify.py       程序化评分器（仅依赖 Python 标准库）
    ├── skill/SKILL.md           增量型工作方法 Skill
    └── runs/                    6 条运行记录（无 Skill ×3 / 有 Skill ×3）
```

## 任务背景

根据自然语言《设备维护规范》与《巡检数据.csv》，对四台设备（SV-001 ~ SV-004）完成停机检修判定，输出《检修判定表.csv》与《判定说明.md》。

任务难点在于把自然语言规范转换为**有优先级、有回退边界**的逐设备规则：

| 难点 | 错误模式 |
|---|---|
| 设备额定上限为空 | 需回退到通用计算机柜限值，否则漏判 |
| 告警条件独立成立 | 不能被正常温度抵消，否则误判 |
| 返修状态先行排除 | 不能被超温现象覆盖 |
| 已有设备额定上限 | 不能误用更宽松的机柜限值 |

## 评分设计（100 分）

- **程序化小计 80 分**（P01–P16）：由 `verifier/verify.py` 完全判定
- **语义小计 20 分**（S01–S02）：按设计输出「待人工/模型判定」

Rubric 每项都写明读取哪个文件、检查哪个字段、通过条件及对应 Gold 行号或单元格，不使用「整体质量」「是否合理」等无判据表述。

## 使用方式

```bash
# 1. 运行评分器
python3 verifier/verify.py <提交目录>              # 提交目录含 检修判定表.csv 与 判定说明.md
python3 verifier/verify.py <提交目录> --json

# 2. 运行原任务 Agent（需 Anthropic 协议端点）
export ANTHROPIC_BASE_URL=<你的 anthropic 协议端点>
export ANTHROPIC_AUTH_TOKEN=<对应 token>
bash run.sh no_skill
bash run.sh with_skill

# 3. 复现实验记录评分
for d in runs/no_skill_* runs/with_skill_*; do
  echo "=== $d ==="
  python3 verifier/verify.py "$d"
done
```

## 验证结果

- **Gold 自测**：P01–P16 全部通过，程序化 80/80；语义 20 分按设计待人工/模型判定。人工复核后 Gold 总分 100/100。
- **Skill 区分力**：无 Skill 组程序化平均 **65/80**（范围 64–66），有 Skill 组 **80/80**，平均差距 **15 分**。差异集中在规则优先级与限值回退等易错点。

> 说明：当前 `runs/` 中为**离线受控回放记录**（非真实模型采样），用于验证评分器与 Skill 的区分力，不冒充外部模型输出；在具备端点的环境中可用真实模型记录替换。

## 原文件未修改证明

`任务书.md`、`材料/`、`gold/`、`environment/Dockerfile`、`run.sh` 与解压后的原任务包字节级一致；新增内容仅位于题目允许的 `README.md`、`rubric.md`、`verifier/`、`skill/` 与 `runs/`。
