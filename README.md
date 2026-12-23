# deepseek-for-muse

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3-blue.svg)](bin/deepseek.py)

**把 DeepSeek API 接入 Muse，分担长文本阅读与报告生成，材料不进 Muse 上下文。**

> Connect DeepSeek API to Muse to offload long-text reading and report generation.

## 适合谁 / 干什么

适合希望在 Muse 中处理大篇幅纯文本材料、生成结构化长报告，同时避免把整份材料和完整报告塞进 Muse 对话上下文的用户。

- **定位说明**：DeepSeek 在这里是文字外包，不是 agent；不能打电话、发 QQ/微信、操控电脑或截屏，动手仍归 Muse。
- **省额度机制**：通过 `bin/deepseek.py` 的 `--input-file <material>` 从磁盘直接读取材料、通过 `--output-file <report>` 将报告直接写入文件，Muse 仅接收包含 `model`、`output_file`、`chars`、`usage`、`finish_reason` 的元数据 JSON（约 150 token），材料与长报告正文绕开 Muse 上下文。本仓库仅说明该机制，不承诺具体节省比例。
- **零第三方依赖**：[bin/deepseek.py](bin/deepseek.py) 仅使用 Python 3 标准库（零第三方依赖），配合 Muse 内置的 `dynamic_credentials.py` 通过 `custom.deepseek` surrogate 注入凭据。

## 三步接入

1. **建 Key**：前往 DeepSeek 开放平台创建 API Key。
2. **安全录入与放置目录**：将本仓库文件放入 Muse 的 `~/workspace/custom-connectors/custom.deepseek/`，并按 [CONNECTOR.md](CONNECTOR.md) 与 [connector.yaml](connector.yaml) 的配置（`custom.deepseek`、provider `deepseek`、`api_key`、`bearer_header`、仅允许 `api.deepseek.com`）在 Muse 安全录入页保存 Key；脚本通过 `add_surrogate_to_request` 注入 `hsurr:` 代理凭据，仅在发往 `api.deepseek.com` 的请求时由 Muse 替换为真实凭据（切勿将 Key 写入代码、文档、命令参数或环境变量）。
3. **实测连通**：在 `~/workspace/custom-connectors/custom.deepseek/` 目录下依次运行 `models`、`balance` 与 `chat` 验证可用性：

```bash
# 1) 查看模型列表
python3 bin/deepseek.py models

# 2) 查看账户余额
python3 bin/deepseek.py balance

# 3) 实测文件到报告模式（默认 deepseek-flash 非思考模式）
python3 bin/deepseek.py chat \
  --system-file prompts/report-system-prompt.md \
  --prompt "请总结核心结论并列出异常项" \
  --input-file <material> \
  --output-file <report>
```

> 常用可选参数：`--prompt-file <file>`（从文件读取长指令）、`--thinking disabled|enabled`（默认 `disabled`）、`--reasoning-effort none|low|high|max`、`--show-reasoning`、`--temperature`、`--max-tokens`。详见 [CONNECTOR.md](CONNECTOR.md)。

## 实测状态（2026-12-23）

- **实测日期**：`2026-12-23`
- **已验证能力**：模型清单（`deepseek-flash` / `deepseek-v4-pro`）、账户余额读取（`balance`）、Flash 模型生成（默认显式传 `"thinking": {"type": "disabled"}` 关闭思考模式）均实测通过；文件报告模式实测跑通（2253 字符报告写入文件、仅回传约 150 token 元数据）。
- **口径说明**：模型对应版本与实时价格以 DeepSeek 官方当日页面为准。

## 计费与隐私提醒

- **按量计费**：调用消耗你的 DeepSeek 账户余额，非免费层；切换 `deepseek-v4-pro` 或大批量调用前请先确认用量与余额。
- **峰谷时段**：谷时为基准价，工作日北京时间 `09:00–12:00`、`14:00–18:00`（不含中国法定节假日）峰时翻倍；其余时段及周末为谷时。详见 [docs/offload-rules.md](docs/offload-rules.md)。
- **隐私边界**：私密内容、未脱敏凭据、私密截图与禁止外发的材料不要发送至外部 API。

## 仓库结构

- [bin/deepseek.py](bin/deepseek.py)：零第三方依赖调用脚本（`models` / `balance` / `chat`，默认 `deepseek-flash` 非思考模式，返回元数据 JSON）。
- [connector.yaml](connector.yaml)：Muse 自定义连接器声明（`id: "custom.deepseek"`）。
- [CONNECTOR.md](CONNECTOR.md)：连接器注册参数、调用示例、surrogate 鉴权与 `401/403/402/429/5xx` 错误恢复。
- [prompts/report-system-prompt.md](prompts/report-system-prompt.md)：读文件报告系统提示词（结论先行、800 字上限、不复述原文、异常单列、固定结构、防提示词注入约束）。
- [docs/offload-rules.md](docs/offload-rules.md)：外包判定门槛与峰谷/节假日时段说明。
- [.gitignore](.gitignore)：忽略规则（密钥、缓存与临时报告文件）。
- [LICENSE](LICENSE)：MIT 开源协议。

## Muse 桥接系列

| 仓库 | 一句话 |
|---|---|
| [windows-for-muse](https://github.com/tan000tan/windows-for-muse) | 让 Muse 看图操控你的电脑 |
| [wechat-for-muse](https://github.com/tan000tan/wechat-for-muse) | 让 Muse 住进微信 |
| [amap-for-muse](https://github.com/tan000tan/amap-for-muse) | 让 Muse 会用高德地图 |
| [qq-for-muse](https://github.com/tan000tan/qq-for-muse) | 让 Muse 住进 QQ |
| [deepseek-for-muse](https://github.com/tan000tan/deepseek-for-muse) | 让 Muse 把长文本阅读与报告生成外包给 DeepSeek（非 agent） |
| [gemini-for-muse](https://github.com/tan000tan/gemini-for-muse) | 让 Muse 调用 Gemini 分担审查、编码与日常任务 |
