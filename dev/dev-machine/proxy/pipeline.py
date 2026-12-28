#!/usr/bin/env python3
"""订阅聚合流水线。

抓取两个机场订阅，把第二订阅里的通过准入检查的节点注入第一订阅（基底），
再注入一个 AI 专用分组和指向它的 AI 规则，输出一份完整 clash 配置。

敏感项从 ~/.config/selfops/proxy/subscription.env 读取；非敏感配置从
同目录 config.yaml 读取。用法：

    python3 -I pipeline.py            # 抓取并写入输出
    python3 -I pipeline.py --check    # 抓取并校验，不写文件
"""
import argparse
import copy
import json
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import time

import yaml

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import quality

ENV_PATH = pathlib.Path.home() / ".config/selfops/proxy/subscription.env"
DEFAULT_OUT = pathlib.Path.home() / ".local/state/proxy/clash.yaml"
JUNK = re.compile(r"剩余流量|套餐到期|流量重置|官网地址|到期时间")


def load_env(path=ENV_PATH):
    """解析 KEY=value 的 env 文件，value 可带单引号或双引号。"""
    if not path.exists():
        raise SystemExit(f"缺少敏感配置：{path}")
    vals = {}
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
            value = value[1:-1]
        vals[key.strip()] = value
    return vals


def fetch(url):
    """用 curl 抓取一个订阅，返回解析后的配置 dict。"""
    if not url.startswith("https://") or re.search(r'[\s"\\]', url):
        raise ValueError("订阅 URL 非法")
    cmd = [
        "curl", "-qfsSL", "--proto", "=https", "--globoff", "-A", "clash.meta",
        "--connect-timeout", "15", "--max-time", "90", "--max-filesize", "8388608",
        "-K", "-",
    ]
    result = subprocess.run(cmd, input=f'url = "{url}"\n'.encode(), capture_output=True)
    if result.returncode != 0:
        raise SystemExit(f"抓取失败：curl {result.returncode}")
    data = yaml.safe_load(result.stdout)
    if not isinstance(data, dict) or not isinstance(data.get("proxies"), list):
        raise SystemExit("订阅缺少 proxies 列表")
    return data


def select_secondary_nodes(secondary, config):
    """按 ai_group.include 关键字抽取并加前缀。

    include 列表顺序即优先级：命中的关键字越靠前，节点在分组里越靠前
    （select 组默认选第一个，所以「台湾」要排在「香港HKT」之前）。
    """
    prefix = config.get("node_prefix", "")
    include = config["ai_group"]["include"]
    picked = []
    for node in secondary.get("proxies", []) or []:
        if not isinstance(node, dict):
            continue
        name = str(node.get("name", "")).strip()
        if not name or JUNK.search(name):
            continue
        for idx, keyword in enumerate(include):
            if keyword in name:
                picked.append((idx, dict(node, name=prefix + name)))
                break
    picked.sort(key=lambda item: (item[0], item[1]["name"]))
    return [node for _, node in picked]


def merge(primary, picked, config):
    """把抽取出的节点并入基底配置，注入 AI 分组与规则。"""
    out = copy.deepcopy(primary)
    proxies = out.setdefault("proxies", [])
    existing = {p.get("name") for p in proxies if isinstance(p, dict)}

    final = []
    for node in picked:
        name = node["name"]
        base = name
        suffix = 2
        while name in existing:  # 重名时追加序号，避免覆盖基底节点
            name = f"{base} #{suffix}"
            suffix += 1
        if name != base:
            node = dict(node, name=name)
        existing.add(name)
        final.append(node)
    proxies.extend(final)

    group_name = config["ai_group"]["name"]
    group = {
        "name": group_name,
        "type": config["ai_group"]["type"],
        "proxies": [n["name"] for n in final] or ["REJECT"],
    }
    out["proxy-groups"] = [group] + list(out.get("proxy-groups", []))

    rules = [f"{rule},{group_name}" for rule in config.get("ai_rules", [])]
    out["rules"] = rules + list(out.get("rules", []))
    return out


def emit(config_dict):
    return yaml.safe_dump(config_dict, allow_unicode=True, sort_keys=False)


def publish(out, text):
    out.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    with tempfile.NamedTemporaryFile(mode='w', dir=out.parent, delete=False) as stream:
        temp = pathlib.Path(stream.name)
        try:
            stream.write(text)
            stream.flush()
            temp.replace(out)
        finally:
            temp.unlink(missing_ok=True)


def build(config, env, report_path=None, previous=None):
    primary = fetch(env["PRIMARY_SUB_URL"])
    secondary = fetch(env["SECONDARY_SUB_URL"])
    picked = select_secondary_nodes(secondary, config)
    history_path = report_path.with_suffix('.history.json') if report_path else None
    history = json.loads(history_path.read_text()) if history_path and history_path.exists() else {}
    picked, report = quality.assess(picked, config['quality'], previous, history)
    for row in report:
        print(row['name'], row.get('score', 'unknown'), row['reasons'] or 'accepted')
    if report_path:
        publish(history_path, json.dumps(history, ensure_ascii=False))
        publish(report_path, json.dumps({'timestamp': int(time.time()), 'nodes': report},
                                        ensure_ascii=False, indent=2))
    if not picked:
        print('没有合格节点，AI 组仅允许 REJECT', file=sys.stderr)
    merged = merge(primary, picked, config)
    return merged, len(primary["proxies"]), picked


def main(argv):
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="只抓取并校验，不写文件")
    parser.add_argument("--out", default=str(DEFAULT_OUT))
    args = parser.parse_args(argv)

    config_path = pathlib.Path(__file__).parent / "config.yaml"
    config = yaml.safe_load(config_path.read_text())
    env = load_env()

    out = pathlib.Path(args.out)
    previous = None
    if out.exists():
        groups = yaml.safe_load(out.read_bytes())['proxy-groups']
        previous = next((group['proxies'][0] for group in groups
                         if group['name'] == config['ai_group']['name'] and group.get('proxies')), None)
    merged, base_count, picked = build(config, env, None if args.check else out.with_suffix('.quality.json'), previous)
    text = emit(merged)
    with tempfile.TemporaryDirectory() as directory:
        root = pathlib.Path(directory)
        shutil.copyfile('/etc/mihomo/Country.mmdb', root / 'Country.mmdb')
        (root / 'config.yaml').write_text(text)
        subprocess.run(['/usr/local/bin/mihomo', '-t', '-d', directory], capture_output=True,
                       check=True, timeout=30)

    group_name = config["ai_group"]["name"]
    names = "、".join(n["name"] for n in picked)
    print(f"基底节点 {base_count} + 注入 {len(picked)} = {len(merged['proxies'])}")
    print(f"AI 分组 {group_name}：{names}")

    if args.check:
        if not picked:
            raise SystemExit('AI 组无可用节点')
        print("校验通过，未写入文件。")
        return

    publish(out, text)
    print(f"已写入 {out}")


if __name__ == "__main__":
    main(sys.argv[1:])
