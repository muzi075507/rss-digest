# rss-digest 信息差日报

每天自动抓取 RSSHub 订阅源，关键词过滤、去重，生成一份 Markdown 日报，并可通过 ntfy 推送到手机。零依赖 Python（仅标准库），由 GitHub Actions 定时运行。

## 它做什么

- 按 `feeds.json` 里的订阅源列表抓取（RSSHub 路由，自动在多个公共实例间切换）
- 按关键词过滤（留空 = 全部保留），每源限制条数
- 用 `data/seen.json` 记录已推送链接，只报新内容
- 日报写入 `data/digest-YYYY-MM-DD.md` 并提交回仓库
- 设置环境变量 `NTFY_TOPIC` 后，额外通过 [ntfy](https://ntfy.sh) 推送一条摘要到手机

默认订阅源：金十数据快讯、GitHub 热门、知乎热榜。

## 本地运行

```bash
python -m digest.run
python -m unittest discover tests
```

## 配置

编辑 `feeds.json`：

- `instances`：RSSHub 实例地址列表，按顺序尝试
- `feeds[].name`：日报里的栏目名
- `feeds[].path`：RSSHub 路由路径，在 [docs.rsshub.app](https://docs.rsshub.app) 查
- `feeds[].keywords`：关键词过滤，任一命中即保留；空数组 = 不过滤
- `feeds[].max_items`：每源最多条数

加一个源就是往 `feeds` 里加一项。

## 定时运行

`.github/workflows/daily.yml` 每天 08:00（北京时间）自动运行并提交日报。
ntfy 话题名放在仓库 Secrets 的 `NTFY_TOPIC` 里，不要写进代码——话题名相当于阅读密码。

## License

MIT
