"""pipeline.py 的纯逻辑自测，使用模拟订阅，不访问网络。"""
import pathlib
import ssl
import subprocess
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


def test_auth_probe():
    quality = pipeline.quality
    proxy = (1234, 'local-test')
    with patch.object(quality.http.client, 'HTTPConnection') as connection, \
            patch.object(quality.ssl, 'create_default_context') as context:
        quality.auth_handshake(proxy)
        client = connection.return_value
        assert client.set_tunnel.call_args.args == ('auth.openai.com', 443)
        context.return_value.wrap_socket.assert_called_once_with(client.sock, server_hostname='auth.openai.com')
        client.request.assert_not_called()
        client.close.assert_called_once()

    policy = dict(interface='eth0', allowed_countries=['TW'], networks=['Residential', 'Business'], min_score=80)
    node = {'name': 'candidate'}
    history = {'candidate': [{'time': int(quality.time.time()),
                              'ips': {'www.cloudflare.com': 'old', 'chatgpt.com': 'old'}}]}
    with patch.object(quality, 'auth_handshake') as handshake, \
            patch.object(quality, 'request', return_value='ip=1.1.1.1\nloc=TW') as trace, \
            patch.object(quality, 'exits', side_effect=lambda *_: quality.sample(proxy)), \
            patch.object(quality, 'lookup', return_value=dict(country='TW', network='Business', flags=[], risk=0)):
        approved, rows = quality.assess([node], policy, history=history)
        assert approved == [node] and rows[0]['auth_tls'] == '3/3'
        assert handshake.call_count == 3 and trace.call_count == 2
        assert all('auth.openai.com' not in call.args[0] for call in trace.call_args_list)
        assert rows[0]['history']['7']['samples'] == 2
        for index in range(1, 4):
            handshake.reset_mock()
            handshake.side_effect = [None] * (index - 1) + [ssl.SSLEOFError()]
            approved, rows = quality.assess([node], policy, history=history)
            assert not approved and rows[0]['reasons'] == [f'auth-tls:{index}:SSLEOFError']
            assert handshake.call_count == index and len(history['candidate']) == 2

        handshake.side_effect = None
        trace.side_effect = [trace.return_value, subprocess.CalledProcessError(35, 'curl')]
        approved, rows = quality.assess([node], policy, history=history)
        assert not approved and rows[0]['reasons'] == ['trace:chatgpt.com:curl-35']
        assert len(history['candidate']) == 2


def main():
    test_auth_probe()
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
