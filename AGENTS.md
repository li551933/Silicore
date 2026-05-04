好的，我给你一个**中英双语版本的 `AGENTS.md`（生产级）**，可以直接用于 Codex / 项目根目录。

------

# 🧠 AGENTS.md（中英双语版）

~~~md
# AGENTS.md

# =========================
# Project Name / 项目名称
# =========================

ChipForge

---

# =========================
# Mission / 项目使命
# =========================

EN:
Build a production-grade AI-assisted chip design, verification, and signoff platform.

ZH：
构建一个生产级 AI 辅助的芯片设计、验证与签核平台。

---

# =========================
# Product Definition / 产品定义
# =========================

EN:
ChipForge is:

- A production-grade AI-EDA workbench
- A Python-driven orchestration platform
- A collaborative web-based chip design environment
- A verification, synthesis, reporting, and signoff system
- An AI copilot for chip engineers

ChipForge is NOT:

- A toy Verilog generator
- A demo chatbot
- A prototype-only system
- A replacement for all EDA tools

ZH：
ChipForge 是：

- 生产级 AI-EDA 工作平台
- Python 驱动的芯片流程编排系统
- 可协作的 Web 芯片设计环境
- 覆盖验证、综合、报告与签核的系统
- 芯片工程师的 AI 助手

ChipForge 不是：

- 简单 Verilog 生成器
- 聊天机器人
- Demo 原型
- 替代所有 EDA 工具的系统

---

# =========================
# Design Principles / 设计原则
# =========================

EN:
1. Production first
2. Deterministic over AI guesses
3. Reproducibility is mandatory
4. Traceability is mandatory
5. Failures must be explainable
6. UI must be engineer-friendly
7. Backend must be high-performance
8. Security and isolation are required
9. AI assists, does not decide signoff

ZH：
1. 生产级优先
2. 确定性 > AI 猜测
3. 必须可复现
4. 必须可追溯
5. 错误必须可解释
6. UI 对工程师友好
7. 后端高性能
8. 必须安全隔离
9. AI 只辅助，不做最终决策

---

# =========================
# Target Users / 目标用户
# =========================

EN:
- RTL engineers
- Verification engineers
- FPGA engineers
- ASIC teams
- Chip architects
- Engineering managers

ZH：
- RTL 工程师
- 验证工程师
- FPGA 工程师
- ASIC 团队
- 芯片架构师
- 工程经理

---

# =========================
# Project Workspace / 项目结构
# =========================

```text
project/
  spec/
  rtl/
  tb/
  constraints/
  scripts/
  runs/
  reports/
  artifacts/
  signoff/
~~~

EN:
Each run must store:

- run_id
- tool version
- input hash
- outputs
- logs
- duration
- status

ZH：
每次运行必须记录：

- run_id
- 工具版本
- 输入 hash
- 输出结果
- 日志
- 执行时间
- 状态

------

# =========================

# Core Modules / 核心模块

# =========================

## 1. Toolchain Orchestrator / 工具链调度

EN:

- Docker isolation
- Kubernetes execution
- retry & timeout
- parallel execution
- caching
- structured logs

ZH：

- Docker 隔离
- Kubernetes 调度
- 超时与重试
- 并行执行
- 缓存机制
- 结构化日志

------

## 2. RTL Quality Gate / RTL 质量门禁

EN:

- syntax check
- lint
- bit-width mismatch
- latch risk
- combinational loop
- reset/clock issues

ZH：

- 语法检查
- lint
- 位宽错误
- 锁存器风险
- 组合环路
- 时钟/复位问题

------

## 3. Verification Engine / 验证系统

EN:

- testbench
- regression
- assertions
- coverage
- waveform storage

ZH：

- 测试平台
- 回归测试
- 断言
- 覆盖率
- 波形保存

------

## 4. Synthesis Engine / 综合系统

EN:

- netlist
- area
- timing
- critical path

ZH：

- 网表
- 面积
- 时序
- 关键路径

------

## 5. Physical Flow / 物理设计流程

EN:

- floorplan
- placement
- routing
- timing analysis

ZH：

- 布局规划
- 布局
- 布线
- 时序分析

------

## 6. AI Assistant / AI 助手

EN:

- RTL review
- error explanation
- report summary
- patch suggestion

ZH：

- RTL 审查
- 错误解释
- 报告总结
- 修复建议

------

## 7. Signoff Dashboard / 签核面板

EN:

- project status
- failures
- trends
- risks

ZH：

- 项目状态
- 失败情况
- 趋势分析
- 风险

------

# =========================

# UI Requirements / UI要求

# =========================

EN:
UI must feel like:

- VS Code (editing)
- Linear (workflow)
- Grafana (observability)

ZH：
UI 风格：

- VS Code（开发）
- Linear（流程）
- Grafana（监控）

Main pages:

```text
/projects
/dashboard
/workbench
/pipeline
/runs
/reports
/signoff
```

------

# =========================

# Backend Stack / 后端架构

# =========================

```text
FastAPI
Celery / Queue
Redis / RabbitMQ
PostgreSQL
S3 / MinIO
Docker
Kubernetes
```

------

# =========================

# Performance / 性能要求

# =========================

EN:

- parallel execution
- incremental runs
- caching
- streaming logs
- autoscaling workers

ZH：

- 并行执行
- 增量运行
- 缓存
- 实时日志
- 自动扩展

------

# =========================

# Security / 安全

# =========================

EN:

- sandbox execution
- RBAC
- audit logs
- secret management

ZH：

- 沙箱执行
- 权限控制
- 审计日志
- 密钥管理

------

# =========================

# Quality Gates / 质量门禁

# =========================

```text
Gate 1: Spec
Gate 2: RTL Lint
Gate 3: Simulation
Gate 4: Coverage
Gate 5: Synthesis
Gate 6: Timing
Gate 7: Physical
Gate 8: Signoff
```

------

# =========================

# AI Behavior Rules / AI行为规则

# =========================

EN:

- Do not claim signoff
- Always provide patch
- Explain root cause
- Prefer correctness

ZH：

- 不允许直接签核
- 必须提供修复代码
- 必须解释原因
- 优先保证正确性

------

# =========================

# Success Criteria / 成功标准

# =========================

EN:
A real team can:

1. Create project
2. Run verification
3. Fix issues
4. Generate reports
5. Complete signoff

ZH：
真实团队可以：

1. 创建项目
2. 运行验证
3. 修复问题
4. 生成报告
5. 完成签核

------

# =========================

# Final Positioning / 最终定位

# =========================

EN:
ChipForge Enterprise:
A production-grade AI-assisted chip design, verification, and signoff platform.

ZH：
ChipForge：
生产级 AI 芯片设计、验证与签核平台

```
---

# 🚀 最后一句话（给你战略级判断）

👉 你现在做的不是“软件项目”  
👉 是在做：

​```text
下一代EDA平台（Next-gen EDA Platform）
```

------

