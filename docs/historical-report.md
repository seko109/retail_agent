# 零售 Agent 集成实验与面试验收

实验日期为 2026-12-07。运行目录为本文件所在的 tau-bench 根目录。

## 验收摘要

16 项已有单元测试全部通过。新增实验运行了真实 FastAPI 应用（ASGI TestClient）、LangGraph 图、LangChain 工具、scikit-learn 检索和 MySQL Community Server 8.4.8。数据库使用独立数据目录和回环端口 33480。模型节点在已验收实验中使用固定回放。另一次在线实验由真实 DeepSeek 完成两轮模型调用，调用 policy 一次并返回文字回答。未统计用量。实验没有部署公网 HTTP 服务。

原始结果见 [retail_lab_results.json](../evaluation/results/retail_lab_results.json)。运行器见 [run_retail_lab.py](../evaluation/run.py)，服务与图见 [retail_lab.py](../app/api/main.py)，版本检索实验见 [retail_policy_eval.py](../app/tools/ranking.py)。

## 一个订单如何完成变更

1. POST /sessions 创建独立演示会话。订单 B 含耳机、键盘，各 100 元；礼品卡余额 500 元。演示假定单用户已获得该会话，无登录模块。
2. POST /sessions/{id}/messages 将自然语言及当前方案交给模型。LangGraph 的 model 节点选择直接回答或发起工具调用；tools 节点按名字执行 lookup、policy、quote、remove，附上调用 ID 回传观察结果。最多六轮模型调用。会话数据库保留业务状态，不保存完整聊天历史。
3. POST /sessions/{id}/plan 按本地可信候选生成报价。耳机改黑补 30 元，键盘改静音补 50 元。预算用整数分表示。每次改案增加版本号。
4. DELETE /sessions/{id}/plan/items/keyboard 删除键盘变更，保留耳机候选。此时旧版本确认无法使用。
5. POST /sessions/{id}/confirm/{version} 是用户显式确认入口。模型工具集中没有确认操作。服务在一个 MySQL 事务内锁定会话行，检查回执、版本、库存、报价和预算，然后执行仓库原有 ModifyPendingOrderItems.invoke 逻辑，保存更新后的订单、支付流水及回执并提交。演示为避免载入整套模拟器，直接从仓库源码加载该方法。
6. 同一会话和版本的重复请求读取已保存回执。这里业务数据与回执共用本地事务；跨系统的真实支付仍需下游幂等键与结果查询接口。

## 实验记录

| 输入或故障 | 实测结果 | 能说明什么 |
|---|---|---|
| 两件合计 8000 分，预算 7999 分 | over_budget | 单件都低于预算仍可能整体超限 |
| 原方案版本 2，移除键盘后为版本 3，再确认版本 2 | needs_confirmation；此时订单无新增支付流水 | 已过期的同意不能授权新版方案 |
| 同时发起两次版本 3 确认 | 两份回执一致；一条 30 元支付流水；最终商品 black、keyboard | 在该次双请求竞争下，只落地一次修改 |
| 回放模型查 modify items | 实际 LangGraph 图执行两轮模型节点、一次政策工具，返回 Modify items | 验证工具调用及结果回传 |
| 同一问题分别按旧规最后一天、新规第一天及新规期间检索 | 不过滤日期命中正确版本 1/3；过滤后 3/3 | 在这组刻意构造的版本冲突中消除了两次过期引用 |
| 模型在线实验 | FastAPI 返回 HTTP 200；DeepSeek 两轮调用，一次 policy 检索并回答 | 已验证一次在线政策问答；尚无多任务成功率、时延或成本数据 |

检索实验把仓库政策按标题分段，另加两条明确标记为 LAB 的带日期条款。使用词级 TF-IDF 与截断 SVD 向量合并候选分数，以日期限定候选范围，再用词项重合重排。30 天与 7 天条款仅用于构造有标准答案的实验。没有日期的普通政策查询采用字符 n-gram 相似度及标题匹配。三条边界样例不能外推为总体准确率。

## 在本机复现

在 PowerShell 进入本目录：

```powershell
python -m unittest -v test_order_plan test_replan test_order_lookup test_agent_turn
.\.venv\Scripts\python run_retail_lab.py
```

第二条命令启动项目内 MySQL、执行 HTTP 应用测试、创建新的独立会话、保存本轮 JSON，并关闭该实验实例。需允许本机回环连接并确保 33480 空闲。二进制、数据和本地随机数据库密码位于被 Git 忽略的 .venv 中。未注册 Windows 系统服务。本实验使用 PyPI 安装依赖和 MySQL 官方归档中的 mysql-8.4.8-winx64.zip。

在线模型配置：在 Windows 开始菜单搜索“编辑账户的环境变量”，打开“用户变量 → 新建”。变量名 DEEPSEEK_API_KEY，变量值填个人 DeepSeek 开放平台密钥。程序支持读取进程环境或当前用户注册表。不要把密钥写进仓库或报告。模型名可用 DEEPSEEK_MODEL 配置；账户需要有可调用模型及余额。再次运行集成实验时，检测到密钥会额外执行真实政策查询，把接口结果加入 JSON。检查真实返回的工具名和回答后再采用面试表述。

## 面试说法

我把订单查找与方案建议放在可调用工具的图中，把用户确认保留在独立写入入口。针对用户改口和重复点击，我用方案版本、行锁及同事务回执控制写入。我在真实 MySQL 上发出两次并发确认，拿到了同一回执，并查库确认只有一条 30 元流水。对政策检索，我用生效日前后相同的问题做对照，能定位错误来自过期条款入选。现有证据覆盖确定性工作流和工具边界；要评价模型决策质量，还需要真实模型、多任务、多轮次的独立评测。

## 在线验收复查

Windows 用户变量已可读取。在线请求成功，模型调用 policy 后概述了 pending 订单的修改范围。该次验证覆盖政策问答；并发写入使用独立的显式确认接口验证。完整回答和工具名已保存到同目录 JSON。
