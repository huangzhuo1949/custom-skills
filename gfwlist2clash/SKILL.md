---
name: gfwlist2clash
description: 将 gfwlist 转换为 Clash 规则并生成配置文件。只要用户提到 gfwlist、Clash、规则转换、替换 rules、shadowsocks_{date}.yaml、订阅转规则、代理规则文件，就必须触发此技能；即使用户没有明确说“用 skill”，也应主动使用。
---

# gfwlist2clash

这个技能用于把 gfwlist 转换成 Clash 可用规则，支持两种模式：

- 模式1：拉取 Clash 配置并替换其 `rules` 段
- 模式2：仅输出规则文件（`payload` 格式）

## 何时使用

当用户出现以下意图时直接使用：

- “把 gfwlist 转成 clash 规则”
- “拉取订阅并替换 rules”
- “生成 shadowsocks_rules_{date}.yaml”
- “做一个 gfwlist2clash 脚本/工具”

## 产出

根据参数生成以下之一：

- `shadowsocks_{date}.yaml`（完整 Clash 配置，`rules` 已替换）
- `shadowsocks_rules_{date}.yaml`（仅 `payload` 规则）

其中 `{date}` 会自动替换为 `YYYYMMDD`。

## 执行步骤

1. 使用内置脚本：`scripts/gfwlist2clash.py`
2. 按用户意图选择模式并执行命令
3. 返回输出文件路径与规则数量
4. 若用户提供的 Clash 配置没有顶层 `rules:`，明确报错并提示检查订阅内容

## 命令模板

### 模式1：替换 Clash 配置 rules

```bash
python scripts/gfwlist2clash.py \
  -gfwlist "https://raw.githubusercontent.com/gfwlist/gfwlist/master/gfwlist.txt" \
  -crash "https://example.com/clash-subscribe" \
  -o "shadowsocks_{date}.yaml"
```

### 模式2：仅输出规则

```bash
python scripts/gfwlist2clash.py \
  -gfwlist "https://raw.githubusercontent.com/gfwlist/gfwlist/master/gfwlist.txt" \
  -o "shadowsocks_rules_{date}.yaml"
```

## 实施注意点

- 优先保留用户给定 URL 与输出文件名。
- 模式1 中 `@@` 白名单会被转换为 `DIRECT` 规则并置于前面，普通规则走推断策略（通常 `PROXY`）。
- 模式2 输出为 `payload` 列表，适配规则集引用场景。
- 若用户只给了 `-gfwlist` 和 `-o`，默认按模式2执行。
