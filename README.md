# Neobanker Agent

AI-powered banking assistant built with FastAPI, GLM-first routing, Gemini fallback, and CSV-first data lookup.

## Quick Start

```bash
git clone git@github.com:neo-banker/neobanker-agent.git
cd neobanker-agent
uv sync
uv run uvicorn main:app --reload --port 8000
curl http://localhost:8000/health
```

## Documentation

- 文档索引与阅读指南: [`docs/README.md`](docs/README.md)
- **服务器部署（手动操作清单）**: [`docs/deployment.md`](docs/deployment.md)
- 环境配置（本地 + 服务器 + CI）: [`docs/environment-setup.md`](docs/environment-setup.md)
- 客户演示指南: [`docs/client-demo-guide.md`](docs/client-demo-guide.md)
- 总体路线图: [`docs/workspace/plans/MASTER_PLAN.md`](docs/workspace/plans/MASTER_PLAN.md)

## 演示问题清单（中文说明，问题可直接复制）

下面 25 个问题按 **5 类 × 5 题** 组织，已按当前 `import_data/csv_data` 数据核对，适合 demo 场景。

### 1) 银行基础信息（Profile）

1. `Tell me about the ZA Bank`
2. `What are ZA Bank's website, SWIFT code, and bank code?`
3. `When was Livi Bank founded, and what is its current status?`
4. `Is weLab Bank a public company, and where is it located?`
5. `Compare ZA Bank and Livi Bank on location, founded_time, and bank_code.`

### 2) 财务与盈亏（Financials）

1. `Compare ZA Bank and LIVI Bank revenue and value_profit_or_loss.`
2. `What is the top three bank with the most value_profit_or_loss?`
3. `For ZA Bank, show if_break_even, break_even_point, value_profit_or_loss, and book_value.`
4. `Rank ZA Bank, Livi Bank, and Fusion Bank by book_value (highest to lowest).`
5. `Among ZA Bank, Livi Bank, weLab Bank, Ant Bank, Fusion Bank, Airstarbank, and PAO Bank, which bank has the smallest loss by absolute value_profit_or_loss?`

### 3) 应用与市场表现（Marketing/App）

1. `What are ZA Bank's Google Play downloads, Google Play star, and App Store star?`
2. `Compare ZA Bank and Livi Bank on user_num, google_play_downloads, app_downloads, and app_store_star.`
3. `Among ZA Bank, Livi Bank, weLab Bank, Fusion Bank, and PAO Bank, which one has the highest app_store_star?`
4. `Which bank has the highest google_play_star among ZA Bank, Livi Bank, weLab Bank, Airstarbank, Ant Bank, Fusion Bank, and PAO Bank?`
5. `For Livi Bank, summarize Google Play vs App Store metrics (downloads, comments, and star ratings).`

### 4) 产品、管理层与新闻（Products / Management / News）

1. `For company_sort_id=1 (ZA Bank), list 5 product_name values from the product table.`
2. `For company_sort_id=6 (Livi Bank), list 5 product_name values and their product_type.`
3. `For company_sort_id=1 (ZA Bank), list 5 management members with management_title and director_type.`
4. `For company_sort_id=6 (Livi Bank), list the latest 3 news titles with update_time and authority.`
5. `Compare the product counts of company_sort_id=1 (ZA Bank) and company_sort_id=6 (Livi Bank).`

### 5) 计算型问题（Calculator Trigger）

1. `Calculate the difference in value_profit_or_loss between ZA Bank and Livi Bank.`
2. `Calculate the average value_profit_or_loss for ZA Bank, Livi Bank, weLab Bank, Ant Bank, Fusion Bank, Airstarbank, and PAO Bank.`
3. `Calculate the difference between ZA Bank's Google Play star and App Store star.`
4. `Calculate the ratio of ZA Bank's Google Play downloads to Livi Bank's Google Play downloads.`
5. `Calculate the average app_store_star for ZA Bank, Livi Bank, weLab Bank, Fusion Bank, and PAO Bank.`
