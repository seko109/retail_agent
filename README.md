# Retail Agent · 多商品订单变更实验

在 τ-bench 零售模拟环境中，商品修改成功一次后就不能再改。用户想同时换耳机和键盘，又临时取消键盘，怎样防止旧报价被提交或重复扣款？

本项目用 LangGraph 编排模型与工具，用 FastAPI 单独处理确认请求。MySQL 保存方案、模拟订单与回执。模型可以改报价，最终订单写入需要显式提交方案版本。

[架构与接口](docs/architecture.md) · [实验记录](docs/experiments.md) · [故障案例](docs/failure_cases.md) · [离线结果](evaluation/results/offline.json)

## 快速开始

在项目根目录执行以下 PowerShell 命令。已验证环境为 Python 3.11、MySQL 8.4。单元测试和检索评测无需数据库或模型密钥。

    py -3.11 -m venv .venv
    .venv/Scripts/Activate.ps1
    python -m pip install -r requirements.txt
    python -m unittest discover -v
    python -m evaluation.policy

## 运行订单实验

使用独立测试数据库。管理员先创建 retail_agent 库，为专用账号授予该库的 CREATE、SELECT、INSERT、UPDATE 权限。程序仅创建 sessions 表。配置项见 [.env.example](.env.example)，程序读取进程环境变量，不会自动加载文件。

    $env:MYSQL_HOST = "127.0.0.1"
    $env:MYSQL_PORT = "3306"
    $env:MYSQL_DATABASE = "retail_agent"
    $env:MYSQL_USER = "retail"
    $env:MYSQL_PASSWORD = (Get-Credential -UserName retail -Message "MySQL").GetNetworkCredential().Password
    python -m evaluation.run

每次运行会创建独立模拟会话并写入 evaluation/results/latest.json。默认使用固定模型回放，不调用付费 API。请保留 Python 断言，勿使用 -O。设置 DEEPSEEK_API_KEY 后可执行 python -m evaluation.run --online 追加真实政策问答，可能产生费用。

## 启动本地 API

    python -m app.database.store
    python -m uvicorn app.api.main:app --host 127.0.0.1 --port 8000

访问 http://127.0.0.1:8000/docs 或在另一 PowerShell 窗口执行以下示例。只有 messages 接口需要模型密钥。

    $base = "http://127.0.0.1:8000/sessions"
    $sid = (Invoke-RestMethod -Method Post -Uri $base).id
    $body = '{"items":["headphones","keyboard"],"budget_cents":8000}'
    Invoke-RestMethod -Method Post -Uri "$base/$sid/plan" -ContentType application/json -Body $body
    Invoke-RestMethod -Method Delete -Uri "$base/$sid/plan/items/keyboard"
    Invoke-RestMethod -Method Post -Uri "$base/$sid/confirm/1"
    Invoke-RestMethod -Method Post -Uri "$base/$sid/confirm/2"

预期旧版本返回 needs_confirmation，新版本返回 submitted，补差 3000 分。

## 仓库导航

| 目录 | 内容 |
|---|---|
| app/agent、app/tools | 图路由、工具注册、政策检索与排序 |
| app/services、app/database、app/api | 订单服务、事务、HTTP 入口 |
| tests、examples | 回归测试、手写工具循环、退款对账和故障模拟 |
| evaluation | 实验入口、日期样本和结果快照 |
| tau_bench | 上游零售政策、工具基类、取消和商品修改工具 |

本地演示仅含订单 B 与固定候选，未提供用户鉴权或真实支付。请勿部署到公网。完整上游评测环境及其他业务数据保留在原项目中。

## 来源

复用 [Sierra τ-bench](https://github.com/sierra-research/tau-bench/tree/59a200c6d575d595120f1cb70fea53cef0632f6b) 的部分源码与政策。保留原始 [MIT 许可](LICENSE)。
