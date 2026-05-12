# 开发指南

完整环境变量与手工配置位置请先看：[`Environment Setup`](environment-setup.md)。

## 初始化

```bash
git clone git@github.com:neo-banker/neobanker-agent.git
cd neobanker-agent
uv sync --all-extras
```

## 运行测试

```bash
# 全量测试
uv run pytest -v

# 指定文件
uv run pytest tests/test_health.py -v

# 覆盖率
uv run pytest --cov=. --cov-report=term-missing
```

## 本地运行

```bash
# 必需环境变量
export ZHIPUAI_API_KEY=<your-glm-key>
export GEMINI_API_KEY=<your-gemini-key>
export AGENT_INTERNAL_KEY=change-me-in-dev

# 可选：区域限制策略
export AGENT_DEPLOYMENT_REGION=HK
export AGENT_GEMINI_BLOCKED_REGIONS=CN,HK

# 启动服务（热重载）
uv run uvicorn main:app --reload --port 8000
```

## 快速接口验证

```bash
curl -X POST http://localhost:8000/agent/chat \
  -H "Content-Type: application/json" \
  -H "X-User-Region: HK" \
  -d '{"message": "Tell me about ZA Bank"}'
```

## 本地文档预览

```bash
uv run mkdocs serve
# 访问 http://localhost:8001
```

## 代码规范

- Lint：`ruff`
- Python 3.11+ 类型注解与 dataclass
- 异步优先（FastAPI + httpx）

```bash
uv run ruff check .
uv run ruff format .
```

## 英文副本

英文版见：`development.en.md`
