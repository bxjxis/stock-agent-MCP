import os
from dotenv import load_dotenv
from fastmcp import FastMCP
from openai import OpenAI
from tavily import TavilyClient
import akshare as ak

load_dotenv()

mcp = FastMCP("投研助手")

deepseek = OpenAI(
    api_key=os.getenv("DEEPSEEK_API_KEY"),
    base_url="https://api.deepseek.com",
)
tavily = TavilyClient(api_key=os.getenv("TAVILY_API_KEY"))

# 四大师分析框架 system prompt（精简版，控制 token）
SYSTEM_PROMPT = """你是资深投资研究员，运用巴菲特-芒格-段永平-李录四大师框架分析股票。

框架：
1. 生意本质（段永平）：定价权/护城河/可持续竞争优势，一句话定义
2. 护城河（巴菲特）：品牌/转换成本/网络效应/规模效应/技术壁垒，逐一评级
3. 逆向思考（芒格）：失败路径清单（表格：路径/概率/影响）
4. 文明趋势（李录）：行业是否处于范式转移
5. 估值：当前贵/合理/便宜，买入价格区间，买入/观望/回避建议

输出格式（严格按此）：
## 执行摘要（≤200字）
{核心结论，必须给出明确建议}

## 完整分析
{按五个框架展开，用 Markdown 表格呈现关键数据}"""


def _get_akshare_data(ticker: str) -> str:
    """A股结构化财务数据，失败时静默返回空字符串"""
    # 仅处理6位纯数字的A股代码
    if not (ticker.isdigit() and len(ticker) == 6):
        return ""
    try:
        info = ak.stock_individual_info_em(stock=ticker)
        indicator = ak.stock_a_indicator_lg(stock=ticker)
        return (
            f"基本信息：\n{info.to_string(index=False)}\n\n"
            f"估值指标（近期）：\n{indicator.tail(5).to_string(index=False)}"
        )
    except Exception:
        return ""


def _search_news(query: str) -> str:
    """Tavily搜索，返回拼接文本"""
    results = tavily.search(query=query, max_results=6, search_depth="advanced")
    return "\n\n".join(
        f"[{r['title']}]\n{r['content']}"
        for r in results.get("results", [])
    )


@mcp.tool()
def investment_research(ticker: str, company: str) -> str:
    """
    四大师框架（巴菲特/芒格/段永平/李录）深度投研分析。
    返回：200字执行摘要 + 完整 Markdown 报告。

    Args:
        ticker:  股票代码，如 000725 / AAPL / GLW / VOO
        company: 公司名称，如 京东方A / 苹果 / 康宁 / 标普500ETF
    """
    financial_data = _get_akshare_data(ticker)
    news = _search_news(f"{company} {ticker} 财报 投资分析 2026")

    context = f"""分析标的：{company}（{ticker}）

=== 结构化财务数据（AkShare）===
{financial_data or "（非A股或数据不可用，请从新闻中提取关键财务指标）"}

=== 最新资讯与分析（Tavily）===
{news}"""

    resp = deepseek.chat.completions.create(
        model="deepseek-chat",
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"请完整分析：\n{context}"},
        ],
        max_tokens=4096,
        temperature=0.3,
    )
    return resp.choices[0].message.content


def _llm(system: str, user: str, max_tokens: int = 2000) -> str:
    resp = deepseek.chat.completions.create(
        model="deepseek-chat",
        messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
        max_tokens=max_tokens,
        temperature=0.4,
    )
    return resp.choices[0].message.content


@mcp.tool()
def investment_team(ticker: str, company: str) -> str:
    """
    四角色团队多空对辩分析（比 investment_research 更深入）。
    流程：多头立场 → 空头反驳 → 裁判综合裁决。
    耗时约60-90秒，返回完整辩论报告。

    Args:
        ticker:  股票代码，如 605020 / AAPL / GLW
        company: 公司名称，如 永和股份 / 苹果 / 康宁
    """
    financial_data = _get_akshare_data(ticker)
    news = _search_news(f"{company} {ticker} 财报 竞争 风险 2026")

    base_context = f"""标的：{company}（{ticker}）

财务数据（AkShare）：
{financial_data or "（非A股）"}

市场资讯（Tavily）：
{news}"""

    # Round 1：多头分析师
    bull = _llm(
        system="""你是激进的多头分析师，任务是找出这家公司最强的投资逻辑。
聚焦：护城河证据、盈利增长驱动、被市场低估的优势、合理目标价。
输出格式：## 多头论点\n{5-7条核心理由，每条附数据}\n\n## 目标价：{价格} 理由：{一句话}""",
        user=f"为以下标的构建最强多头论点：\n{base_context}",
    )

    # Round 2：空头分析师（看到多头报告后反驳）
    bear = _llm(
        system="""你是严苛的空头分析师，任务是找出这家公司最致命的问题。
你已经看到多头的论点，逐条反驳并补充多头忽略的风险。
输出格式：## 空头反驳\n{对每条多头论点的反驳}\n\n## 额外风险\n{多头忽略的3-5个风险}\n\n## 合理价值：{价格} 理由：{一句话}""",
        user=f"反驳以下多头观点并补充风险：\n\n【多头报告】\n{bull}\n\n【标的数据】\n{base_context}",
    )

    # Round 3：裁判综合（看过完整辩论）
    verdict = _llm(
        system="""你是独立的投资裁判，综合多空双方论点给出最终裁决。
要求：
1. 评估多空双方论点的质量（谁更有说服力）
2. 给出综合评分（1-10分）
3. 明确的操作建议：买入/观望/回避
4. 具体价格区间

输出格式：
## 执行摘要（≤200字）
{综合结论+操作建议}

## 裁判裁决
### 多头胜出论点
### 空头胜出论点
### 综合评分：X/10
### 操作建议：{买入/观望/回避}，价格区间：{X-Y元}""",
        user=f"综合以下多空辩论给出最终裁决：\n\n【多头】\n{bull}\n\n【空头】\n{bear}",
        max_tokens=2500,
    )

    return f"{verdict}\n\n---\n\n## 附录：完整辩论记录\n\n{bull}\n\n{bear}"


@mcp.tool()
def portfolio_review(holdings: str) -> str:
    """
    持仓组合审视：集中度/相关性/机会成本/调仓建议。

    Args:
        holdings: 持仓描述，如 "腾讯30%, 美团20%, 现金50%"
                  或 "VOO 100股, AAPL 50股 @180"
    """
    news = _search_news(f"投资组合 市场风险 2026 {holdings[:50]}")

    context = f"""持仓：{holdings}

市场背景：
{news}"""

    resp = deepseek.chat.completions.create(
        model="deepseek-chat",
        messages=[
            {"role": "system", "content": """你是组合管理顾问，从巴菲特视角审视持仓。
分析：集中度是否合理、持仓相关性风险、每个仓位的机会成本排序、具体调仓建议。
先输出≤200字执行摘要，再输出完整分析。"""},
            {"role": "user", "content": context},
        ],
        max_tokens=3000,
        temperature=0.3,
    )
    return resp.choices[0].message.content


if __name__ == "__main__":
    port = os.getenv("PORT")  # Railway 自动注入 PORT
    if port:
        mcp.run(transport="sse", host="0.0.0.0", port=int(port))
    else:
        mcp.run(transport="stdio")  # 本地开发
