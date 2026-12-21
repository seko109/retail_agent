# 架构与代码阅读顺序

1. app/api/main.py 创建 FastAPI 应用。POST /sessions 初始化会话，GET /sessions/{sid} 返回完整模拟状态。
2. POST /sessions/{sid}/messages 读取当前方案并注入系统消息。app/agent/graph.py 在模型和工具节点间循环。每轮按顺序执行请求，逐个用 tool_call_id 回传。第六轮仍请求工具时终止。完整消息仅保留在本轮图运行中。
3. app/tools/registry.py 通过闭包绑定 sid。lookup 调用 services/lookup.py，policy 查询 Markdown。quote 和 remove 直接复用订单服务函数，分别对应 POST /sessions/{sid}/plan 与 DELETE /sessions/{sid}/plan/items/{item}。
4. app/services/orders.py 的 confirm 处理 POST /sessions/{sid}/confirm/{version}。先锁行并查回执，再检查版本、非空、库存、价差、预算。调用上游工具后将订单和回执一起提交。
5. app/database/store.py 使用 sessions(id, payload JSON)。payload.data 存放模拟账本，plan 保存当前方案，receipts 按版本字符串索引。方案金额为分，上游金额为元。

## 实现边界

services/plan.py 与 examples/agent_turn.py 保留独立练习，线上接口路径使用 orders.confirm 和 LangGraph。lookup 支持多订单测试，但确认服务固定操作 B。缺货会阻止提交，尚无自动替代搜索。会话行锁只保护本地 JSON，无法保障真实外部支付幂等。
