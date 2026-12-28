# -*- coding: utf-8 -*-
"""启动入口：一个网页 + 一个定时器。

网页：输入一条可疑消息，当场看判定；另有一个“今日卡片”区块。
定时器：每天到了设定时间，自动生成卡片并推送到群机器人。

零第三方依赖，PyCharm 里直接右键运行本文件即可。
访问地址 http://127.0.0.1:8000
"""

import datetime
import json
import os
import socket
import subprocess
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

import dialog
import notify
import qa
from risk_engine import daily_card, verify

BASE = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(BASE, 'config.json')

DEFAULT_CONFIG = {
    'port': 8000,
    'push_hour': 7,
    'push_minute': 30,
    'webhook_url': '',
    'enable_schedule': True,
    'enable_desktop': True,
}

POPUP = os.path.join(BASE, 'popup.py')
LOG_FILE = os.path.join(BASE, 'app_runtime.log')
STREAK_FILE = os.path.join(BASE, 'streak.json')


def load_streak():
    if os.path.exists(STREAK_FILE):
        try:
            with open(STREAK_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
            if isinstance(data, dict):
                return data
        except Exception:
            pass
    return {'last': '', 'count': 0, 'total': 0}


def save_streak(data):
    try:
        with open(STREAK_FILE, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False)
    except Exception as exc:
        print('[连胜] 保存失败：%s' % exc, flush=True)


def streak_info():
    st = load_streak()
    today = datetime.date.today()
    yesterday = (today - datetime.timedelta(days=1)).isoformat()
    checked = st.get('last') == today.isoformat()
    count = int(st.get('count', 0))
    if st.get('last') not in (today.isoformat(), yesterday):
        count = 0
    return {'count': count, 'total': int(st.get('total', 0)), 'checked': checked}


def streak_check():
    """今天点过一次就记一次；断一天归零，跟多邻国一个逻辑。"""
    st = load_streak()
    today = datetime.date.today()
    today_s = today.isoformat()
    if st.get('last') == today_s:
        return {'ok': True, 'already': True, 'info': streak_info()}
    yesterday_s = (today - datetime.timedelta(days=1)).isoformat()
    if st.get('last') == yesterday_s:
        st['count'] = int(st.get('count', 0)) + 1
    else:
        st['count'] = 1
    st['last'] = today_s
    st['total'] = int(st.get('total', 0)) + 1
    save_streak(st)
    print('[连胜] %s 打卡，连续 %s 天' % (today_s, st['count']), flush=True)
    return {'ok': True, 'already': False, 'info': streak_info()}


class _Tee(object):
    """把控制台输出同时写进日志文件，开机自启没有黑窗口时也能查。"""

    def __init__(self, path):
        self.f = open(path, 'a', encoding='utf-8')

    def write(self, s):
        try:
            self.f.write(s)
            self.f.flush()
        except Exception:
            pass

    def flush(self):
        try:
            self.f.flush()
        except Exception:
            pass


def desktop_notify(text):
    """把卡片弹成桌面窗口。用独立进程，避免阻塞服务。"""
    if not CONFIG.get('enable_desktop', True) or os.environ.get('NO_DESKTOP'):
        return False
    try:
        fd, path = tempfile.mkstemp(suffix='.txt', prefix='riskcard_')
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            f.write(text)
        subprocess.Popen([sys.executable, POPUP, path])
        return True
    except Exception as exc:
        print('[弹窗] 失败：%s' % exc, flush=True)
        return False


def load_config():
    cfg = dict(DEFAULT_CONFIG)
    if os.path.exists(CONFIG_PATH):
        with open(CONFIG_PATH, 'r', encoding='utf-8') as f:
            cfg.update(json.load(f))
    # 云上从环境变量取，避免把 webhook 和 key 写进代码库
    if os.environ.get('FEISHU_WEBHOOK'):
        cfg['webhook_url'] = os.environ['FEISHU_WEBHOOK']
    if os.environ.get('PUSH_KEY'):
        cfg['push_key'] = os.environ['PUSH_KEY']
    return cfg


CONFIG = load_config()

PAGE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>校园风险提醒</title>
<meta name="theme-color" content="#1a6ae0">
<link rel="manifest" href="/manifest.webmanifest">
<link rel="icon" href="/icon-192.png">
<link rel="apple-touch-icon" href="/icon-180.png">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="default">
<meta name="apple-mobile-web-app-title" content="校园风险提醒">
<style>
  * { box-sizing: border-box; }
  body { margin:0; font-family:-apple-system,"Microsoft YaHei",sans-serif;
         background:linear-gradient(180deg,#e8f0ff 0,#f5f6f8 320px,#f5f6f8 100%);
         color:#1f2329; }
  .wrap { max-width:720px; margin:0 auto; padding:0 16px 44px; }
  .hero { display:flex; align-items:center; gap:14px; margin:0 -16px 18px; padding:24px 18px 22px;
          background:linear-gradient(135deg,#1440b8 0,#3370ff 58%,#63a2ff 100%); color:#fff; }
  .hero img { width:56px; height:56px; flex:none; object-fit:contain;
              filter:drop-shadow(0 3px 8px rgba(0,0,0,.22)); }
  .hero h1 { font-size:19px; margin:0 0 5px; color:#fff; letter-spacing:.3px; }
  .hero .sub { color:rgba(255,255,255,.84); margin:0; font-size:12.5px; line-height:1.5; }
  h1 { font-size:19px; margin:8px 0 4px; }
  .sub { color:#8a9099; font-size:13px; margin-bottom:16px; }
  .card { background:#fff; border-radius:14px; padding:16px 16px 18px; margin-bottom:14px;
          box-shadow:0 2px 10px rgba(24,60,140,.06), 0 1px 2px rgba(0,0,0,.03); }
  .card h2 { font-size:14px; margin:0 0 12px; color:#3370ff; letter-spacing:.2px; }
  textarea { width:100%; min-height:96px; padding:11px 12px; font-size:14px; line-height:1.6;
             border:1px solid #dde0e4; border-radius:10px; resize:vertical; background:#fbfcfe; }
  textarea:focus { outline:none; border-color:#3370ff; background:#fff; }
  button { margin-top:10px; padding:10px 20px; font-size:14px; border:0; border-radius:10px;
           background:#3370ff; color:#fff; cursor:pointer; box-shadow:0 2px 6px rgba(51,112,255,.24); }
  button:active { transform:translateY(1px); }
  button.ghost { background:#eef2f9; color:#3370ff; margin-left:8px; box-shadow:none; }
  .bubble { font-size:14px; line-height:1.75; white-space:pre-wrap; word-break:break-word; }
  .bubble.me { background:#3370ff; color:#fff; padding:10px 13px; border-radius:14px 14px 4px 14px;
               max-width:84%; margin:12px 0 10px auto; width:fit-content; }
  .bubble.them { background:#f2f5fa; padding:12px 14px; border-radius:14px 14px 14px 4px;
                 display:flex; gap:10px; align-items:flex-start; margin:0 0 6px; }
  .bubble.them img.mood { width:44px; height:44px; flex:none; object-fit:contain; }
  .bubble.them .txt { flex:1; }
  .verdict { font-size:22px; font-weight:700; margin:14px 0 8px; }
  .v-真 { color:#1a9c5b; } .v-存疑 { color:#d9822b; } .v-假 { color:#d93a3a; }
  ol { padding-left:20px; margin:6px 0; }
  li { font-size:14px; line-height:1.75; }
  .path { font-size:14px; background:#f2f6ff; border-radius:6px; padding:8px 10px; margin-top:10px; }
  pre { font-size:14px; line-height:1.85; margin:0; white-space:pre-wrap;
        font-family:inherit; }
  .tip { font-size:12px; color:#8a9099; margin-top:10px; }
  .say { background:#f2f5fa; border-radius:14px 14px 14px 4px; padding:11px 13px; font-size:15px;
         line-height:1.75; margin:16px 0 10px; }
  .say::before { content:'对方'; display:block; font-size:11px; color:#8a9099; margin-bottom:5px; }
  .endRow { display:flex; align-items:center; gap:10px; margin-top:10px; }
  .endRow img { width:46px; height:46px; flex:none; object-fit:contain; }
  .opt { display:block; width:100%; text-align:left; background:#fff; color:#1f2329;
         border:1px solid #e2e7ef; margin:8px 0; padding:11px 13px; font-size:14px;
         border-radius:10px; box-shadow:none; }
  .opt:hover { border-color:#3370ff; background:#f7faff; }
  .fb { font-size:13px; color:#8a9099; margin-top:8px; line-height:1.75; }
  #sceneList button { margin:6px 6px 0 0; }
  #sceneList { display:grid; grid-template-columns:1fr 1fr; gap:10px; margin-top:8px; }
  .scene { display:flex; align-items:center; gap:10px; padding:8px 10px 8px 8px; margin:0;
           background:#fff; border:1px solid #e6e9ee; border-radius:10px; text-align:left;
           color:#1f2329; font-size:13px; line-height:1.35; cursor:pointer; }
  .scene:hover { border-color:#3370ff; }
  .scene img { width:46px; height:46px; border-radius:8px; object-fit:cover; flex:none; }
  .dlgImg { width:100%; max-height:150px; object-fit:cover; border-radius:8px; margin-bottom:10px; }
  .who { display:flex; align-items:center; gap:10px; margin:0 0 10px; }
  .who img { width:40px; height:40px; border-radius:50%; object-fit:cover; flex:none; }
  .who b { display:block; font-size:14px; }
  .who span { display:block; font-size:12px; color:#8a9099; }
  @media (max-width:480px) { #sceneList { grid-template-columns:1fr; } }
  .streak { font-size:13px; color:#8a9099; margin:-6px 0 14px; }
  .streak b { color:#3370ff; font-size:20px; font-weight:700; margin:0 2px; }
</style>
</head>
<body>
<div class="wrap">
  <div class="hero">
    <img src="/img/mood_happy.png" alt="风险提醒">
    <div>
      <h1>校园网络风险提醒</h1>
      <div class="sub">每天自己来提醒你 · 可疑通知一粘就知真假</div>
    </div>
  </div>
  <div class="streak" id="streak">连胜加载中…</div>

  <div class="card">
    <h2>今日风险卡（每天自动推送）</h2>
    <pre id="card">加载中…</pre>
    <div class="tip" id="pushTip"></div>
  </div>

  <div class="card">
    <h2>验一条通知</h2>
    <textarea id="input" placeholder="例：校园卡状态异常，请在2小时内点击链接重新验证……"></textarea>
    <button onclick="check()">判断</button>
    <button class="ghost" onclick="fill()">试个样例</button>
    <div id="result"></div>
  </div>

  <div class="card">
    <h2>问一句</h2>
    <div class="who">
      <img src="/img/mascot.png" alt="风险提醒">
      <div><b>风险提醒</b><span>校园网络安全助手 · 在线</span></div>
    </div>
    <textarea id="q" style="min-height:56px" placeholder="例：验证码能发给别人吗"></textarea>
    <button onclick="ask()">问它</button>
    <button class="ghost" onclick="fillQ()">常问的问题</button>
    <div id="ans"></div>
  </div>

  <div class="card">
    <h2>情景演练（三步走完，看你稳不稳）</h2>
    <div class="tip">选一个场景，对方先开口，你只负责选怎么办。</div>
    <div id="sceneList"></div>
    <div id="dlg" style="display:none">
      <img class="dlgImg" id="dlgImg" src="" alt="">
      <div class="say" id="dlgSay"></div>
      <div id="dlgOpts"></div>
      <div id="dlgFb" class="fb"></div>
    </div>
  </div>
</div>

<script>
async function loadCard() {
  const r = await fetch('/api/card'); const d = await r.json();
  document.getElementById('card').textContent = d.card;
}
async function check() {
  const text = document.getElementById('input').value.trim();
  if (!text) return;
  const r = await fetch('/api/check', {method:'POST', headers:{'Content-Type':'application/json'},
                                       body: JSON.stringify({text})});
  const d = await r.json();
  if (!d.ok) { document.getElementById('result').innerHTML = '<p>' + d.error + '</p>'; return; }
  let html = '<div class="verdict v-' + d.verdict + '">' + d.verdict + '</div><ol>';
  for (const x of d.reasons) html += '<li>' + x + '</li>';
  html += '</ol><div class="path">核实路径：' + d.channel + '</div>';
  document.getElementById('result').innerHTML = html;
}
function fill() {
  document.getElementById('input').value =
    '校园卡状态异常，请在2小时内点击 http://xyk-verify.top 重新验证';
}
function esc(s) {
  return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
}
async function ask() {
  const q = document.getElementById('q').value.trim();
  if (!q) return;
  const box = document.getElementById('ans');
  box.innerHTML = '<div class="bubble me">' + esc(q) + '</div>'
    + '<div class="bubble them"><img class="mood" src="/img/mood_think.png" alt="">'
    + '<div class="txt">正在想…</div></div>';
  let d;
  try {
    const r = await fetch('/api/ask', {method:'POST', headers:{'Content-Type':'application/json'},
                                       body: JSON.stringify({q})});
    d = await r.json();
  } catch (e) {
    box.innerHTML = '<div class="bubble me">' + esc(q) + '</div>'
      + '<div class="bubble them"><img class="mood" src="/img/mood_shrug.png" alt="">'
      + '<div class="txt">网络没通，稍后再问一次</div></div>';
    return;
  }
  const mood = {warn:'mood_warn', happy:'mood_happy', shrug:'mood_shrug',
                think:'mood_think', ok:'mood_ok', idea:'mood_idea'}[d.mood || 'happy'] || 'mood_happy';
  let txt = '';
  if (!d.ok) txt = esc(d.error);
  else {
    if (d.source === 'llm') txt += '<div class="tip" style="margin:0 0 6px">规则库里没有这条，现场答的</div>';
    else if (d.matched) txt += '<div class="tip" style="margin:0 0 6px">对应：' + esc(d.matched) + '</div>';
    txt += esc(d.answer);
  }
  box.innerHTML = '<div class="bubble me">' + esc(q) + '</div>'
    + '<div class="bubble them"><img class="mood" src="/img/' + mood + '.png" alt="">'
    + '<div class="txt">' + txt + '</div></div>';
}
function fillQ() {
  document.getElementById('q').value = '验证码能发给别人吗';
}
const dl = {id:'', node:'', score:0, full:0};
async function loadScenes() {
  const r = await fetch('/api/dialog/list'); const d = await r.json();
  const box = document.getElementById('sceneList');
  box.innerHTML = '';
  d.scenes.forEach(s => {
    const b = document.createElement('button');
    b.className = 'scene';
    b.innerHTML = '<img src="/img/' + s.img + '" alt=""><span>' + s.title + '</span>';
    b.onclick = () => startScene(s.id);
    box.appendChild(b);
  });
}
async function startScene(id) {
  const r = await fetch('/api/dialog/start', {method:'POST',
    headers:{'Content-Type':'application/json'}, body: JSON.stringify({id: id})});
  const d = await r.json();
  if (!d.ok) return;
  dl.id = id; dl.node = d.node.id; dl.score = 0; dl.full = d.full;
  document.getElementById('dlg').style.display = 'block';
  const im = document.getElementById('dlgImg');
  if (d.scene.img) { im.src = '/img/' + d.scene.img; im.style.display = 'block'; }
  else { im.style.display = 'none'; }
  document.getElementById('dlgFb').textContent = d.scene.brief;
  drawNode(d.node);
}
function drawNode(n) {
  document.getElementById('dlgSay').textContent = n.say;
  const box = document.getElementById('dlgOpts');
  box.innerHTML = '';
  if (n.ending) {
    const good = dl.full > 0 && dl.score >= Math.ceil(dl.full * 0.75);
    const fb = document.getElementById('dlgFb');
    fb.innerHTML = '<div class="endRow"><img src="/img/' + (good ? 'mood_ok' : 'mood_shrug') + '.png" alt="">'
      + '<span>得分 ' + dl.score + ' / ' + dl.full + '　' + esc(n.tip) + '</span></div>';
    fb.className = 'fb';
    const again = document.createElement('button');
    again.className = 'ghost';
    again.textContent = '收起，换一个场景';
    again.onclick = () => { document.getElementById('dlg').style.display = 'none'; };
    box.appendChild(again);
    return;
  }
  n.options.forEach((o, i) => {
    const b = document.createElement('button');
    b.className = 'opt';
    b.textContent = (i + 1) + '. ' + o.text;
    b.onclick = () => choose(i);
    box.appendChild(b);
  });
}
async function choose(i) {
  const r = await fetch('/api/dialog/step', {method:'POST',
    headers:{'Content-Type':'application/json'},
    body: JSON.stringify({id: dl.id, node: dl.node, choice: i, score: dl.score})});
  const d = await r.json();
  if (!d.ok) return;
  dl.node = d.node.id; dl.score = d.score;
  if (d.feedback && !d.node.ending) document.getElementById('dlgFb').textContent = d.feedback;
  drawNode(d.node);
}
async function loadStreak() {
  const r = await fetch('/api/streak'); const d = await r.json();
  const box = document.getElementById('streak');
  box.innerHTML = '已连续 <b>' + d.info.count + '</b> 天看过提醒 · 累计 ' + d.info.total + ' 天';
  if (d.info.checked) {
    const s = document.createElement('span');
    s.style.marginLeft = '10px';
    s.textContent = '今天已打卡';
    box.appendChild(s);
  } else {
    const btn = document.createElement('button');
    btn.className = 'ghost';
    btn.style.marginLeft = '10px';
    btn.textContent = '今天看过了';
    btn.onclick = async () => {
      await fetch('/api/streak/check', {method:'POST',
        headers:{'Content-Type':'application/json'}, body:'{}'});
      loadStreak();
    };
    box.appendChild(btn);
  }
}
loadScenes();
loadStreak();
loadCard();
</script>
</body>
</html>
"""


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype='application/json; charset=utf-8'):
        data = body.encode('utf-8') if isinstance(body, str) else body
        self.send_response(code)
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _json(self, obj, code=200):
        self._send(code, json.dumps(obj, ensure_ascii=False))

    def _file(self, path):
        fpath = os.path.join(BASE, path)
        if not os.path.exists(fpath):
            self._json({'ok': False, 'error': 'not found'}, 404)
            return
        ext = os.path.splitext(fpath)[1].lower()
        ctype = {'.png': 'image/png', '.ico': 'image/x-icon',
                 '.webmanifest': 'application/manifest+json; charset=utf-8'}.get(ext, 'application/octet-stream')
        with open(fpath, 'rb') as f:
            self._send(200, f.read(), ctype)

    def do_GET(self):
        path = urlparse(self.path).path
        if path in ('/', '/index.html'):
            self._send(200, PAGE, 'text/html; charset=utf-8')
        elif path == '/manifest.webmanifest':
            self._file('manifest.webmanifest')
        elif path in ('/icon.ico', '/icon-180.png', '/icon-192.png', '/icon-512.png'):
            self._file(path.lstrip('/'))
        elif path.startswith('/img/'):
            self._file(os.path.join('img', os.path.basename(path)))
        elif path == '/api/card':
            self._json({'card': daily_card()})
        elif path == '/api/dialog/list':
            self._json({'ok': True, 'scenes': dialog.listing()})
        elif path == '/api/streak':
            self._json({'ok': True, 'info': streak_info()})
        elif path == '/api/push':
            key = parse_qs(urlparse(self.path).query).get('key', [''])[0]
            need = os.environ.get('PUSH_KEY') or CONFIG.get('push_key', '')
            if need and key != need:
                self._json({'ok': False, 'error': 'key 不对'}, 403)
                return
            card = daily_card()
            ok, msg = notify.send_text(CONFIG.get('webhook_url'), card)
            popped = desktop_notify(card)
            self._json({'ok': ok, 'msg': msg, 'desktop': popped})
        elif path == '/api/health':
            self._json({'ok': True, 'time': datetime.datetime.now().isoformat(timespec='seconds')})
        else:
            self._json({'ok': False, 'error': 'not found'}, 404)

    def do_POST(self):
        path = urlparse(self.path).path
        length = int(self.headers.get('Content-Length') or 0)
        raw = self.rfile.read(length).decode('utf-8') if length else '{}'
        try:
            payload = json.loads(raw or '{}')
        except json.JSONDecodeError:
            self._json({'ok': False, 'error': '请求格式不是 JSON'}, 400)
            return
        if path == '/api/check':
            self._json(verify(payload.get('text', '')))
        elif path == '/api/ask':
            self._json(qa.answer(payload.get('q', '')))
        elif path == '/api/dialog/start':
            self._json(dialog.start(payload.get('id', '')))
        elif path == '/api/dialog/step':
            self._json(dialog.step(payload.get('id', ''), payload.get('node', ''),
                                   payload.get('choice', 0), payload.get('score', 0)))
        elif path == '/api/streak/check':
            self._json(streak_check())
        else:
            self._json({'ok': False, 'error': 'not found'}, 404)

    def log_message(self, fmt, *args):
        pass  # 关掉逐条访问日志，控制台干净


def schedule_loop():
    """每天定时生成卡片并推送。首次启动会打印下次推送时间，便于确认。"""
    while True:
        now = datetime.datetime.now()
        target = now.replace(hour=int(CONFIG['push_hour']),
                            minute=int(CONFIG['push_minute']),
                            second=0, microsecond=0)
        if target <= now:
            target += datetime.timedelta(days=1)
        wait = (target - now).total_seconds()
        print('[定时] 下次推送：%s' % target.strftime('%Y-%m-%d %H:%M'), flush=True)
        while wait > 0:
            step = min(wait, 30)
            time.sleep(step)
            wait -= step
        card = daily_card()
        ok, msg = notify.send_text(CONFIG.get('webhook_url'), card)
        print('[定时] %s 推送结果：%s %s' % (datetime.datetime.now().strftime('%H:%M'), ok, msg), flush=True)
        desktop_notify(card)
        print('[定时] 已弹桌面窗口', flush=True)


def local_ips():
    """取本机在局域网里的 IPv4，用于手机访问。优先取默认路由那张网卡。"""
    ips = []
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            s.connect(('114.114.114.114', 80))
            ips.append(s.getsockname()[0])
        finally:
            s.close()
    except OSError:
        pass
    try:
        for ip in socket.gethostbyname_ex(socket.gethostname())[2]:
            ips.append(ip)
    except OSError:
        pass
    seen = []
    for ip in ips:
        if ip and not ip.startswith('127.') and not ip.startswith('169.254.') and ip not in seen:
            seen.append(ip)
    return seen


def main():
    port = int(os.environ.get('PORT') or CONFIG.get('port', 8000))
    try:
        sys.stdout = _Tee(LOG_FILE)
        sys.stderr = sys.stdout
        print('\n===== %s 启动 =====' % datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
    except Exception:
        pass
    if CONFIG.get('enable_schedule', True):
        threading.Thread(target=schedule_loop, daemon=True).start()
    server = ThreadingHTTPServer(('0.0.0.0', port), Handler)
    print('=' * 46)
    print('本机打开：http://127.0.0.1:%d' % port)
    ips = local_ips()
    if ips:
        for ip in ips:
            print('手机打开：http://%s:%d' % (ip, port))
        print('（手机需连同一个 Wi-Fi；打不开多半是被防火墙拦了）')
    else:
        print('没取到局域网地址，检查一下是否已连上 Wi-Fi')
    print('推送开关：%s；webhook：%s' % (
        CONFIG.get('enable_schedule'), CONFIG.get('webhook_url') or '未配置'))
    print('=' * 46)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print('\n已停止')


if __name__ == '__main__':
    main()
