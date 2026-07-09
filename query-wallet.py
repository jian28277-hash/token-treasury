#!/usr/bin/env python3
"""
链上画廊 - 全链钱包查询 + P&L 计算
用法: python3 query-wallet.py <wallet-address>
"""
import json, urllib.request, sys, time

CHAINS = {
    "eth": "https://eth.blockscout.com",
    "arb": "https://arbitrum.blockscout.com",
    "base": "https://base.blockscout.com",
    "op": "https://optimism.blockscout.com",
    "polygon": "https://polygon.blockscout.com",
}

def fetch(url, timeout=12):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "ChainGallery/1.0"})
        return json.loads(urllib.request.urlopen(req, timeout=timeout).read())
    except:
        return {}

def query_wallet(address):
    result = {"address": address, "queried_at": time.strftime("%Y-%m-%d %H:%M:%S"), "chains": {}, "summary": {}}

    for chain_id, base_url in CHAINS.items():
        try:
            info = fetch(f"{base_url}/api/v2/addresses/{address}")
            counters = fetch(f"{base_url}/api/v2/addresses/{address}/counters")
            tokens_data = fetch(f"{base_url}/api/v2/addresses/{address}/tokens?type=ERC-20")

            native = (float(info.get("coin_balance", 0)) / 1e18) if info.get("coin_balance") else 0.0
            tx_count = int(counters.get("transactions_count", 0) or 0)

            # Token holdings
            tokens = {}
            for t in tokens_data.get("items", []):
                tok = t.get("token", {})
                sym = tok.get("symbol", "?")
                val = float(t.get("value", 0)) / 10 ** int(tok.get("decimals", 18))
                if val > 0.0001:
                    tokens[sym] = round(val, 4)

            # Fetch ALL pages of transactions
            all_items = []
            page = 0
            while page < 15:
                url = f"{base_url}/api/v2/addresses/{address}/transactions"
                if page > 0:
                    url += f"?page={page}"
                page_data = fetch(url)
                items = page_data.get("items", [])
                if not items:
                    break
                all_items.extend(items)
                page += 1
                if len(items) < 50:
                    break

            # Analyze transactions
            total_in = total_out = total_gas = 0.0
            txs = []
            addr_lower = address.lower()

            for tx in all_items:
                val = float(tx.get("value", 0)) / 1e18
                fr = tx.get("from", {})
                to = tx.get("to", {})
                fr_addr = fr.get("hash", "") if isinstance(fr, dict) else ""
                to_addr = to.get("hash", "") if isinstance(to, dict) else ""

                if to_addr.lower() == addr_lower:
                    total_in += val
                    direction = "IN"
                elif fr_addr.lower() == addr_lower:
                    total_out += val
                    direction = "OUT"
                else:
                    direction = "SELF"

                # Gas cost
                gas_price = float(tx.get("gas_price", 0)) if tx.get("gas_price") else 0
                gas_used = float(tx.get("gas_used", 0)) if tx.get("gas_used") else 0
                gas_cost = (gas_price * gas_used) / 1e18
                if direction == "OUT" or direction == "SELF":
                    total_gas += gas_cost

                txs.append({
                    "time": str(tx.get("timestamp", "?"))[:10],
                    "value": round(val, 6),
                    "dir": direction,
                    "hash": tx.get("hash", "?")[:14],
                    "gas": round(gas_cost, 8),
                })

            profit_eth = total_in - total_out - total_gas
            profit_usd = round(profit_eth * 2500, 2)  # rough ETH price estimate

            first_tx = txs[-1]["time"] if txs else "unknown"
            last_tx = txs[0]["time"] if txs else "unknown"

            result["chains"][chain_id] = {
                "native_balance": round(native, 8),
                "tx_count": tx_count,
                "tokens": tokens,
                "first_tx": first_tx,
                "last_tx": last_tx,
                "total_in": round(total_in, 8),
                "total_out": round(total_out, 8),
                "total_gas": round(total_gas, 8),
                "profit_eth": round(profit_eth, 8),
                "profit_usd": profit_usd,
                "recent_txs": txs[:15],
            }
        except Exception as e:
            result["chains"][chain_id] = {"error": str(e)}

    # Summary
    all_txs = sum(int(c.get("tx_count", 0) or 0) for c in result["chains"].values())
    total_in_all = sum(c.get("total_in", 0) for c in result["chains"].values() if isinstance(c.get("total_in"), (int, float)))
    total_out_all = sum(c.get("total_out", 0) for c in result["chains"].values() if isinstance(c.get("total_out"), (int, float)))
    total_gas_all = sum(c.get("total_gas", 0) for c in result["chains"].values() if isinstance(c.get("total_gas"), (int, float)))
    profit_all = total_in_all - total_out_all - total_gas_all

    all_tokens = {}
    for c in result["chains"].values():
        for sym, amt in c.get("tokens", {}).items():
            all_tokens[sym] = round(all_tokens.get(sym, 0) + amt, 4)

    first_dates = [c.get("first_tx") for c in result["chains"].values() if c.get("first_tx") and c["first_tx"] != "unknown"]
    wallet_birth = min(first_dates) if first_dates else "unknown"
    if wallet_birth != "unknown":
        birth = time.mktime(time.strptime(wallet_birth, "%Y-%m-%d"))
        age_days = int((time.time() - birth) / 86400)
    else:
        age_days = 0

    result["summary"] = {
        "wallet_birth": wallet_birth,
        "age_days": age_days,
        "age_months": round(age_days / 30.4, 1),
        "total_txs": all_txs,
        "total_in_eth": round(total_in_all, 8),
        "total_out_eth": round(total_out_all, 8),
        "total_gas_eth": round(total_gas_all, 8),
        "total_profit_eth": round(profit_all, 8),
        "total_profit_usd": round(profit_all * 2500, 2),
        "all_tokens": all_tokens,
        "chains_with_activity": [k for k, v in result["chains"].items() if v.get("tx_count", 0) > 0],
        "spam_tokens": [k for k, v in all_tokens.items() if "airdrop" in k.lower() or "claim" in k.lower() or "voucher" in k.lower() or "free" in k.lower()],
    }

    return result

if __name__ == "__main__":
    addr = sys.argv[1] if len(sys.argv) > 1 else "0x025699b57aC063d4D7376C01caCCf6d311CCE2C5"
    print(f"🔍 查询: {addr}\n")
    data = query_wallet(addr)
    s = data["summary"]

    print("═" * 50)
    print(f"📅 创建时间:  {s['wallet_birth']} （{s['age_days']} 天 / {s['age_months']} 个月）")
    print(f"📊 总交易:    {s['total_txs']} 笔")
    print(f"🌐 活跃链:    {', '.join(s['chains_with_activity'])}")
    print("═" * 50)
    print(f"\n💰 盈亏报告:")
    print(f"   总流入:    {s['total_in_eth']:.8f} ETH")
    print(f"   总流出:    {s['total_out_eth']:.8f} ETH")
    print(f"   总 Gas:    {s['total_gas_eth']:.8f} ETH")
    print(f"   ─────────────────────")
    print(f"   📈 净盈亏:  {s['total_profit_eth']:+.8f} ETH （约 ${s['total_profit_usd']:+,.2f}）")
    print("═" * 50)

    print(f"\n🪙 Token 持仓 ({len(s['all_tokens'])} 种):")
    for sym, amt in sorted(s['all_tokens'].items(), key=lambda x: -x[1])[:15]:
        print(f"   {sym:15s} {amt:>20,.2f}")

    if s.get("spam_tokens"):
        print(f"\n⚠️  钓鱼/垃圾 Token ({len(s['spam_tokens'])} 个):")
        for t in s["spam_tokens"]:
            print(f"   - {t}")

    print(f"\n📈 各链 P&L 详情:")
    for cid, cdata in data["chains"].items():
        if cdata.get("tx_count", 0) > 0:
            pnl = cdata.get("profit_eth", 0)
            print(f"   [{cid.upper():6s}] In={cdata['total_in']:.6f} | Out={cdata['total_out']:.6f} | Gas={cdata.get('total_gas',0):.8f} | PnL={pnl:+.6f} ETH (${pnl*2500:+,.2f}) | {cdata['first_tx']} ~ {cdata['last_tx']}")
