# 每日午间 AI 小课堂

每天中午一期的 AI 进阶小课堂，发布在 GitHub Pages：https://battle-ooze.github.io/daily-ai-class/

- `lessons/LNN.md`：每期源文件（Markdown + front matter）
- `lessons/LNN.html`、`index.html`、`lessons.json`：由发布脚本生成的页面
- `curriculum.md`：进阶学习主线与进度
- `publish_gh_pages.py`：渲染并发布脚本

## 发布

```bash
# 新增或更新某一期
python3 publish_gh_pages.py lessons/L05.md
# 全量重建
python3 publish_gh_pages.py --rebuild --sync-curriculum
# 只本地渲染
python3 publish_gh_pages.py lessons/L05.md --no-publish
```

GitHub Pages 从 `main` 分支根目录发布。
