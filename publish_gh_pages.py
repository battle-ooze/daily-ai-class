#!/usr/bin/env python3
"""每日午间 AI 小课堂 · 渲染并发布到 GitHub Pages（battle-ooze/daily-ai-class，main 分支根目录）。

源文件：lessons/LNN.md（Markdown + 顶部 front matter），curriculum.md（学习主线，用于首页“后续进阶主线预告”）。
生成物：index.html、lessons/LNN.html、lessons.json、.nojekyll（提交到本仓库并 push 到 origin main）。

用法：
  # 1) 新增或更新某一期：把该期 Markdown 写入 lessons/LNN.md（或用 --lesson 指定任意路径），然后：
  python3 publish_gh_pages.py lessons/L05.md
  # 2) 根据 lessons/ 目录全量重新生成所有页面与首页（不改源文件）：
  python3 publish_gh_pages.py --rebuild
  # 3) 只在本地渲染，不 commit / push：
  python3 publish_gh_pages.py lessons/L05.md --no-publish
  # 4) 把 /workspace/ai-learning-curriculum.md 同步为 curriculum.md 后再重建：
  python3 publish_gh_pages.py --rebuild --sync-curriculum

lessons/LNN.md 格式：
  ---
  id: L05
  number: 5
  date: 2026-12-26
  label: 午间 AI 进阶小课堂 · 第 5 期      （可选，缺省自动生成）
  title: 桌面端 Agent 进程拓扑——……
  summary: 一句话摘要（首页列表展示）
  ---

  正文（Markdown 子集）：段落、**加粗**、行内代码、代码块、- 无序列表、1. 有序列表、
  ## 小标题、> 引用、[文字](https://链接)，以及行内公式 \\(O(N^2)\\)（会渲染成 O(N²)）。

成功发布后输出：
  LESSON_URL: https://battle-ooze.github.io/daily-ai-class/lessons/LNN.html
  HOME_URL: https://battle-ooze.github.io/daily-ai-class/
"""
import argparse, datetime, html, json, os, re, shutil, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LESSONS = HERE / "lessons"
CURRICULUM = HERE / "curriculum.md"
CURRICULUM_SRC = Path("/workspace/ai-learning-curriculum.md")
SITE_NAME = "每日午间 AI 小课堂"
OWNER = os.environ.get("GH_PAGES_OWNER", "battle-ooze")
REPO = os.environ.get("GH_PAGES_REPO", "daily-ai-class")
WEEKDAYS = "一二三四五六日"
INTRO = ("每天中午一期，每期讲透一个深水区知识点：聚焦 Agent 前端与桌面端架构、Agent 内部引擎、"
         "二方/三方 Agent 集成与 ADE 工具链、Browser Use、Computer Use 与 Personal Agent，"
         "侧重架构设计、协议细节、底层机制、踩坑与工程取舍。")

# ------------------------------------------------------------------ source parsing
def parse_lesson(path: Path) -> dict:
    src = path.read_text(encoding="utf-8").replace("\r\n", "\n")
    m = re.match(r"\s*---\n(.*?)\n---\n(.*)", src, re.S)
    if not m:
        raise SystemExit(f"{path}: 缺少 front matter（--- ... ---）")
    meta = {}
    for line in m.group(1).splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if ":" not in line:
            raise SystemExit(f"{path}: front matter 行无法解析: {line}")
        k, v = line.split(":", 1)
        meta[k.strip()] = v.strip().strip('"').strip("'")
    for k in ("id", "date", "title"):
        if not meta.get(k):
            raise SystemExit(f"{path}: front matter 缺少字段 {k}")
    if not re.fullmatch(r"L\d{2,3}", meta["id"]):
        raise SystemExit(f"{path}: id 应为 L01 这样的编号")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", meta["date"]):
        raise SystemExit(f"{path}: date 应为 YYYY-MM-DD")
    meta["number"] = int(meta.get("number") or int(meta["id"][1:]))
    meta["body"] = m.group(2).strip("\n")
    meta["path"] = path
    if not meta.get("summary"):
        meta["summary"] = plain(meta["body"].split("\n\n")[0])[:110]
    return meta

def load_all() -> list:
    out = []
    for p in sorted(LESSONS.glob("L*.md")):
        out.append(parse_lesson(p))
    ids = [x["id"] for x in out]
    if len(ids) != len(set(ids)):
        raise SystemExit("存在重复的课程编号: " + ", ".join(ids))
    return sorted(out, key=lambda x: x["number"])

def load_upcoming() -> list:
    """从 curriculum.md 读取尚未讲的主线条目（- [ ] LXX：...），按模块分组。"""
    if not CURRICULUM.exists():
        return []
    groups, cur = [], None
    for line in CURRICULUM.read_text(encoding="utf-8").splitlines():
        h = re.match(r"###\s+(.*)", line)
        if h:
            cur = {"module": h.group(1).strip(), "items": []}
            groups.append(cur)
            continue
        it = re.match(r"\s*-\s*\[ \]\s*(L\d+)\s*[：:]\s*(.*)", line)
        if it and cur is not None:
            cur["items"].append((it.group(1), it.group(2).strip()))
    return [g for g in groups if g["items"]]

# ------------------------------------------------------------------ markdown -> html
def _math(expr: str) -> str:
    e = expr.strip()
    e = re.sub(r"\\(?:text|mathrm|mathit)\{([^{}]*)\}", r"\1", e)
    e = re.sub(r"\^\{([^{}]*)\}", lambda m: "<sup>" + html.escape(m.group(1)) + "</sup>", e)
    e = re.sub(r"\^(\w)", lambda m: "<sup>" + html.escape(m.group(1)) + "</sup>", e)
    e = re.sub(r"_\{([^{}]*)\}", lambda m: "<sub>" + html.escape(m.group(1)) + "</sub>", e)
    e = re.sub(r"_(\w)", lambda m: "<sub>" + html.escape(m.group(1)) + "</sub>", e)
    parts = re.split(r"(<su[bp]>.*?</su[bp]>)", e)
    out = []
    for p in parts:
        if p.startswith("<su"):
            out.append(p)
        else:
            p = (p.replace(r"\times", "×").replace(r"\cdot", "·").replace(r"\log", "log")
                  .replace(r"\leq", "≤").replace(r"\geq", "≥").replace(r"\approx", "≈")
                  .replace(r"\,", " ").replace(r"\ ", " "))
            out.append(html.escape(p))
    return '<span class="math">' + "".join(out) + "</span>"

_TOKEN = re.compile(
    r"(?P<cb>`+)(?P<code>.*?)(?P=cb)"
    r"|\\\((?P<m1>.+?)\\\)"
    r"|\$(?P<m2>[^$\n]+?)\$"
    r"|\*\*(?P<b>.+?)\*\*"
    r"|\[(?P<lt>[^\]]+)\]\((?P<lu>https?://[^)\s]+)\)",
    re.S)

def inline(text: str) -> str:
    out, pos = [], 0
    for m in _TOKEN.finditer(text):
        out.append(html.escape(text[pos:m.start()]))
        if m.group("code") is not None:
            out.append("<code>" + html.escape(m.group("code").strip()) + "</code>")
        elif m.group("m1") is not None:
            out.append(_math(m.group("m1")))
        elif m.group("m2") is not None:
            out.append(_math(m.group("m2")))
        elif m.group("b") is not None:
            out.append("<strong>" + inline(m.group("b")) + "</strong>")
        else:
            out.append(f'<a href="{html.escape(m.group("lu"), quote=True)}" rel="noopener">{inline(m.group("lt"))}</a>')
        pos = m.end()
    out.append(html.escape(text[pos:]))
    return "".join(out)

def plain(md: str) -> str:
    t = re.sub(r"`+", "", md)
    t = re.sub(r"\*\*", "", t)
    t = re.sub(r"\\\((.+?)\\\)", r"\1", t)
    return re.sub(r"\s+", " ", t).strip()

def render_md(md: str) -> str:
    lines = md.split("\n")
    out, i = [], 0
    para = []

    def flush():
        if para:
            out.append("<p>" + "<br>".join(inline(x) for x in para) + "</p>")
            para.clear()

    while i < len(lines):
        line = lines[i]
        s = line.strip()
        if s.startswith("```"):
            flush()
            lang = s[3:].strip()
            buf = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                buf.append(lines[i]); i += 1
            cls = f' class="language-{html.escape(lang, quote=True)}"' if lang else ""
            out.append(f"<pre><code{cls}>" + html.escape("\n".join(buf)) + "</code></pre>")
            i += 1
            continue
        if not s:
            flush(); i += 1; continue
        h = re.match(r"(#{2,4})\s+(.*)", s)
        if h:
            flush()
            lvl = len(h.group(1))
            out.append(f"<h{lvl}>{inline(h.group(2))}</h{lvl}>")
            i += 1; continue
        if s.startswith(">"):
            flush()
            buf = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                buf.append(lines[i].strip()[1:].strip()); i += 1
            out.append("<blockquote>" + render_md("\n".join(buf)) + "</blockquote>")
            continue
        lm = re.match(r"\s*([-*]|\d+[.、)])\s+(.*)", line)
        if lm:
            flush()
            ordered = not lm.group(1) in ("-", "*")
            items = []
            while i < len(lines):
                m2 = re.match(r"\s*([-*]|\d+[.、)])\s+(.*)", lines[i])
                if m2 and ((not m2.group(1) in ("-", "*")) == ordered):
                    items.append([m2.group(2).strip()]); i += 1
                elif lines[i].strip() and lines[i].startswith((" ", "\t")) and items:
                    items[-1].append(lines[i].strip()); i += 1
                else:
                    break
            tag = "ol" if ordered else "ul"
            out.append(f"<{tag}>" + "".join("<li>" + "<br>".join(inline(x) for x in it) + "</li>" for it in items) + f"</{tag}>")
            continue
        para.append(s)
        i += 1
    flush()
    return "\n".join(out)


# ------------------------------------------------------------------ templates
CSS = """
:root{--bg:#fbfaf6;--fg:#1a1a1a;--muted:#555;--faint:#777;--rule:#c9c4b8;--subtle:#e3dfd5;--link:#1a1a1a;--code-bg:#f0ede4;--code-fg:#2b2b2b;--accent:#8a3b12;}
@media (prefers-color-scheme: dark){:root{--bg:#151515;--fg:#e8e6e1;--muted:#aaa;--faint:#8f8f8f;--rule:#3a3a3a;--subtle:#2a2a2a;--link:#e8e6e1;--code-bg:#242424;--code-fg:#e6e1d6;--accent:#e0a070;}}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--fg);font-family:"PingFang SC","Hiragino Sans GB","Microsoft YaHei","Noto Sans CJK SC",system-ui,sans-serif;line-height:1.8;font-size:16px}
.page{max-width:52rem;margin:0 auto;padding:1.25rem 1.1rem 3rem}
body.home .page{max-width:64rem}
.serif{font-family:"Songti SC","STSong","Noto Serif CJK SC","Source Han Serif SC","SimSun",serif}
.rule-double{border-top:1px solid var(--fg);border-bottom:1px solid var(--fg);height:5px}
.rule-thick{border-top:2px solid var(--fg)}
.rule-thin{border-top:1px solid var(--rule)}
.nameplate{font-size:clamp(1.9rem,6vw,3.4rem);font-weight:600;line-height:1.2;letter-spacing:.14em;text-align:center;padding:1.05rem .14em 0.85rem 0;margin:0}
.nameplate a{text-decoration:none;color:inherit}
.dateline{display:flex;flex-wrap:wrap;justify-content:space-between;gap:.4rem 1rem;font-size:.85rem;color:var(--muted);padding:.5rem 0}
.motto{font-size:.85rem;color:var(--faint);text-align:center;padding:.45rem 0;letter-spacing:.08em}
.intro{color:var(--muted);margin:1.1rem 0 0;text-align:justify}
.dept{font-size:1rem;font-weight:600;letter-spacing:.18em;text-align:center;margin:1.9rem 0 1rem;padding:.45rem 0;border-top:2px solid var(--fg);border-bottom:1px solid var(--rule)}
a{color:var(--link);text-decoration:underline;text-underline-offset:.15em;overflow-wrap:anywhere}
.archive{list-style:none;padding:0;margin:0}
.archive li{padding:.95rem 0;border-bottom:1px solid var(--subtle)}
.archive .meta{font-size:.85rem;color:var(--muted);display:flex;flex-wrap:wrap;gap:.2rem .6rem;align-items:center}
.archive .t{font-size:1.15rem;font-weight:600;line-height:1.5;margin:.2rem 0 .25rem}
.archive .t a{text-decoration:none}
.archive .t a:hover{text-decoration:underline}
.archive .s{color:var(--muted);font-size:.93rem}
.badge{display:inline-block;border:1px solid var(--rule);border-radius:3px;padding:0 .45em;font-size:.8rem;color:var(--muted);line-height:1.6}
.latest{border:1px solid var(--rule);padding:1rem 1.1rem;margin-top:.4rem}
.latest .k{font-size:.8rem;letter-spacing:.15em;color:var(--accent);font-weight:600}
.plan h3{font-size:1rem;margin:1.1rem 0 .4rem;letter-spacing:.04em}
.plan ul{margin:.2rem 0 .6rem;padding-left:1.3rem}
.plan li{margin:.25rem 0}
.plan .id{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-size:.88em;color:var(--muted);margin-right:.35em}
article.lesson{font-size:1.04rem}
.lesson h1.title{font-size:clamp(1.45rem,4.2vw,2.05rem);line-height:1.4;margin:1.4rem 0 .4rem;font-weight:600}
.lesson .lmeta{font-size:.88rem;color:var(--muted);margin-bottom:1.2rem;padding-bottom:.8rem;border-bottom:1px solid var(--subtle)}
.lesson p{margin:0 0 1rem;text-align:justify}
.lesson h2{font-size:1.25rem;margin:1.8rem 0 .7rem;padding-bottom:.3rem;border-bottom:1px solid var(--subtle)}
.lesson h3{font-size:1.1rem;margin:1.4rem 0 .6rem}
.lesson ul,.lesson ol{padding-left:1.5rem;margin:0 0 1rem}
.lesson li{margin:.45rem 0}
.lesson blockquote{margin:0 0 1rem;padding:.2rem 1rem;border-left:3px solid var(--rule);color:var(--muted)}
code{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,"Liberation Mono",monospace;font-size:.88em;background:var(--code-bg);color:var(--code-fg);padding:.08em .38em;border-radius:4px;overflow-wrap:anywhere}
pre{background:var(--code-bg);color:var(--code-fg);padding:.85rem 1rem;border-radius:6px;overflow-x:auto;line-height:1.55;margin:0 0 1rem;border:1px solid var(--subtle)}
pre code{background:none;padding:0;font-size:.86rem;overflow-wrap:normal;white-space:pre}
.math{font-family:"Times New Roman","STIX Two Math",serif;font-style:italic;white-space:nowrap}
.math sup,.math sub{font-style:normal;font-size:.75em}
.nav{display:grid;grid-template-columns:1fr auto 1fr;gap:.6rem;align-items:start;margin-top:2.2rem;padding-top:1rem;border-top:1px solid var(--rule);font-size:.92rem}
.nav .prev{text-align:left}.nav .next{text-align:right}.nav .home-link{text-align:center;white-space:nowrap}
.nav .lbl{display:block;font-size:.78rem;color:var(--faint)}
.nav a{text-decoration:none}
.nav a:hover{text-decoration:underline}
.foot{margin-top:2rem;display:flex;flex-wrap:wrap;justify-content:space-between;gap:.5rem 1rem;font-size:.85rem;color:var(--muted);border-top:1px solid var(--rule);padding-top:.75rem}
.foot a{color:var(--muted)}
@media (max-width:560px){body{font-size:15.5px}.page{padding:1rem .9rem 2.5rem}.nav{grid-template-columns:1fr 1fr}.nav .home-link{grid-column:1 / -1;grid-row:1;margin-bottom:.3rem}.lesson p{text-align:left}}
"""

def page(title: str, body: str, cls: str = "") -> str:
    return f"""<!DOCTYPE html>
<html lang="zh-Hans">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<style>{CSS}</style>
</head>
<body id="top" class="{cls}">
<div class="page">
{body}
</div>
</body>
</html>
"""

def cn_date(date: str) -> str:
    y, m, d = map(int, date.split("-"))
    return f"{y}年{m}月{d}日星期" + WEEKDAYS[datetime.date(y, m, d).weekday()]

def label_of(l: dict) -> str:
    return l.get("label") or f"午间 AI 小课堂 · 第 {l['number']} 期"

def masthead(sub_left: str, sub_mid: str, home_prefix: str) -> list:
    name = f'<a href="{home_prefix}">{SITE_NAME}</a>' if home_prefix else SITE_NAME
    return ['<header id="masthead">',
            '<div class="rule-double"></div>',
            f'<h1 class="nameplate serif">{name}</h1>',
            '<div class="rule-thick"></div>',
            f'<div class="dateline"><span>{html.escape(sub_left)}</span><span>{html.escape(sub_mid)}</span><span>北京时间（UTC+8）</span></div>',
            '<div class="rule-thin"></div>',
            '<div class="motto">每天中午，一个深水区知识点</div>',
            '<div class="rule-double"></div>',
            '</header>']

def render_lesson(l: dict, prev, nxt) -> str:
    h = masthead(label_of(l), cn_date(l["date"]), "../")
    h.append('<article class="lesson">')
    h.append(f'<h1 class="title serif">{inline(l["title"])}</h1>')
    h.append(f'<div class="lmeta"><span class="badge">{l["id"]}</span> 第 {l["number"]} 期 · {cn_date(l["date"])}</div>')
    h.append(render_md(l["body"]))
    h.append("</article>")
    def link(x, lbl, cls):
        if not x:
            return f'<div class="{cls}"></div>'
        return (f'<div class="{cls}"><a href="{x["id"]}.html"><span class="lbl">{lbl}</span>'
                f'{x["id"]} · {html.escape(plain(x["title"]))}</a></div>')
    h.append('<nav class="nav">' + link(prev, "← 上一期", "prev")
             + '<div class="home-link"><a href="../">返回目录</a></div>'
             + link(nxt, "下一期 →", "next") + "</nav>")
    h.append(f'<div class="foot"><span>{SITE_NAME}</span><a href="#top">回到顶部</a></div>')
    return page(f'{l["id"]} {plain(l["title"])}｜{SITE_NAME}', "\n".join(h))

def render_index(lessons: list, upcoming: list) -> str:
    newest_first = sorted(lessons, key=lambda x: x["number"], reverse=True)
    h = masthead(f"共 {len(lessons)} 期", "课程目录", "")
    h.append(f'<p class="intro">{html.escape(INTRO)}</p>')
    if newest_first:
        l = newest_first[0]
        h.append('<h2 class="dept">最新一期</h2>')
        h.append(f'<div class="latest"><div class="k">{html.escape(label_of(l))}</div>'
                 f'<div class="archive"><div class="t serif"><a href="lessons/{l["id"]}.html">{l["id"]} · {inline(l["title"])}</a></div>'
                 f'<div class="meta">{cn_date(l["date"])}</div>'
                 f'<div class="s">{html.escape(l["summary"])}</div></div></div>')
    h.append('<h2 class="dept">已发布课程</h2><ul class="archive">')
    for l in newest_first:
        h.append(f'<li><div class="meta"><span class="badge">第 {l["number"]} 期</span><span class="badge">{l["id"]}</span><span>{cn_date(l["date"])}</span></div>'
                 f'<div class="t serif"><a href="lessons/{l["id"]}.html">{inline(l["title"])}</a></div>'
                 f'<div class="s">{html.escape(l["summary"])}</div></li>')
    h.append("</ul>")
    if not lessons:
        h.append("<p>暂无已发布的课程。</p>")
    if upcoming:
        h.append('<h2 class="dept">后续进阶主线预告</h2><div class="plan">')
        for g in upcoming:
            h.append(f'<h3>{html.escape(g["module"])}</h3><ul>')
            for lid, text in g["items"]:
                h.append(f'<li><span class="id">{lid}</span>{inline(text)}</li>')
            h.append("</ul>")
        h.append("</div>")
    h.append(f'<div class="foot"><span>{SITE_NAME}</span><a href="#top">回到报头</a></div>')
    return page(f"{SITE_NAME} · 课程目录", "\n".join(h), "home")

# ------------------------------------------------------------------ build & publish
def build() -> list:
    lessons = load_all()
    LESSONS.mkdir(exist_ok=True)
    written = []
    for idx, l in enumerate(lessons):
        prev = lessons[idx - 1] if idx > 0 else None
        nxt = lessons[idx + 1] if idx + 1 < len(lessons) else None
        p = LESSONS / f'{l["id"]}.html'
        p.write_text(render_lesson(l, prev, nxt), encoding="utf-8")
        written.append(p)
    (HERE / "index.html").write_text(render_index(lessons, load_upcoming()), encoding="utf-8")
    manifest = [{"id": l["id"], "number": l["number"], "date": l["date"], "title": plain(l["title"]),
                 "summary": l["summary"], "path": f'lessons/{l["id"]}.html'}
                for l in sorted(lessons, key=lambda x: x["number"], reverse=True)]
    (HERE / "lessons.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (HERE / ".nojekyll").write_text("", encoding="utf-8")
    for p in written + [HERE / "index.html"]:
        print(f"rendered {p.relative_to(HERE)}")
    for p in written + [HERE / "index.html"]:
        t = p.read_text(encoding="utf-8")
        if re.search(r"\\\(|\\\)|\\\[", t):
            print(f"WARNING: {p.name} 中仍有未渲染的 LaTeX 定界符", file=sys.stderr)
    return lessons

def git(*args, check=True):
    r = subprocess.run(["git", "-C", str(HERE)] + list(args), capture_output=True, text=True)
    if check and r.returncode != 0:
        raise SystemExit(f"git {' '.join(args)} failed:\n{r.stderr.strip()}")
    return r

def publish(message: str):
    if not (HERE / ".git").exists():
        raise SystemExit(f"{HERE} 不是 git 仓库")
    git("add", "-A")
    if git("diff", "--cached", "--quiet", check=False).returncode == 0:
        print("no changes to commit")
    else:
        env_args = []
        if not git("config", "user.name", check=False).stdout.strip():
            env_args = ["-c", "user.name=daily-ai-class", "-c", "user.email=daily-ai-class@users.noreply.github.com"]
        git(*env_args, "commit", "-q", "-m", message)
        print("committed:", git("log", "-1", "--format=%h %s").stdout.strip())
    git("pull", "--rebase", "-q", "origin", "main", check=False)
    git("push", "-q", "origin", "main")
    print("pushed to origin/main")

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("lesson", nargs="?", help="某一期的 Markdown 源文件（lessons/LNN.md 或任意路径，会复制到 lessons/）")
    ap.add_argument("--lesson", dest="lesson_opt", help="同位置参数")
    ap.add_argument("--rebuild", action="store_true", help="根据 lessons/ 全量重新生成")
    ap.add_argument("--sync-curriculum", action="store_true", help="先用 /workspace/ai-learning-curriculum.md 覆盖 curriculum.md")
    ap.add_argument("--no-publish", action="store_true", help="只渲染，不 commit/push")
    ap.add_argument("-m", "--message", help="git commit 信息")
    a = ap.parse_args()

    if a.sync_curriculum and CURRICULUM_SRC.exists():
        shutil.copyfile(CURRICULUM_SRC, CURRICULUM)
        print(f"synced {CURRICULUM.name}")

    src = a.lesson or a.lesson_opt
    target = None
    if src:
        sp = Path(src).resolve()
        if not sp.exists():
            raise SystemExit(f"找不到文件: {src}")
        meta = parse_lesson(sp)
        target = LESSONS / f'{meta["id"]}.md'
        if sp != target.resolve():
            LESSONS.mkdir(exist_ok=True)
            shutil.copyfile(sp, target)
            print(f"saved {target.relative_to(HERE)}")
    elif not a.rebuild:
        ap.error("需要提供某一期的 Markdown 文件，或使用 --rebuild")

    lessons = build()
    msg = a.message or (f"publish {parse_lesson(target)['id']}" if target else "rebuild site")
    if not a.no_publish:
        publish(msg)

    base = f"https://{OWNER}.github.io/{REPO}/"
    if target:
        print(f"LESSON_URL: {base}lessons/{target.stem}.html")
    else:
        for l in lessons:
            print(f"LESSON_URL: {base}lessons/{l['id']}.html")
    print(f"HOME_URL: {base}")

if __name__ == "__main__":
    main()

