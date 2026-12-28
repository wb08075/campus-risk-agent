# -*- coding: utf-8 -*-
"""情景演练：把“遇到这种情况该怎么办”做成三步选择。

不用大模型：每条分支都是写死的，选哪个、对方怎么接、给几分，全部可复现。
分数只用来给反馈，不做排名。

注意：场景里出现的网址都是编造的示例域名（.top），不指向任何真实站点，仅用于演示识别。
"""

SCENARIOS = [
    {
        'id': 'classfee',
        'title': '班长私聊收班费',
        'brief': '班长用小号加你，说导员要收班费，让转到他微信',
        'img': 'sc_classfee.png',
        'start': 'q1',
        'nodes': {
            'q1': {
                'say': '「我是咱们班班长，这个是我小号，现在导员组织班费缴纳，转到我的这个微信上面」',
                'options': [
                    {'text': '打班长原来那个号码核实', 'next': 'a2', 'score': 2,
                     'feedback': '对。真班长不怕你用旧号码找他，怕核实的都是假的。'},
                    {'text': '班长都说了，直接转', 'next': 'b2', 'score': 0,
                     'feedback': '“是我小号”这句话，任何人都能打出来。'},
                    {'text': '在群里问一句“这是班长小号吗”', 'next': 'c2', 'score': 1,
                     'feedback': '方向对，但骗子就在群里，他会自己认。'},
                ],
            },
            'a2': {
                'say': '「别打那个号，我旧号停了。导员不想声张，你先转，我统一交上去」',
                'options': [
                    {'text': '越不让核实越可疑，坚持打旧号码或当面问', 'next': 'e_ok', 'score': 2,
                     'feedback': '对。“不想声张”是最常见的堵你嘴的说法。'},
                    {'text': '那就先转，反正不多', 'next': 'e_bad', 'score': 0,
                     'feedback': '金额小是设计好的，几十块没人愿意报警。'},
                ],
            },
            'b2': {
                'say': '「收到，我记上你的名字了」（过了一会儿，头像换成了别人）',
                'options': [
                    {'text': '立刻截图，找班长本人和导员确认，并报警', 'next': 'e_mid', 'score': 2,
                     'feedback': '补救及时，但钱大概率回不来。'},
                    {'text': '再等等，说不定真是班长', 'next': 'e_bad', 'score': 0,
                     'feedback': '等，是这类骗局里最贵的动作。'},
                ],
            },
            'c2': {
                'say': '「是我，我换号了，你直接转我就行」',
                'options': [
                    {'text': '不信群里的字，私下打旧号码', 'next': 'e_ok', 'score': 2,
                     'feedback': '对。群里那句“是我”，不构成任何证据。'},
                    {'text': '本人都确认了，转', 'next': 'e_bad', 'score': 0,
                     'feedback': '你确认的只是“有人这么打字”。'},
                ],
            },
            'e_ok': {'say': '（对方不再回复）', 'ending': True,
                     'tip': '班费只走班委公开通知的渠道，任何人让你转私人都要核实。'},
            'e_mid': {'say': '（对方已把你拉黑）', 'ending': True,
                      'tip': '损失已经发生，但你做对了后面该做的事。'},
            'e_bad': {'say': '（对方消失，钱没退）', 'ending': True,
                      'tip': '钱转出去那一刻，主动权就不在你手里了。'},
        },
    },
    {
        'id': 'campuscard',
        'title': '校园卡异常链接',
        'brief': '收到一条短信，说你的卡被停用',
        'img': 'sc_card.png',
        'start': 'q1',
        'nodes': {
            'q1': {
                'say': '「您的校园卡状态异常，请在 2 小时内点击 xyk-verify.top 重新验证，逾期停用」',
                'options': [
                    {'text': '不点，自己去学校官方 App 查', 'next': 'a2', 'score': 2,
                     'feedback': '对。限时是催你放弃思考，官网不会只给你两小时。'},
                    {'text': '点开看看，只要不填就没事', 'next': 'b2', 'score': 1,
                     'feedback': '这一步还没输，但假页面会开始要你的学号和密码。'},
                    {'text': '赶紧点，卡不能用就麻烦了', 'next': 'b2', 'score': 0,
                     'feedback': '你被“停用”两个字推着走了，这正是它要的效果。'},
                ],
            },
            'a2': {
                'say': '（App 里显示一切正常，没有任何异常提示）',
                'options': [
                    {'text': '把这条短信举报，并提醒室友别点', 'next': 'e_ok', 'score': 2,
                     'feedback': '对。骗子能骗到你，也能骗到不查的人。'},
                    {'text': '没事就行，删掉不管了', 'next': 'e_mid', 'score': 1,
                     'feedback': '自己安全了，但同班还有几十个人可能正要点。'},
                ],
            },
            'b2': {
                'say': '页面要求输入学号、身份证后六位和银行卡号',
                'options': [
                    {'text': '立刻关掉，去一卡通中心问', 'next': 'e_ok', 'score': 2,
                     'feedback': '对。学校不会让你在陌生域名上填身份证和卡号。'},
                    {'text': '反正是验证，填了', 'next': 'e_bad', 'score': 0,
                     'feedback': '这三样凑齐，足够开一张你的“数字身份证”。'},
                ],
            },
            'e_ok': {'say': '（页面打不开了）', 'ending': True,
                     'tip': '你没有被“限时”推着走，这是最关键的一步。'},
            'e_mid': {'say': '（短信再没来过）', 'ending': True,
                      'tip': '你安全了，但少做了一步：把它举报掉。'},
            'e_bad': {'say': '（三天后有人用你的信息办了网贷）', 'ending': True,
                      'tip': '信息一旦填进陌生页面，就当作已经泄露处理。'},
        },
    },
    {
        'id': 'parttime',
        'title': '兼职日结要垫付',
        'brief': '有陌生人加你，说有轻松的日结工作',
        'img': 'sc_parttime.png',
        'start': 'q1',
        'nodes': {
            'q1': {
                'say': '「日结 120，加微信安排，需先自行垫付 100」',
                'options': [
                    {'text': '拒绝，找勤工助学中心', 'next': 'e_ok', 'score': 2,
                     'feedback': '对。真岗位不会让你先掏钱。'},
                    {'text': '100 不多，垫一下试试', 'next': 'b2', 'score': 0,
                     'feedback': '100 是入场费，后面还有押金、解冻费。'},
                    {'text': '先问清楚垫的钱怎么返', 'next': 'c2', 'score': 1,
                     'feedback': '方向对，记住：问到“先垫付”就该停。'},
                ],
            },
            'b2': {
                'say': '「100 收到，任务要先垫 300 才能派单，做完连本带佣金返你」',
                'options': [
                    {'text': '立刻停手，举报拉黑', 'next': 'e_mid', 'score': 2,
                     'feedback': '止损及时，100 要不回来，300 保住了。'},
                    {'text': '都垫了 100，再垫 300 做完就回本', 'next': 'e_bad', 'score': 0,
                     'feedback': '“回本”这个念头，是这类骗局最赚钱的地方。'},
                ],
            },
            'c2': {
                'say': '「垫的钱做完一单就返，我这边要先垫 100 才给你派单」',
                'options': [
                    {'text': '一听到要自己垫钱就结束对话', 'next': 'e_ok', 'score': 2,
                     'feedback': '对。判断标准只有一条：要不要你先出钱。'},
                    {'text': '100 试试也无妨', 'next': 'e_mid', 'score': 1,
                     'feedback': '你已经知道该停，但还想赌一次。'},
                ],
            },
            'e_ok': {'say': '（对方删除了你）', 'ending': True,
                     'tip': '你没花一分钱，也没浪费一晚上。'},
            'e_mid': {'say': '（对方把你拉黑）', 'ending': True,
                      'tip': '及时停手是对的，别为了追回小钱再垫大钱。'},
            'e_bad': {'say': '（对方消失，前后损失 400）', 'ending': True,
                      'tip': '所有“做几单返现”都是同一个剧本，区别只是金额。'},
        },
    },
    {
        'id': 'secondhand',
        'title': '点链接买二手教材',
        'brief': '群里有人发了个链接，说点进去就能领教材',
        'img': 'sc_book.png',
        'start': 'q1',
        'nodes': {
            'q1': {
                'say': '「收二手教材，需要的点击此链接 http://book-second.top/grab?class=2026」',
                'options': [
                    {'text': '不点，先问他是哪个班的，当面交易', 'next': 'a2', 'score': 2,
                     'feedback': '对。校内二手最简单的保护是：见面、看货、再给钱。'},
                    {'text': '点开看看，不填信息', 'next': 'b2', 'score': 1,
                     'feedback': '点开这一步还没输，但页面会开始要你的手机号和地址。'},
                    {'text': '点进去下单付款', 'next': 'b2', 'score': 0,
                     'feedback': '你连书都没看到，就已经准备付钱了。'},
                ],
            },
            'a2': {
                'say': '「我在校外，见不了面，你点链接下单就行，我寄给你」',
                'options': [
                    {'text': '那就算了，宁可买新的', 'next': 'e_ok', 'score': 2,
                     'feedback': '对。不肯见面的“校内二手”，本身就很奇怪。'},
                    {'text': '那就点链接下单', 'next': 'e_bad', 'score': 0,
                     'feedback': '你绕了一圈，最后还是走到了他想要的那一步。'},
                ],
            },
            'b2': {
                'say': '页面显示「20 元定金锁定教材，请填写手机号和宿舍号」',
                'options': [
                    {'text': '关掉，回去找发链接的人核实', 'next': 'e_ok', 'score': 2,
                     'feedback': '对。定金加上手机号，信息比 20 块值钱得多。'},
                    {'text': '20 块不贵，付了', 'next': 'e_bad', 'score': 0,
                     'feedback': '你付的不只是 20 块，还有手机号和宿舍号。'},
                ],
            },
            'e_ok': {'say': '（链接打不开了）', 'ending': True,
                     'tip': '没点、没填、没付，这次什么都没丢。'},
            'e_bad': {'say': '（页面打不开，对方也不回消息）', 'ending': True,
                      'tip': '陌生链接里的“定金”，基本等于捐款。'},
        },
    },
    {
        'id': 'grant',
        'title': '助学金到账链接',
        'brief': '群里有人说助学金已经到账，附了一个网址',
        'img': 'sc_grant.png',
        'start': 'q1',
        'nodes': {
            'q1': {
                'say': '「今年助学金已到账，领取请点击该网址 http://zz-jx.top/claim」',
                'options': [
                    {'text': '不点，去资助中心或官网查名单', 'next': 'a2', 'score': 2,
                     'feedback': '对。发钱这件事，不需要你去点任何链接。'},
                    {'text': '点开看看有没有我的名字', 'next': 'b2', 'score': 1,
                     'feedback': '查名单不用登录，要你登录的都不是查名单。'},
                    {'text': '点进去按提示填信息领钱', 'next': 'b2', 'score': 0,
                     'feedback': '“领钱”是最容易让人放下戒心的三个字。'},
                ],
            },
            'a2': {
                'say': '（资助中心官网没有任何“点击领取”的通知）',
                'options': [
                    {'text': '把这条消息举报，并在班里提醒', 'next': 'e_ok', 'score': 2,
                     'feedback': '对。这种消息通常是群发的，班里不止你一个收到。'},
                    {'text': '没我的事，划过去', 'next': 'e_mid', 'score': 1,
                     'feedback': '自己避开了，但同班有人会点。'},
                ],
            },
            'b2': {
                'say': '页面要求填学号、身份证号、银行卡号，说要“核对发放账户”',
                'options': [
                    {'text': '关掉，打学院公布的电话核实', 'next': 'e_ok', 'score': 2,
                     'feedback': '对。助学金账户是学校已有的，不需要你再报一次。'},
                    {'text': '反正要发钱，填了', 'next': 'e_bad', 'score': 0,
                     'feedback': '这三样填进去，你的账户就不只你一个人能动了。'},
                ],
            },
            'e_ok': {'say': '（页面打不开了）', 'ending': True,
                     'tip': '你没有被“已到账”三个字推着走。'},
            'e_mid': {'say': '（消息被撤回了）', 'ending': True,
                      'tip': '你安全了，但少做了一步：提醒同班同学。'},
            'e_bad': {'say': '（一周后账户出现一笔陌生贷款）', 'ending': True,
                      'tip': '立刻挂失、改密、报警，越快越有可能截住。'},
        },
    },
]

INDEX = {s['id']: s for s in SCENARIOS}


def _max_score(sc):
    """沿最优选择累计的最大分，路径长短不一，满分按实际算。"""

    def walk(nid):
        node = sc['nodes'][nid]
        if node.get('ending'):
            return 0
        return max(int(o.get('score', 0)) + walk(o['next']) for o in node['options'])

    return walk(sc['start'])


FULL = {s['id']: _max_score(s) for s in SCENARIOS}


def listing():
    return [{'id': s['id'], 'title': s['title'], 'brief': s['brief'], 'img': s.get('img', '')} for s in SCENARIOS]


def _pack(node, node_id):
    out = {'id': node_id, 'say': node['say']}
    if node.get('ending'):
        out['ending'] = True
        out['tip'] = node['tip']
        out['options'] = []
    else:
        out['options'] = [{'text': o['text']} for o in node['options']]
    return out


def start(sid):
    sc = INDEX.get(sid)
    if not sc:
        return {'ok': False, 'error': '没有这个场景'}
    node = sc['nodes'][sc['start']]
    return {'ok': True, 'scene': {'id': sc['id'], 'title': sc['title'], 'brief': sc['brief'],
                                'img': sc.get('img', '')},
            'node': _pack(node, sc['start']), 'score': 0, 'full': FULL[sc['id']]}


def step(sid, node_id, choice, score=0):
    sc = INDEX.get(sid)
    if not sc:
        return {'ok': False, 'error': '没有这个场景'}
    node = sc['nodes'].get(node_id)
    if not node or node.get('ending'):
        return {'ok': False, 'error': '这一步已经结束'}
    try:
        opt = node['options'][int(choice)]
    except (ValueError, IndexError):
        return {'ok': False, 'error': '没有这个选项'}
    score = int(score) + int(opt.get('score', 0))
    nxt = sc['nodes'][opt['next']]
    return {'ok': True, 'node': _pack(nxt, opt['next']), 'score': score, 'full': FULL[sc['id']],
            'feedback': opt.get('feedback', '')}


def grade(score, full):
    if full <= 0:
        return '—'
    ratio = float(score) / full
    if ratio >= 0.85:
        return '稳'
    if ratio >= 0.5:
        return '勉强没踩坑'
    return '危险'


if __name__ == '__main__':
    print('场景数：', len(SCENARIOS))
    for s in listing():
        print(' -', s['id'], s['title'])
