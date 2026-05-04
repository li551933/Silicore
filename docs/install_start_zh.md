# ChipForge 安装与启动说明

本文档说明如何在本地安装、验证并启动 ChipForge Python 核心平台。

## 1. 环境要求

- 操作系统：Windows / Linux / macOS
- Python：3.9 或更高版本
- 可选：Docker、Kubernetes、Redis、PostgreSQL、MinIO

当前核心 CLI 不依赖第三方库；FastAPI 服务需要安装 `requirements.txt`。

## 2. 获取代码

进入项目根目录：

```powershell
cd E:\codexworkspace\Silicore
```

确认目录中包含：

```text
src/chipforge/
project/
tests/
docs/
pyproject.toml
requirements.txt
```

## 3. 推荐安装方式

创建虚拟环境：

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

安装本地包：

```powershell
python -m pip install -e .
```

如需启动 API 服务，再安装 Web 依赖：

```powershell
python -m pip install -r requirements.txt
```

## 4. 无安装快速启动

如果只想立即运行 CLI，也可以不安装包，直接设置 `PYTHONPATH`：

```powershell
$env:PYTHONPATH = "src"
python -m chipforge inspect project
```

## 5. 初始化项目工作区

创建或补齐 ChipForge 标准项目结构：

```powershell
python -m chipforge init project
```

标准结构如下：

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
```

## 6. 运行质量门禁流水线

执行完整流水线：

```powershell
python -m chipforge run project
```

默认 gate：

```text
Gate 1: Spec
Gate 2: RTL Lint
Gate 3: Simulation
Gate 4: Coverage
Gate 5: Synthesis
Gate 6: Timing
Gate 7: Physical
Gate 8: Signoff Review
```

说明：

- 前 7 个 gate 用于检查规格、RTL、验证、覆盖率、综合、时序和物理设计证据。
- 第 8 个 gate 永远保持人工签核边界，状态为 `review_required`。
- AI 可以解释失败和建议修复，但不会直接声明最终 signoff。

## 7. 查看运行状态

查看项目输入哈希、运行历史和最新 run：

```powershell
python -m chipforge inspect project
```

每次运行会生成：

```text
project/runs/<run_id>/run.json
project/runs/<run_id>/events.jsonl
project/reports/<run_id>-summary.json
project/signoff/review_required.md
```

其中：

- `run.json`：完整运行记录
- `events.jsonl`：结构化审计日志
- `summary.json`：报告摘要
- `review_required.md`：人工签核提示

## 8. 启动 API 服务

安装依赖后启动 FastAPI：

```powershell
uvicorn chipforge.api:create_app --factory --reload --host 127.0.0.1 --port 8000
```

健康检查：

```text
http://127.0.0.1:8000/health
```

常用接口：

```text
POST /projects/init
POST /runs
GET  /runs/{run_id}
```

示例请求体：

```json
{
  "root": "project"
}
```

## 9. 运行测试

执行单元测试：

```powershell
python -m unittest discover -s tests
```

编译检查：

```powershell
python -m compileall -q src
```

## 10. 生产扩展建议

本地版本已经保留生产级扩展接口：

- 使用 `ToolCommand` 接入真实 EDA 工具
- 使用 Docker runner 做工具隔离
- 使用 Kubernetes Job 做弹性调度
- 使用 Redis / RabbitMQ 做任务队列
- 使用 PostgreSQL 保存 run、gate、issue、artifact 元数据
- 使用 S3 / MinIO 保存波形、网表、报告和大型 artifacts
- 使用 RBAC 区分工程师、验证人员、签核人员和管理员权限

推荐生产部署路径：

```text
FastAPI
  -> Queue
  -> Worker
  -> Docker / Kubernetes EDA Runner
  -> PostgreSQL + MinIO
  -> Signoff Dashboard
```

## 11. 常见问题

### 找不到 `chipforge` 模块

执行：

```powershell
$env:PYTHONPATH = "src"
```

或安装本地包：

```powershell
python -m pip install -e .
```

### API 启动失败，提示缺少 FastAPI

安装 Web 依赖：

```powershell
python -m pip install -r requirements.txt
```

### 流水线最终不是 `passed`

这是符合设计的。ChipForge 不替代人工签核，最终 gate 会返回：

```text
review_required
```

真实项目应由授权签核工程师查看证据后完成最终批准。

