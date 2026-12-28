"""pipeline.py 的纯逻辑自测，使用模拟订阅，不访问网络。"""
import pathlib
import sys
from unittest.mock import patch

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import pipeline  # noqa: E402


def fixture_primary():
    return {
        "port": 7890, "socks-port": 7891, "mode": "rule",
        "proxies": [{"name": "香港Z02", "type": "ss", "server": "a", "port": 1}],
        "proxy-groups": [{"name": "🔰 选择节点", "type": "select", "proxies": ["香港Z02"]}],
        "rules": ["MATCH,🔰 选择节点"],
    }


def fixture_secondary():
    return {
        "proxies": [
            {"name": "🇹🇼台湾 | 避免晚高峰使用", "type": "vless", "server": "b", "port": 443},
            {"name": "🇹🇼台湾2 | 避免晚高峰使用", "type": "vless", "server": "c", "port": 443},
            {"name": "🇭🇰香港HKT | 高速专线-hy2", "type": "hysteria2", "server": "d", "port": 443},
            {"name": "🇺🇸美国01", "type": "vless", "server": "e", "port": 443},
            {"name": "剩余流量: 100G", "type": "ss", "server": "x", "port": 1},
        ],
    }


def fixture_config():
    return {
        "node_prefix": "[赔钱] ",
        "ai_group": {"name": "🤖 AI 节点", "type": "select", "include": ["台湾", "香港HKT"]},
        "ai_rules": ["DOMAIN-SUFFIX,openai.com", "DOMAIN-KEYWORD,anthropic"],
    }


def main():
    now = 40 * 86400
    records = [{'time': now - age * 86400, 'ips': {'web': 'fixed', 'chatgpt.com': address}}
               for age, address in [(31, 'old'), (8, 'a'), (7, 'b'), (0, 'b')]]
    stats = pipeline.quality.stability(records, now)
    assert stats['7']['samples'] == 2 and stats['7']['changes'] == {'web': 0, 'chatgpt.com': 0}
    assert stats['30']['samples'] == 3 and stats['30']['changes']['chatgpt.com'] == 1
    policy = {'allowed_countries': ['TW'], 'min_score': 80, 'networks': ['Residential'], 'interface': 'eth0'}
    candidates = [{'name': 'first'}, {'name': 'second'}]
    clean = dict(risk=0, country='TW', network='Residential', flags=[])
    samples = {'web': ('1.1.1.1', 'TW'), 'ai': ('1.1.1.1', 'TW')}
    with patch.object(pipeline.quality, 'exits', return_value=samples) as probe, \
            patch.object(pipeline.quality, 'lookup', return_value=clean) as lookup:
        approved, report = pipeline.quality.assess(candidates, policy, 'second')
        assert approved == candidates[::-1] and lookup.call_count == 1
        for change in [dict(country='HK'), dict(network='Business'), dict(risk=21), dict(flags=['vpn'])]:
            lookup.return_value = dict(clean, **change)
            assert not pipeline.quality.assess(candidates, policy)[0]
        lookup.return_value = clean
        probe.return_value = dict(samples, ai=('1.1.1.1', 'HK'))
        assert not pipeline.quality.assess(candidates, policy)[0]
        probe.side_effect = TimeoutError
        assert not pipeline.quality.assess(candidates, policy)[0]
    assert pipeline.merge(fixture_primary(), [], fixture_config())['proxy-groups'][0]['proxies'] == ['REJECT']
    config = fixture_config()
    picked = pipeline.select_secondary_nodes(fixture_secondary(), config)
    names = [n["name"] for n in picked]
    assert names == ["[赔钱] 🇹🇼台湾 | 避免晚高峰使用",
                     "[赔钱] 🇹🇼台湾2 | 避免晚高峰使用",
                     "[赔钱] 🇭🇰香港HKT | 高速专线-hy2"], names
    assert all(not n["name"].startswith("剩余流量") for n in picked)

    merged = pipeline.merge(fixture_primary(), picked, config)
    assert merged["proxy-groups"][0]["name"] == "🤖 AI 节点"
    assert merged["proxy-groups"][0]["type"] == "select"
    assert merged["proxy-groups"][0]["proxies"] == names
    assert merged["rules"][0] == "DOMAIN-SUFFIX,openai.com,🤖 AI 节点"
    assert merged["rules"][1] == "DOMAIN-KEYWORD,anthropic,🤖 AI 节点"
    assert merged["rules"][-1] == "MATCH,🔰 选择节点"
    assert len(merged["proxies"]) == 4  # 1 基底 + 3 注入

    # include 不命中时，select 返回空，merge 前调用方会拒绝
    empty = pipeline.select_secondary_nodes(
        {"proxies": [{"name": "美国01", "type": "vless", "server": "e", "port": 1}]}, config)
    assert empty == []

    # 重名节点会被追加序号
    dup = [{"name": "香港Z02", "type": "vless", "server": "f", "port": 443}]
    merged2 = pipeline.merge(fixture_primary(),
                             [dict(dup[0], name="[赔钱] 香港Z02")], config)
    assert "[赔钱] 香港Z02" in [p["name"] for p in merged2["proxies"]]

    print("test_pipeline OK")


if __name__ == "__main__":
    main()
