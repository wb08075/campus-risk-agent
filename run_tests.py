# -*- coding: utf-8 -*-
"""跑二十条样例，打印每条判定与命中规则，最后给出准确率。

用途：一是自测，二是把输出贴进说明书的测试结果表。
运行：python run_tests.py
"""

import sys

from risk_engine import verify
from samples import SAMPLES


def main():
    ok = 0
    print('%-4s %-6s %-6s %-10s %s' % ('编号', '预期', '实测', '命中规则', '样例摘要'))
    print('-' * 78)
    for s in SAMPLES:
        r = verify(s['text'])
        hit = r['verdict'] == s['expect']
        ok += 1 if hit else 0
        print('%-4s %-6s %-6s %-10s %s' % (
            s['id'], s['expect'], r['verdict'] + ('' if hit else ' ×'),
            '、'.join(r['hits']) or '无', s['text'][:24]))
    total = len(SAMPLES)
    print('-' * 78)
    print('通过 %d / %d，准确率 %.0f%%' % (ok, total, ok * 100.0 / total))
    return 0 if ok == total else 1


if __name__ == '__main__':
    sys.exit(main())
