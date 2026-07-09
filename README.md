# 🏯 链上百宝图 (On-Chain Token Treasury)

> 输入钱包地址，生成专属中国风「代币百宝图」

## What It Does

输入任何 EVM 钱包地址，自动：
1. **跨 6 链扫描** Token 持仓（ETH / ARB / BASE / OP / Polygon / BSC）
2. **实时查询** 每个 Token 的 USD 价格（DexScreener）
3. **按价值排名**，匹配 5 级中国风视觉体系
4. **AI 生成古画**「百宝图」— 每个代币 = 一个独立宝物

## Visual Tiers

| 总估值 | 等级 | 画面风格 |
|--------|------|----------|
| $0 - $100 | 文人书斋 | 素雅园林 |
| $100 - $1K | 商贾宅邸 | 玉器青铜 |
| $1K - $10K | 王府庭院 | 金瓦琉璃 |
| $10K - $100K | 皇家宫殿 | 太和殿级 |
| $100K+ | 天庭仙境 | 九霄诸神 |

## Tech Stack

- **Chain Data**: Blockscout API (6 chains)
- **Price Oracle**: DexScreener API
- **AI Image**: OpenAI gpt-image-2
- **Platform**: OKX OnchainOS

## Quick Start

```bash
# Query wallet tokens & generate prompt
python3 src/token-to-art.py 0x钱包地址
```

## Example Outputs

| Wallet | Tokens | Tier | Artwork |
|--------|--------|------|---------|
| 0x0256... (Personal) | 3 tokens, ~$0 | Scholar | Jade Panda Garden |
| 0x73d8... (Degen) | 20+ tokens, ~$66M | Celestial | Imperial Treasury |

## Track

OKX BuildX Hackathon — X Layer Arena

## Contact

Telegram: @lvjwrogm

## Agentic Wallet

`0x025699b57aC063d4D7376C01caCCf6d311CCE2C5`
