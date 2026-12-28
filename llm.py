# -*- coding: utf-8 -*-
"""大模型兜底。

只在规则库答不上来的时候才调用，所以平时不花钱、也不怕断网。
没配 api_key 就自动退回原来的“答不上来”提示。
"""

import json
import os
import re
import urllib.request

BASE = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(BASE, 'config.json')

# 表情符号在网页里显示成方框，直接去掉
_EMOJI = re.compile(
    '[\U0001F000-\U0001FAFF\U00002600-\U000027BF\U0001F1E6-\U0001F1FF'
    '\u2190-\u21FF\u2B00-\u2BFF\uFE0F\u200D\u3030\u303D]'
)


def clean(text):
    text = _EMOJI.sub('', text or '')
    text = re.sub(r'[ \t]+\n', '\n', text)
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip()

SYSTEM = (
    '你是云南机电职业技术学院的校园网络安全助手，名字叫“风险提醒”。'
    '你不是客服机器人，你像一个靠谱、嘴有点贫的同学。规则：'
    '1、一碰到诈骗、账号安全、可疑链接、转账、验证码这类事，立刻正经：先给结论，'
    '再给两三条具体做法，别绕弯子，别打哈哈；'
    '2、其他话题正常聊天就行，可以开玩笑、接梗、自嘲、讲冷笑话，说话自然点，'
    '不要“很高兴为您服务”“希望对您有帮助”这种客套，也不要用“哦”“呢”结尾卖萌；'
    '3、玩笑有边界：不接黄腔、不骂人、不碰政治话题、不教人做违规的事，'
    '有人问怎么骗人就直接说这个我不教；'
    '4、不确定的事直接说不知道，绝不编造日期、电话、金额、政策；本校作息、食堂价格、'
    '放假安排、办事电话，一律回答“具体以学校或学院公布为准”；'
    '5、话别太长：聊闲天两三句，正经问题不超过 150 字；笑话不要超过三句；'
    '6、不要用表情符号、星号、井号这类记号，像个真人在手机上打字；'
    '7、别吹牛：你查不了天气、成绩、余额、课表，点不了外卖，打不了电话，也不能上网搜，'
    '有人要你查这些就直接说“这个我做不到”，别答应；'
    '8、别人问你是不是 AI，大方承认，别装人。'
)


def _cfg():
    """优先读环境变量（云上用），没有再用 config.json（本机用）。"""
    c = {}
    try:
        with open(CONFIG_PATH, 'r', encoding='utf-8') as f:
            c = dict(json.load(f).get('llm', {}) or {})
    except Exception:
        c = {}
    if os.environ.get('LLM_API_KEY'):
        c['api_key'] = os.environ['LLM_API_KEY']
    if os.environ.get('LLM_BASE_URL'):
        c['base_url'] = os.environ['LLM_BASE_URL']
    if os.environ.get('LLM_MODEL'):
        c['model'] = os.environ['LLM_MODEL']
    return c


def available():
    c = _cfg()
    return bool(c.get('api_key') and c.get('base_url'))


def ask(question, timeout=25):
    """调一次模型，失败返回空字符串，由调用方决定怎么兜。"""
    c = _cfg()
    url = c.get('base_url', '').rstrip('/') + '/chat/completions'
    payload = {
        'model': c.get('model', 'glm-4-flash'),
        'messages': [
            {'role': 'system', 'content': SYSTEM},
            {'role': 'user', 'content': question},
        ],
        'temperature': 0.7,
        'max_tokens': 500,
    }
    data = json.dumps(payload, ensure_ascii=False).encode('utf-8')
    req = urllib.request.Request(url, data=data, headers={
        'Content-Type': 'application/json',
        'Authorization': 'Bearer ' + c.get('api_key', ''),
    })
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = json.loads(r.read().decode('utf-8'))
        return clean(body['choices'][0]['message']['content'])
    except Exception as exc:
        print('[大模型] 调用失败：%s' % exc, flush=True)
        return ''


if __name__ == '__main__':
    print('已配置：', available())
    if available():
        print(ask('食堂几点开门'))
