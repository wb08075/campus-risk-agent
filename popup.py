# -*- coding: utf-8 -*-
"""桌面弹窗：把卡片文字显示成一个置顶小窗口。

独立进程运行，由 app.py 到点拉起，所以不会卡住网页服务。
用法：python popup.py 卡片文本文件.txt
"""

import os
import sys
import tkinter as tk


def show(text, title='校园网络风险提醒'):
    root = tk.Tk()
    root.title(title)
    root.configure(bg='#ffffff')
    root.attributes('-topmost', True)

    w, h = 470, 310
    sw = root.winfo_screenwidth()
    sh = root.winfo_screenheight()
    root.geometry('%dx%d+%d+%d' % (w, h, (sw - w) // 2, int(sh * 0.26)))
    root.resizable(False, False)

    head = tk.Frame(root, bg='#d93a3a', height=54)
    head.pack(fill='x')
    tk.Label(head, text='  今日网络风险提醒', bg='#d93a3a', fg='#ffffff',
             font=('Microsoft YaHei', 15, 'bold')).pack(side='left', padx=12, pady=12)

    tk.Label(root, text=text, bg='#ffffff', fg='#1f2329', justify='left',
             anchor='nw', wraplength=w - 46,
             font=('Microsoft YaHei', 12)).pack(fill='both', expand=True, padx=23, pady=16)

    tk.Button(root, text='我知道了', command=root.destroy,
              font=('Microsoft YaHei', 11), bg='#3370ff', fg='#ffffff',
              relief='flat', padx=20, pady=6).pack(side='right', padx=23, pady=(0, 16))

    root.mainloop()


if __name__ == '__main__':
    content = ('今日风险：这是一条测试卡片\n'
               '识别点：能看到这个窗口，就说明桌面提醒已经生效\n'
               '正确做法：点右下角“我知道了”把它关掉')
    if len(sys.argv) > 1 and os.path.exists(sys.argv[1]):
        with open(sys.argv[1], 'r', encoding='utf-8') as f:
            content = f.read()
    show(content)
