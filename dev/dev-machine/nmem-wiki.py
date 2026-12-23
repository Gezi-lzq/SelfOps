"""从 0.10.136 的原版资源生成本机 Wiki 覆盖文件。仅在部署目录执行。"""
import hashlib
from pathlib import Path
import subprocess


ASSET = 'knowledge-wiki-view-YjzxSoxA.js'
ORIGINAL = '2eb0db9dfe648905e3e33732abd3881800592c22897e6178d2b9a9f7cf36f549'


def patch(source):
    if hashlib.sha256(source).hexdigest() != ORIGINAL:
        raise ValueError('原版资源不匹配，请重新检查当前版本')
    # 只在缺少代表性记忆时请求最近记录，保留原有空间和功能限制。
    # 切换主题时，上个主题的请求状态可能还没被 effect 清空。
    for old, new in [
        (b'&&T!==null&&!D,se=', b'&&T!==null&&!D&&!e.top_memories?.length,se='),
        (b'let k=v??e.top_memories??[]', b'let k=e.top_memories?.length?e.top_memories:v??[]'),
    ]:
        if source.count(old) != 1:
            raise ValueError('无法唯一定位 Wiki 组件')
        source = source.replace(old, new)
    return source


if __name__ == '__main__':
    original = subprocess.check_output([
        'docker', 'exec', 'nowledge-mem', 'cat',
        '/usr/local/share/nowledge-mem/web-dist/assets/' + ASSET,
    ])
    output = patch(original)
    subprocess.run(['node', '--input-type=module', '--check'], input=output, check=True)
    with Path(ASSET).open('xb') as target:
        target.write(output)
    Path(ASSET).chmod(0o644)
