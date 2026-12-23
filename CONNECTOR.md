# DeepSeek API 连接器教程（CONNECTOR）

本连接器通过 `bin/deepseek.py` 将 DeepSeek API 接入 Muse，用于长文本阅读与结构化报告生成。

## 1. 注册参数

在 Muse 中接入自定义连接器时，使用以下凭据与白名单配置（仅允许访问 `api.deepseek.com`）：

```json
{
  "provider": "deepseek",
  "auth_scheme": "api_key",
  "placement": "bearer_header",
  "api_hosts": ["api.deepseek.com"]
}
```

- **认证方式**：`Authorization: Bearer <api_key>`
- **安全约束**：
  - 禁止将 API Key 写入代码、文档、命令行参数或日志中；
  - `bin/deepseek.py` 已禁用 HTTP 重定向，防止凭据随跳转泄露至第三方域名；
  - 本地独立调试时可通过环境变量 `DEEPSEEK_API_KEY` 注入。

## 2. 调用命令

### 2.1 查询可用模型列表

```bash
python3 bin/deepseek.py models
```

### 2.2 查询账户余额

```bash
python3 bin/deepseek.py balance
```

### 2.3 文件到报告外包（默认 `deepseek-flash` 非思考模式）

```bash
python3 bin/deepseek.py chat \
  --system-file prompts/report-system-prompt.md \
  --prompt "请提炼核心结论并列出异常项" \
  --input-file <material> \
  --output-file <report>
```

- 脚本默认在请求体中显式传入 `"thinking": {"type": "disabled"}` 关闭思考模式。
- 指定 `--output-file` 后，报告正文直接写入 `<report>`（UTF-8 编码），标准输出仅返回状态、字数与 `usage` 元数据，避免长报告占满 Muse 上下文。
- 如需切换模型或开启思考模式，可追加 `--model deepseek-v4-pro` 或 `--thinking`。

## 3. 错误恢复（Error Recovery）

| HTTP 状态码 | 常见原因 | 恢复建议 |
|---|---|---|
| `401` | API Key 无效、过期或未正确注入 | 检查 Muse 中 `deepseek` 凭据或环境变量 `DEEPSEEK_API_KEY` 是否有效，必要时重新生成 Key 并录入。 |
| `403` | Host 未在白名单放行、账号受限或重定向被拦截 | 确认连接器 `api_hosts` 仅包含 `api.deepseek.com`，且请求地址未被代理篡改。 |
| `402` | 账户余额不足 | 先运行 `balance` 确认余额状态，前往 DeepSeek 开放平台充值后再重试。 |
| `429` | 请求频率或并发超出限额 | 降低并发度、采用指数退避重试，或将批处理任务移至闲时执行。 |
| `5xx` | DeepSeek 服务端临时故障或超时 | 确认本次任务可安全重放后，间隔数秒重试；若持续报错，检查官方服务状态页。 |
