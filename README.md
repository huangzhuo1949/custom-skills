# Custom Skills

This repository contains custom skills developed for OpenCode AI agents, designed to extend the core capabilities with specialized, automated workflows.

## 🧰 Available Skills

### 1. News Aggregator (`news-aggregator`)
A daily automated news aggregation and analysis skill.

**Features:**
- Scrapes and aggregates top news from 5 major global media outlets:
  - 《联合早报网》 (Lianhe Zaobao)
  - 《中时电子报》 (China Times)
  - 《纽约时报》 (The New York Times)
  - 《华尔街日报》 (The Wall Street Journal)
  - 《华盛顿邮报》 (The Washington Post)
- Automatically compares coverage to identify:
  - **Shared Reporting**: Major events covered by multiple outlets.
  - **Exclusive Reporting**: Unique stories covered by individual outlets.
- Automatically outputs the summarized and structured analysis to `/home/huangzhuo/private/news/<date>.md`.

**Trigger Phrases:**
- "收集今天新闻" (Collect today's news)
- "新闻对比" (News comparison)
- "抓取新闻" (Scrape news)
- "今日新闻" (Today's news)

## 🚀 How to Use

These skills are automatically loaded by the OpenCode agent when their description matches the user's prompt or trigger phrases. You can also explicitly instruct the agent to use a specific skill by referencing its name.

## 📁 Repository Structure

Each skill resides in its own directory containing:
- `SKILL.md`: The core definition, prompt instructions, and metadata for the skill.
- `evals/`: Evaluation scripts and test cases for the skill (if applicable).
- `scripts/`: Helper scripts required for the skill execution.

---
*Maintained by [huangzhuo1949](https://github.com/huangzhuo1949)*
