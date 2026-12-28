# -*- coding: utf-8 -*-
"""推送模块：把文字发到飞书群机器人或企业微信群机器人。

只用标准库 urllib，不装任何第三方包也能跑。
两种群机器人的报文格式不同，这里按 webhook 域名自动识别。
"""

import json
import time
import urllib.request


def _post(url, payload, timeout=15):
    data = json.dumps(payload, ensure_ascii=False).encode('utf-8')
    req = urllib.request.Request(
        url,
        data=data,
        headers={'Content-Type': 'application/json; charset=utf-8'},
        method='POST',
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        body = resp.read().decode('utf-8', errors='replace')
    return resp.status, body


def send_text(webhook_url, text, retries=3, gap=3):
    """发送纯文本。返回 (是否成功, 说明)。

    网络抖动很常见（尤其手机热点），失败就重试，最多 retries 次。
    飞书：{"msg_type": "text", "content": {"text": "..."}}
    企业微信：{"msgtype": "text", "text": {"content": "..."}}
    """
    if not webhook_url:
        return False, '未配置 webhook_url，跳过推送'
    url = webhook_url.strip()
    last = ''
    for attempt in range(1, retries + 1):
        try:
            if 'feishu' in url or 'larksuite' in url:
                status, body = _post(url, {'msg_type': 'text', 'content': {'text': text}})
            elif 'qyapi.weixin' in url or 'wecom' in url:
                status, body = _post(url, {'msgtype': 'text', 'text': {'content': text}})
            else:
                # 钉钉或自定义网关都接受这种最简结构
                status, body = _post(url, {'msgtype': 'text', 'text': {'content': text}})
        except Exception as exc:  # 网络异常不应中断定时任务
            last = '第%d次失败：%s' % (attempt, exc)
            print('[推送] %s' % last, flush=True)
            if attempt < retries:
                time.sleep(gap)
            continue

        ok = status == 200 and ('"code":0' in body or '"errcode":0' in body or 'ok' in body.lower())
        return ok, '第%d次 HTTP %s %s' % (attempt, status, body[:120])
    return False, last or '推送失败'
