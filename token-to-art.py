#!/usr/bin/env python3
"""
链上画廊 · Token百宝图 — 全自动流水线
输入钱包 → 查代币 → 查价格 → 生成中国风 Prompt → 输出
"""
import urllib.request, json, time, os, sys

CHAINS = {
    "eth": "https://eth.blockscout.com",
    "arb": "https://arbitrum.blockscout.com", 
    "base": "https://base.blockscout.com",
    "op": "https://optimism.blockscout.com",
    "polygon": "https://polygon.blockscout.com",
    "bsc": "https://bsc.blockscout.com",
}

def fetch(url, timeout=12):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "ChainGallery/1.0"})
        return json.loads(urllib.request.urlopen(req, timeout=timeout).read())
    except:
        return {}

def query_tokens(address):
    """Query all tokens across chains"""
    all_tokens = []
    for chain_id, base_url in CHAINS.items():
        try:
            data = fetch(f"{base_url}/api/v2/addresses/{address}/tokens?type=ERC-20")
            for t in data.get("items", []):
                tok = t.get("token", {})
                amt = float(t.get("value", 0)) / 10 ** int(tok.get("decimals", 18))
                if amt > 0.0001:
                    all_tokens.append({
                        "symbol": tok.get("symbol", "?"),
                        "amount": amt,
                        "address": tok.get("address", ""),
                        "chain": chain_id,
                    })
        except:
            pass
    return all_tokens

def get_price(symbol, chain="ethereum"):
    """Get USD price from DexScreener"""
    try:
        url = f"https://api.dexscreener.com/latest/dex/search?q={symbol}"
        data = fetch(url, 8)
        pairs = data.get("pairs", [])
        if pairs:
            best = max(pairs, key=lambda p: float(p.get("liquidity", {}).get("usd", 0) or 0))
            return float(best.get("priceUsd", 0) or 0)
    except:
        pass
    return 0

def build_prompt(tokens_with_value):
    """Build Chinese-style 百宝图 prompt from token data"""
    # Sort by USD value descending
    ranked = sorted(tokens_with_value, key=lambda t: t.get("usd", 0), reverse=True)
    
    if not ranked:
        return None, 0, "empty"
    
    total_value = sum(t.get("usd", 0) for t in ranked)
    
    # Visual tier system
    if total_value > 1_000_000:
        tier, tier_name, bg = "celestial", "天庭仙境", "cloud palace above nine heavens"
    elif total_value > 100_000:
        tier, tier_name, bg = "imperial", "皇家宫殿", "Forbidden City grandeur"
    elif total_value > 10_000:
        tier, tier_name, bg = "noble", "王府庭院", "princely mansion courtyard"
    elif total_value > 100:
        tier, tier_name, bg = "merchant", "商贾宅邸", "wealthy merchant house"
    else:
        tier, tier_name, bg = "scholar", "文人书斋", "scholar's quiet garden"
    
    # Visual mapping for top 8 tokens
    visual_map = [
        ("golden mountain peak", "金山"),
        ("jade palace pavilion", "翡翠宫殿"),
        ("emerald phoenix statue", "绿凤凰"),
        ("golden ingot tower", "金元宝塔"),
        ("bronze ceremonial bell", "铜钟"),
        ("porcelain dragon vase", "龙纹瓷瓶"),
        ("carved jade tablet", "玉牌"),
        ("lacquer treasure box", "漆盒"),
    ]
    
    addr_short = ranked[0].get("wallet", "")[:6] + "..." + ranked[0].get("wallet", "")[-4:] if ranked else "?"
    
    items_desc = []
    for i, t in enumerate(ranked[:8]):
        idx = min(i, len(visual_map) - 1)
        obj_name, _ = visual_map[idx]
        usd_str = f"${t['usd']:,.0f}" if t['usd'] >= 1 else f"${t['usd']:.4f}" if t['usd'] > 0 else "micro-cap"
        items_desc.append(
            f"[{i+1}] {obj_name} with golden plaque reading \"{t['symbol']} {t['amount']:,.0f} tokens — {usd_str}\""
        )
    
    prompt = f"""Chinese imperial treasure inventory scroll painting, "Token Treasury — {tier_name}等级". A grand horizontal scroll on aged silk with ornate dragon border, each treasure item separated by golden dividers, against a {bg} backdrop. The scroll displays {len(ranked[:8])} treasures ranked by value. Left to right: {'. '.join(items_desc)}. Red seal stamp at bottom right inscribed with "{addr_short}". Top banner reads "总估值 ${total_value:,.0f}" in gold calligraphy. Museum-quality Chinese painting, hyper-detailed, 8K, breathtaking."""
    
    return prompt, total_value, tier

def process_wallet(address):
    """Full pipeline: wallet → tokens → prices → prompt"""
    print(f"🔍 {address}")
    
    # 1. Query tokens
    tokens = query_tokens(address)
    real_tokens = [t for t in tokens if not any(w in t["symbol"].lower() for w in ["airdrop", "claim", "voucher", "free", "visit"])]
    print(f"   📡 找到 {len(real_tokens)} 个真实 Token")
    
    if not real_tokens:
        print("   ❌ 无可用 Token")
        return None
    
    # 2. Get prices
    enriched = []
    for t in real_tokens[:20]:  # Limit to top 20
        price = get_price(t["symbol"], t["chain"])
        usd = round(t["amount"] * price, 2)
        enriched.append({**t, "price": price, "usd": usd, "wallet": address})
        status = f"${price:.6f}" if price > 0.000001 else f"${price:.10f}" if price > 0 else "无价"
        print(f"   {t['symbol']:12s} {t['amount']:>18,.2f} × {status} = ${usd:,.2f}")
        time.sleep(0.15)
    
    # 3. Build prompt
    prompt, total_value, tier = build_prompt(enriched)
    
    print(f"\n   🎨 等级: {tier}")
    print(f"   💰 总估值: ${total_value:,.2f}")
    print(f"\n📝 PROMPT:")
    print(prompt)
    
    return {
        "address": address,
        "tokens": enriched,
        "total_usd": total_value,
        "tier": tier,
        "prompt": prompt,
    }

if __name__ == "__main__":
    addr = sys.argv[1] if len(sys.argv) > 1 else "0x73d8bd54f7cf5fab43fe4ef40a62d390644946db"
    result = process_wallet(addr)
    if result:
        # Output JSON for downstream consumption
        out_path = os.path.expanduser(f"~/.openclaw/workspace/isolated/onchain-gallery/output/{addr[:10]}.json")
        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        with open(out_path, "w") as f:
            json.dump(result, f, indent=2, ensure_ascii=False)
        print(f"\n✅ 已保存: {out_path}")
        print(f"\n🚀 复制上面的 PROMPT 到 image_generate 即可出图")
