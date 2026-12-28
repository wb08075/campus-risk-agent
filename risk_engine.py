# -*- coding: utf-8 -*-
"""判定引擎：纯标准库实现，不依赖任何第三方包，可直接用 PyCharm 运行。

职责只有三件：
1. 读三份知识库 txt，取出官方联系方式、话术类别。
2. 对一条消息做规则比对（R01-R12），得出“真 / 存疑 / 假”。
3. 生成每天推送的那张四行卡片。
"""

import os
import re

BASE = os.path.dirname(os.path.abspath(__file__))
KB_DIR = os.path.join(BASE, 'kb')
if not os.path.isdir(KB_DIR):
    KB_DIR = BASE

# ---------------------------------------------------------------- 规则表
# level：H 高危 / M 中危 / L 低危
RULES = [
    {
        'id': 'R01',
        'name': '要求向个人账户、私人社交账号收款',
        'level': 'H',
        'patterns': [
            r'私人微信', r'个人微信', r'个人支付宝', r'支付宝.{0,4}个人', r'个人号',
            r'个人收款码', r'收款码', r'私下转账', r'转账到(我|他|本人)',
            r'转到我(的)?(微信|支付宝|账户)', r'发红包', r'垫付.{0,8}(账户|微信|支付宝)',
        ],
    },
    {
        'id': 'R02',
        'name': '索要短信验证码、支付密码或银行卡密码',
        'level': 'H',
        'patterns': [r'验证码', r'支付密码', r'银行卡密码', r'动态码'],
    },
    {
        'id': 'R03',
        'name': '链接不是学校域名，却要求登录、验证或提交信息',
        'level': 'H',
        'patterns': [],  # 单独处理，见 _hit_domain
    },
    {
        'id': 'R04',
        'name': '索要身份证、学生证等证件照片',
        'level': 'H',
        'patterns': [r'身份证.{0,4}(反面|照片|正反面)', r'学生证照片', r'证件照.{0,4}上传'],
    },
    {
        'id': 'R05',
        'name': '限时施压，压缩你的判断时间',
        'level': 'M',
        'patterns': [r'\d+\s*小时', r'仅限今日', r'今晚', r'逾期', r'名额.{0,3}个',
                     r'最后.{0,2}小时', r'当天办'],
    },
    {
        'id': 'R06',
        'name': '没有发文单位、落款或盖章',
        'level': 'M',
        'patterns': [],  # 单独处理，见 _hit_sender
    },
    {
        'id': 'R07',
        'name': '只在群里转发，官网查不到对应通知',
        'level': 'M',
        'patterns': [r'群内转发', r'听说', r'官网查不到', r'据说', r'有人发的'],
    },
    {
        'id': 'R08',
        'name': '要求加私人微信、QQ 单独办理',
        'level': 'M',
        'patterns': [r'加微信', r'加我微信', r'私聊', r'QQ', r'私信', r'单独联系'],
    },
    {
        'id': 'R09',
        'name': '以押金、培训费、保证金、材料费、手续费名义先收钱',
        'level': 'H',
        'patterns': [r'押金', r'培训费', r'保证金', r'材料费', r'手续费', r'先交.{0,6}元'],
    },
    {
        'id': 'R10',
        'name': '承诺高回报、日结工资、垫付返佣',
        'level': 'M',
        'patterns': [r'日结', r'高回报', r'佣金', r'刷单', r'垫付.{0,6}返', r'日赚'],
    },
    {
        'id': 'R11',
        'name': '要求安装非应用商店来源的安装包',
        'level': 'H',
        'patterns': [r'安装包', r'非应用商店', r'下载.{0,4}压缩包', r'apk', r'插件安装'],
    },
    {
        'id': 'R12',
        'name': '使用注销、移交、后果自负等恐吓措辞',
        'level': 'L',
        'patterns': [r'注销学籍', r'最后一次', r'移交公安', r'后果自负', r'追究', r'紧急通知'],
    },
]

# 官方发文单位的常见关键词，用于识别 R06
SENDER_KEYS = ['学院', '教务处', '学生处', '学生工作', '资助中心', '财务处', '保卫处',
               '一卡通', '图书馆', '后勤', '团委', '辅导员', '办公室', '中心', '系部']

# 业务关键词 -> 核实渠道（与知识库01 的条目保持一致）
CHANNEL_MAP = [
    (['学费', '住宿费', '缴费', '补缴'], '财务处'),
    (['校园卡', '一卡通', '饭卡'], '一卡通服务中心'),
    (['助学贷款', '助学金', '奖学金', '资助'], '学生资助管理中心'),
    (['兼职', '勤工助学', '日结', '刷单'], '学校勤工助学中心'),
    (['二手', '教材', '转让'], '校内线下交易或学校认可平台'),
    (['身份证', '验证码', '账号'], '学校保卫处'),
]

AMOUNT_RE = re.compile(r'(\d+(?:\.\d+)?)\s*元')
DOMAIN_RE = re.compile(r'https?://([^\s/，。；、）)]+)|([a-z0-9][a-z0-9\-]{1,62}\.(?:top|xyz|cc|vip|online|shop|site|cn\.com|net|com|cn))', re.I)
ACTION_KEYS = ['验证', '认证', '登录', '登陆', '填写', '提交', '上传', '查询', '办理', '激活']

LEVEL_ORDER = {'H': 0, 'M': 1, 'L': 2}


def _load_kb(filename):
    path = os.path.join(KB_DIR, filename)
    if not os.path.exists(path):
        return ''
    with open(path, 'r', encoding='utf-8') as f:
        return f.read()


def official_phones():
    """从知识库01 取出 名称: 电话 的映射，取不到时返回兜底值。"""
    text = _load_kb('知识库01_官方渠道清单.txt')
    phones = {}
    for line in text.splitlines():
        m = re.match(r'\s*\d+\.\s*([^：:]{2,20})[：:]\s*(\S+)', line)
        if m:
            phones[m.group(1).strip()] = m.group(2).strip()
    return phones


def _hit_domain(text):
    """R03：出现非 edu.cn 域名，且文中有登录、验证、提交类动作。"""
    for m in DOMAIN_RE.finditer(text):
        host = (m.group(1) or m.group(2) or '').lower()
        if not host or host.endswith('edu.cn'):
            continue
        if any(k in text for k in ACTION_KEYS):
            return host
    return None


def _hit_sender(text):
    """R06：全篇找不到任何官方发文单位。"""
    return None if any(k in text for k in SENDER_KEYS) else '无发文单位'


def _match(text):
    """返回命中列表，每项包含规则编号、等级、名称、命中原文片段。"""
    hits = []
    for rule in RULES:
        snippet = None
        for p in rule['patterns']:
            m = re.search(p, text)
            if m:
                snippet = m.group(0)
                break
        if rule['id'] == 'R03':
            host = _hit_domain(text)
            if host:
                snippet = host
        elif rule['id'] == 'R06':
            snip = _hit_sender(text)
            if snip:
                snippet = snip
        if snippet:
            hits.append({
                'id': rule['id'],
                'name': rule['name'],
                'level': rule['level'],
                'snippet': snippet,
            })
    hits.sort(key=lambda h: LEVEL_ORDER[h['level']])
    return hits


def _small_amount(text, high_ids):
    """小额班内事务例外：只命中收款类高危，且金额不超过50元或属于班费。"""
    if not high_ids or not high_ids <= {'R01', 'R09'}:
        return False
    if '班费' in text:
        return True
    amounts = [float(a) for a in AMOUNT_RE.findall(text)]
    return bool(amounts) and min(amounts) <= 50


def verify(text):
    """对一条消息给出判定、依据与核实路径。返回值可直接转成 JSON。"""
    text = (text or '').strip()
    if not text:
        return {'ok': False, 'error': '请输入要判断的内容'}

    hits = _match(text)
    high = {h['id'] for h in hits if h['level'] == 'H'}
    mid = [h for h in hits if h['level'] == 'M']
    low = [h for h in hits if h['level'] == 'L']
    small = _small_amount(text, high)

    if high:
        verdict = '存疑' if small else '假'
    elif mid or low:
        verdict = '存疑'
    else:
        verdict = '真'

    reasons = ['%s：%s（命中原文“%s”）' % (h['id'], h['name'], h['snippet']) for h in hits[:3]]
    if small:
        reasons.append('小额例外：金额较小或属班内自筹，降为存疑，建议改用公开账户并留凭据')
    if not reasons:
        reasons.append('未命中任何破绽规则，且能找到官方发文单位')

    return {
        'ok': True,
        'verdict': verdict,
        'reasons': reasons[:3] if not small else reasons[:4],
        'channel': channel_for(text),
        'hits': [h['id'] for h in hits],
    }


def channel_for(text):
    """按业务关键词给出核实渠道。"""
    phones = official_phones()
    for keys, name in CHANNEL_MAP:
        if any(k in text for k in keys):
            phone = phones.get(name, '')
            return '%s（%s）' % (name, phone) if phone else name
    return '辅导员或学校保卫处（%s）' % phones.get('学校保卫处', '电话待填')


CARD_RISKS = [
    ('缴费类', '“校园卡状态异常，限时点击链接重新验证”',
     '要求限时；链接不是学校域名；索要卡号与验证码', '只在财务处统一划扣或学校官方客户端办理', '一卡通服务中心'),
    ('兼职类', '“日结300，加微信安排，先交培训费”',
     '要求先交钱；不走勤工助学中心；承诺日结高回报', '岗位只从学校勤工助学中心获取', '学校勤工助学中心'),
    ('助学类', '“助学金发放需先交手续费，把验证码发我”',
     '以手续费名义收钱；索要验证码；绕过资助中心', '全部业务在资助管理中心柜台办理', '学生资助管理中心'),
    ('二手类', '“先付款后发货，加我微信私下转账”',
     '诱导脱离平台；先款后货；要求私下转账', '只在校内线下或学校认可平台交易', '学校保卫处'),
    ('冒充类', '“我是你辅导员，换号了，先帮我垫一笔钱”',
     '换号不说明；要求垫付到新账户；无落款无盖章', '挂断后打辅导员原号码或学生工作处核实', '学生工作处'),
]


def daily_card(index=None):
    """生成每日风险卡。index 为轮换序号，不传则按当天日期轮换。"""
    import datetime
    if index is None:
        index = datetime.date.today().toordinal()
    category, risk, points, action, dept = CARD_RISKS[index % len(CARD_RISKS)]
    phones = official_phones()
    phone = phones.get(dept, '')
    tail = '%s %s' % (dept, phone) if phone else '%s（号码以学院公布为准）' % dept
    lines = [
        '今日风险：%s' % risk,
        '识别点：%s' % points,
        '正确做法：%s' % action,
        '核实电话：%s' % tail,
    ]
    return '\n'.join(lines)


if __name__ == '__main__':
    demo = '校园卡状态异常，请在2小时内点击 http://xyk-verify.top 重新验证'
    result = verify(demo)
    print(result['verdict'])
    for r in result['reasons']:
        print(' -', r)
    print('核实路径：', result['channel'])
    print()
    print(daily_card())
