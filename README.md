# Kīlauea · 一座不断重写自己的火山

**[阅读中文专题](https://tianjingsteve123.github.io/kilauea/) · [Read in English](https://tianjingsteve123.github.io/kilauea/en/)**

从海底诞生、熔岩铺地到山顶塌陷，读懂夏威夷大岛仍在生成的地貌。这篇双语特写把几十万年的建山史、数百年的喷发阶段和几小时的压力变化放在同一条叙事线上。

![Kīlauea 第52幕北喷口的熔岩喷射，2026年7月28日，USGS / K. Mulliken](site/assets/fountain.jpg)

*封面摄影：2026-07-28 · USGS / K. Mulliken · Public domain。历史影像不代表当前活动。*

## 阅读与探索

- 形成机制、原住民知识、历史喷发、2018年塌陷、水湖与熔岩湖的更替。
- 四步交互剖面，解释山顶降压、裂谷出浆和塌陷反馈。
- 带日期与署名的真实摄影、官方视频和逐项引用的原始资料。
- 完整中英文版本；切换语言时保留当前章节。
- 出发前可直接查看 HVO 当前通报与国家公园开放信息。

本文的活动快照截至 **2026-10-03 08:50 HST**。它是一篇有日期的研究特写；当日通报摘录保存在网站中，实时活动请查看官方更新。

## 内容与证据

科学资料主要来自 USGS / Hawaiian Volcano Observatory、美国国家公园管理局及所列研究论文的公开摘要。正文区分观测、计算、模型解释与未知因素。伴读短片的判断依据公开元数据、覆盖全时段的预览画面抽样与同期官方记录；未取得连续音轨或完整字幕。

中文将一般活动称为“熔岩喷发”，将 lava fountaining 具体说明为“高喷射型熔岩喷发”，以区别沿地面的熔岩溢流。这里的六个新喷口不代表六座新火山，也未被列为第55幕。

## 本地运行与维护

```sh
python3 -m pip install -r requirements.txt
python3 tools/build.py --lang zh
python3 tools/build.py --lang en
python3 tools/check.py
python3 -m http.server 8000 --directory site
```

打开 `http://localhost:8000/` 或 `http://localhost:8000/en/`。阅读不依赖前端框架；JavaScript负责交互剖面、阅读进度和语言切换。文字与照片可离线使用；远程视频需要网络。

`data/` 保存两种语言的正文、引用与媒体元数据，`tools/build.py` 生成页面，`site/` 是实际发布的静态网站。更新正文后应同步翻译、保留科学限定与来源编号，重新构建并检查。推送 `main` 后，GitHub Actions发布已检查的 `site/`。

[编辑原则](docs/editorial.md) · [图像署名与来源](docs/media.md) · [发布验证](docs/validation.md)

---

## English

**Kīlauea: A Volcano That Keeps Rewriting Itself** follows the volcano from its submarine beginnings to lava-built landscapes, shifting magma pathways and summit collapse. It connects geological time with changes that people can observe within a lifetime.

The English edition includes the original geological chapters and adds first-person field notes, an itinerary recap, and a Maunakea film and history. The Kīlauea activity snapshot ends at **October 3, 2026, 08:50 HST**. A preserved bulletin excerpt keeps that observation traceable as official updates change.

Primary evidence comes from USGS/HVO, the National Park Service and the listed research abstracts. Dates, calculations, observations and model interpretations remain distinct. Native Hawaiian knowledge is part of the landscape’s history. No field experience, quotations or scientific photographs have been invented.

To rebuild, use the commands above. The base article data live in `data/`, with the English trip material in `data/field-notes.en.json`. The builder produces the static pages in `site/`. The deployment workflow checks the published files before sending them to GitHub Pages.

Published by [tianjingsteve123](https://github.com/tianjingsteve123).
