#!/usr/bin/env python3
"""Build the bilingual Kīlauea feature from its editorial data.

Run from any directory. The report and media metadata remain the content source;
this builder owns only presentation. Images use shared relative paths; remote videos retain
official source links. QA screenshots and reports belong in work/.
"""
from pathlib import Path
from io import BytesIO
import base64
import html
import json
import re
from PIL import Image, ImageOps
import argparse

BASE = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description="Build the Chinese or English Kīlauea feature.")
parser.add_argument('--lang', choices=['zh', 'en'], default='zh')
LANG = parser.parse_args().lang
ASSET_PREFIX = '../assets/' if LANG == 'en' else 'assets/'
OUT = BASE / 'site' / ('en/index.html' if LANG == 'en' else 'index.html')
REPORT = json.loads((BASE / f'data/report.{LANG}.json').read_text(encoding='utf-8'))
FIELD_NOTES = json.loads((BASE / 'data/field-notes.en.json').read_text(encoding='utf-8')) if LANG == 'en' else None
MODERN = json.loads((BASE / 'data/video.json').read_text(encoding='utf-8'))
MEDIA = json.loads((BASE / f'data/media.{LANG}.json').read_text(encoding='utf-8'))
UI = json.loads((BASE / f'data/ui.{LANG}.json').read_text(encoding='utf-8'))
IMAGE_CACHE = {}

def tr(value):
    for original, translated in sorted(UI.items(), key=lambda pair: -len(pair[0])):
        value = value.replace(original, translated)
    return value

def localize_markup(value):
    """Translate static markup, keeping English JSON/JS out of HTML escaping."""
    for original, translated in sorted(UI.items(), key=lambda pair: -len(pair[0])):
        value = value.replace(original, translated if '<' in original else translated.replace('"', '&quot;'))
        value = value.replace(html.escape(original, quote=True), html.escape(translated, quote=True))
    return value


def e(value):
    return html.escape(str(value), quote=True)


def cited(value):
    text = e(value)
    return re.sub(r"\[(\d+)\]", lambda m: f'<a class="cite" href="#source-{m[1]}" aria-label="来源 {m[1]}">[{m[1]}]</a>', text)


def normalized_media():
    """Accept a dictionary or list so root can expand metadata independently."""
    items = MEDIA.get("images", MEDIA)
    if isinstance(items, list):
        return {i["id"]: i for i in items if "id" in i}
    if isinstance(items, dict):
        return items
    return {}


IMAGE_META = normalized_media()
MODERN_META = {x["id"]: x for x in MODERN["images"]}
FALLBACK = {
    "youngmap": dict(file="youngmap.png", caption="红色表示过去约1,000年喷出的熔岩。现代年轻地表覆盖着火山更早的历史。", credit="USGS / HVO · 公共领域", date="制作日期未标", url="https://www.usgs.gov/volcanoes/kilauea/science/geology-and-history-kilauea"),
    "footprints": dict(file="footprints.jpg", caption="火山灰中的足迹。足迹与1790年前后的活动有关；留下足迹的人，不能直接认定为当年遇难的战士。", credit="USGS / HVO · 公共领域", date="照片拍摄日期未标", url="https://www.usgs.gov/volcanoes/kilauea/science/geology-and-history-kilauea"),
    "iki": dict(file="iki.jpg", caption="Kīlauea Iki 的凝固熔岩湖底与新生植物。这里是1959年喷发留下的地貌；照片摄于2019年，具体日期证据有冲突。", credit="NPS Photo / J. Wei", date="2019年", url="https://www.nps.gov/havo/planyourvisit/hike_day_kilaueaiki.htm"),
    "lavastream": dict(file="lavastream.jpg", caption="2008年2月28日，Royal Gardens 一带的熔岩流穿过森林。Puʻu ʻŌʻō 的长期喷发，让熔岩反复进入低海拔地带。", credit="USGS / HVO · 公共领域", date="2008-02-28", url="https://www.usgs.gov/volcanoes/kilauea/science/puuoo-eruption-lasted-35-years"),
    "tube": dict(file="tube.jpg", caption="Nāhuku：熔岩凝固、流尽后留下的旧通道。橙色是人工照明，不是正在流动的熔岩。", credit="NPS Photo / D. Boyle", date="2008-05-20", url="https://www.nps.gov/havo/learn/nature/lava-tubes.htm"),
}
ALIASES = {"cover": "northvent-cover", "collapse2018": "then-now", "fountain": "northvent-cover"}


def photo_meta(key):
    raw = IMAGE_META.get(key)
    if not isinstance(raw, dict):
        raw = IMAGE_META.get(ALIASES.get(key, ""))
    if not isinstance(raw, dict):
        raw = MODERN_META.get(ALIASES.get(key, key))
    if not isinstance(raw, dict):
        raw = FALLBACK.get(key, {})
    item = dict(raw)
    path = item.get("path") or item.get("file") or item.get("filename") or item.get("local_path")
    if path:
        path = Path(path)
        if not path.is_absolute():
            candidate = BASE / path
            path = candidate if candidate.exists() else BASE / "assets" / path.name
    else:
        choices = list((BASE / "assets").glob(ALIASES.get(key, key) + ".*"))
        path = choices[0] if choices else None
    item["path"] = path
    item["caption"] = item.get("caption_zh") or item.get("caption") or item.get("description_zh") or ""
    item["url"] = item.get("page_url") or item.get("source_url") or item.get("url") or ""
    item["credit"] = item.get("credit_zh") or item.get("credit") or ""
    item["date"] = item.get("date") or item.get("photo_date") or "日期未标"
    return item


def img_data(path):
    if path not in IMAGE_CACHE:
        with Image.open(path) as image:
            IMAGE_CACHE[path] = (ASSET_PREFIX + path.name, image.size)
    return IMAGE_CACHE[path]


def photo(key, cls="", loading="lazy"):
    meta = photo_meta(key)
    path = meta.get("path")
    if not path or not path.exists():
        return ""
    data, size = img_data(path)
    caption = meta["caption"]
    credit = e(meta["credit"].replace("Public domain", "公共领域").replace("public domain", "公共领域"))
    if meta["url"]:
        credit = f'<a href="{e(meta["url"])}" target="_blank" rel="noopener noreferrer">{credit or "查看原始图像"} ↗</a>'
    return f'''<figure class="photo {e(cls)}">
      <img src="{data}" width="{size[0]}" height="{size[1]}" alt="{e(caption)}" loading="{loading}" decoding="async">
      <figcaption><span><b class="caption-date">{e(meta['date'])}</b> · {e(caption)}</span><span class="credit">{credit}</span></figcaption>
    </figure>'''


CSS = r"""
:root{--paper:#f3efe7;--ink:#25241f;--muted:#69695f;--line:#d5d1c7;--lava:#b84423;--sand:#dfd5bc;--night:#151715;--reading:720px}
*{box-sizing:border-box}html{scroll-behavior:smooth;scroll-padding-top:90px}body{margin:0;background:var(--paper);color:var(--ink);font-family:"PingFang SC","Hiragino Sans GB","Microsoft YaHei",sans-serif;-webkit-font-smoothing:antialiased}button,a{-webkit-tap-highlight-color:transparent}a{color:inherit}button{font:inherit}button,a,summary{touch-action:manipulation}button:focus-visible,a:focus-visible,summary:focus-visible{outline:3px solid var(--lava);outline-offset:5px}.skip{position:fixed;top:-60px;left:20px;z-index:100;background:var(--paper);padding:12px}.skip:focus{top:10px}.progress{position:fixed;top:0;left:0;height:3px;z-index:100;background:#d86439;width:0}
.topbar{height:68px;background:rgba(243,239,231,.96);border-bottom:1px solid var(--line);position:sticky;top:0;z-index:30;display:flex;align-items:center;justify-content:space-between;padding:0 max(28px,calc((100vw - 1280px)/2));gap:24px;backdrop-filter:blur(15px)}.brand{font-family:"Songti SC","Noto Serif CJK SC",serif;font-size:17px;text-decoration:none;letter-spacing:.07em}.brand em{font:italic 20px Georgia,serif;margin-right:14px;letter-spacing:0}.top-actions{display:flex;align-items:center;gap:28px;font-size:12px;letter-spacing:.05em}.top-actions>a{text-decoration:none}.toc{position:relative}.toc summary{cursor:pointer;list-style:none}.toc summary::-webkit-details-marker{display:none}.toc summary:after{content:"＋";padding-left:10px}.toc[open] summary:after{content:"−"}.toc-menu{position:absolute;right:0;top:33px;width:330px;max-height:78vh;overflow:auto;background:var(--paper);border:1px solid var(--line);padding:16px 20px;box-shadow:0 15px 45px #1112}.toc-menu a{display:block;text-decoration:none;padding:10px 0;font-size:13px;letter-spacing:0;border-bottom:1px solid var(--line)}.toc-menu a:last-child{border:0}.toc-menu b{font:12px Georgia,serif;color:var(--lava);margin-right:12px}
.hero{position:relative;min-height:780px;height:calc(100svh - 68px);max-height:1120px;background:#0b0d0d;color:#fbf5e9;isolation:isolate;overflow:hidden}.hero>img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;object-position:68% 66%;z-index:-3}.hero:after{content:"";position:absolute;inset:0;background:linear-gradient(90deg,rgba(8,12,11,.80),rgba(8,12,11,.26) 58%,rgba(8,12,11,.12)),linear-gradient(0deg,rgba(8,12,11,.78),transparent 30%);z-index:-2}.hero-inner{max-width:1280px;padding:88px 36px 110px;margin:auto;height:100%;display:flex;flex-direction:column;justify-content:center;align-items:flex-start}.eyebrow{font-size:11px;letter-spacing:.24em;font-weight:600}.hero .eyebrow{color:#f1d2ad;margin-bottom:28px}.hero h1{font:italic 126px/.95 Georgia,"Times New Roman",serif;font-weight:400;margin:0 0 31px;letter-spacing:-.055em}.hero h2{font:400 43px/1.4 "Songti SC","Noto Serif CJK SC",serif;max-width:550px;margin:0 0 27px;letter-spacing:.05em}.hero-deck{font-size:17px;line-height:1.95;max-width:435px;color:#ece0cc;margin:0}.hero-bottom{position:absolute;bottom:32px;left:max(36px,calc((100vw - 1208px)/2));right:max(36px,calc((100vw - 1208px)/2));display:flex;align-items:flex-end;justify-content:space-between;gap:20px;font-size:10px;line-height:1.75;color:#d9cdbd}.hero-bottom a{color:#e6d9c5;text-underline-offset:4px}.hero-scroll{font-size:12px;letter-spacing:.16em;text-decoration:none!important;white-space:nowrap}.hero-scroll span{display:block;font-size:25px;margin-top:5px}.opening{max-width:980px;margin:0 auto;padding:106px 48px 70px}.opening p{font:400 27px/1.9 "Songti SC","Noto Serif CJK SC",serif;margin:0}.opening p:first-letter{font:54px/1 Georgia,serif;color:var(--lava)}.meta-line{display:flex;gap:20px;flex-wrap:wrap;margin-top:34px;border-top:1px solid var(--line);padding-top:19px;color:var(--muted);font-size:11px;letter-spacing:.05em}.meta-line .pip{color:var(--lava)}
main{padding-bottom:80px}.chapter{max-width:1160px;margin:0 auto;padding:66px 28px 52px;border-top:1px solid var(--line);scroll-margin-top:98px}.chapter-head{display:grid;grid-template-columns:285px minmax(0,var(--reading));gap:76px;margin-bottom:29px}.chapter-label{color:var(--lava);font-size:11px;letter-spacing:.16em;padding-top:7px}.chapter-label b{font:italic 32px/1 Georgia,serif;margin-right:17px;color:var(--lava)}.chapter-head h2{font:400 34px/1.5 "Songti SC","Noto Serif CJK SC",serif;margin:0;letter-spacing:.02em}.chapter-content{display:grid;grid-template-columns:285px minmax(0,var(--reading));gap:76px;align-items:start}.body-copy{min-width:0}.body-copy p{font-size:18px;line-height:2.07;letter-spacing:.018em;margin:0 0 24px}.cite{font-family:Georgia,serif;font-size:11px;line-height:0;vertical-align:super;color:var(--lava);text-decoration:none;letter-spacing:0;white-space:nowrap;margin-left:2px}.cite:hover{text-decoration:underline}.margin-note{font:400 17px/1.95 "Songti SC","Noto Serif CJK SC",serif;color:var(--muted);border-top:1px solid var(--line);padding-top:23px;margin-top:4px;max-width:244px}.margin-note:before{content:"这一章的线索";display:block;font:10px/1.5 "PingFang SC",sans-serif;letter-spacing:.15em;color:var(--lava);margin-bottom:14px}.photo{margin:0}.photo img{display:block;width:100%;height:auto}.photo figcaption{display:flex;justify-content:space-between;gap:26px;font-size:11px;line-height:1.8;color:var(--muted);padding-top:13px}.photo figcaption>span:first-child{max-width:720px}.credit{flex-shrink:0;max-width:260px;font-size:10px}.credit a{text-decoration:underline;text-underline-offset:3px}.chapter-photo{margin:32px 0 42px}.chapter-photo img{max-height:620px;object-fit:cover}.chapter-photo.whole img{max-height:none;object-fit:contain}.side-photo{margin-top:34px}.side-photo img{max-width:244px;max-height:480px;object-fit:contain;background:#fff}.side-photo figcaption{display:block;font-size:10px}.side-photo .credit{display:block;margin-top:8px}.wide-photo{max-width:1280px;margin:30px auto 70px;padding:0 28px}.wide-photo img{max-height:780px;object-fit:cover}.wide-photo .caption-date{font-family:Georgia,serif}.timeline-strip{display:grid;grid-template-columns:repeat(5,1fr);gap:0;margin:10px 0 32px;background:#e9e4d9;border-bottom:1px solid var(--line)}.timeline-item{padding:23px 17px 19px;border-right:1px solid #cec8ba}.timeline-item:last-child{border:0}.timeline-item span{display:block;font:14px/1.4 Georgia,serif;color:var(--lava);margin-bottom:12px}.timeline-item b{font-weight:500;font-size:13px;line-height:1.7}.timeline-caption{font-size:11px;line-height:1.8;color:var(--muted);margin:0 0 30px}
.mechanism{margin:50px 0 34px;background:#1c211e;color:#efe8d8;padding:32px 32px 26px}.mechanism-head{display:flex;justify-content:space-between;align-items:center;gap:15px;border-bottom:1px solid #4c514a;padding-bottom:19px;margin-bottom:27px}.mechanism-head h3{font:400 24px/1.5 "Songti SC",serif;margin:0}.mechanism-head span{font-size:10px;letter-spacing:.06em;color:#c8c6b5}.step-buttons{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:9px}.step-buttons button{color:#d5d2c3;background:transparent;border:1px solid #62675e;cursor:pointer;padding:14px 7px;font-size:12px;line-height:1.6;text-align:left;transition:background .2s,border-color .2s,color .2s}.step-buttons button span{display:block;font:italic 19px/1.2 Georgia,serif;margin-bottom:6px;color:#cda276}.step-buttons button[aria-pressed="true"]{background:#c7552b;border-color:#dc774a;color:#fff6e6}.step-buttons button[aria-pressed="true"] span{color:#ffe0a7}.step-buttons button:focus-visible{outline:3px solid #e9ae71;outline-offset:3px}.cross-section{width:100%;height:auto;display:block;margin:15px 0 8px}.cross-section text{font-family:"PingFang SC",sans-serif;fill:#dedcc7}.ground,.magma,.collapse-block,.reservoir-outline,.path-glow,.support{transition:all .5s ease}.magma{transform-box:fill-box;transform-origin:50% 70%}.flow-channel,.vent-flow,.down-arrows,.feedback-pulse{opacity:0;transition:opacity .45s}.cross-section[data-step="1"] .flow-channel,.cross-section[data-step="1"] .vent-flow,.cross-section[data-step="2"] .flow-channel,.cross-section[data-step="2"] .vent-flow,.cross-section[data-step="3"] .flow-channel,.cross-section[data-step="3"] .vent-flow{opacity:1}.cross-section[data-step="2"] .magma,.cross-section[data-step="3"] .magma{transform:scaleY(.65)}.cross-section[data-step="2"] .collapse-block{transform:translateY(32px)}.cross-section[data-step="3"] .collapse-block{transform:translateY(43px)}.cross-section[data-step="2"] .down-arrows,.cross-section[data-step="3"] .down-arrows,.cross-section[data-step="3"] .feedback-pulse{opacity:1}.cross-section[data-step="2"] .support,.cross-section[data-step="3"] .support{opacity:.2}.cross-section[data-step="3"] .path-glow{stroke:#fff1c1;stroke-width:13}.step-description{min-height:121px;border-top:1px solid #4c514a;padding-top:18px}.step-description h4{font-size:17px;font-weight:500;margin:0 0 8px}.step-description p{font-size:14px;line-height:1.85;margin:0;color:#ded9c8}.diagram-note{font-size:10px;line-height:1.85;margin-top:21px;color:#b7bcaf}.diagram-note a{color:#e0b47a}.legend{display:flex;flex-wrap:wrap;gap:18px;font-size:10px;line-height:1.7;color:#bbc0b1}.legend i{display:inline-block;width:15px;height:7px;margin-right:7px;background:#d66b32}.legend .rock{background:#72796a}.legend .inferred{background:none;border-top:2px dashed #b5b69b}
.video-story{margin:40px 0 25px}.video-story h3{font:400 26px/1.5 "Songti SC",serif;margin:0 0 14px}.video-story video{width:100%;height:auto;display:block;background:#101310;aspect-ratio:16/9}.video-caption{font-size:12px;line-height:1.9;color:var(--muted);margin:13px 0 0}.video-caption a{text-underline-offset:4px}.short-film{display:grid;grid-template-columns:minmax(0,1fr) 280px;gap:32px;margin:40px 0 0;border-top:1px solid var(--line);padding-top:34px;align-items:start}.short-film iframe{border:0;max-width:100%;width:280px;height:498px;background:#181c19;display:block}.short-film h3{font:400 25px/1.5 "Songti SC",serif;margin:0 0 13px}.short-film p{font-size:14px;line-height:1.95;margin:0 0 14px}.short-film a{color:var(--lava);font-size:12px;line-height:1.9;text-underline-offset:4px}.video-fallback{font-size:11px!important;color:var(--muted);margin-top:16px!important}.epilogue{background:var(--night);color:#e6e4d5;padding:86px 28px;margin-top:25px}.epilogue-inner{max-width:930px;margin:auto}.epilogue .eyebrow{color:#d69466;margin-bottom:22px}.epilogue p{font:400 30px/1.8 "Songti SC",serif;margin:0;letter-spacing:.018em}.sources{max-width:1160px;margin:0 auto;padding:75px 28px 30px;scroll-margin-top:100px}.sources h2{font:400 29px/1.5 "Songti SC",serif;margin:0 0 25px}.sources-method{font-size:13px;line-height:1.9;color:var(--muted);max-width:850px;margin:0 0 20px}.sources-method a{color:var(--lava);text-underline-offset:4px}.number-notes{margin:24px 0 40px;border-top:1px solid var(--line);border-bottom:1px solid var(--line);padding:20px 0}.number-notes summary{cursor:pointer;font-size:13px}.number-notes li{font-size:12px;line-height:1.85;color:var(--muted);margin:9px 0;max-width:850px}.source-list{display:grid;grid-template-columns:1fr 1fr;gap:0 38px;list-style:none;padding:0;margin:0;counter-reset:sources}.source-list li{position:relative;border-top:1px solid var(--line);padding:18px 0 19px 33px;scroll-margin-top:100px;min-width:0}.source-number{position:absolute;left:0;top:20px;color:var(--lava);font:12px/1.4 Georgia,serif}.source-list a{font-size:12px;line-height:1.75;text-decoration:none;overflow-wrap:anywhere}.source-list a:hover{text-decoration:underline;text-underline-offset:4px}.source-list .source-meta{display:block;font-size:10px;line-height:1.8;color:var(--muted);margin-top:6px}.source-extra{display:inline-block;font-size:10px!important;color:var(--lava);margin-top:6px}.source-list li:target{background:#e9e0cf}.page-footer{max-width:1160px;margin:40px auto 0;padding:20px 28px 0;border-top:1px solid var(--line);display:flex;justify-content:space-between;gap:20px;color:var(--muted);font-size:10px;line-height:1.8}.page-footer a{text-underline-offset:4px}.backtop{text-decoration:none}
@media(min-width:1550px){.hero>img{object-position:center 62%}.hero h1{font-size:142px}.hero h2{font-size:47px}.hero-inner{padding-top:70px}.body-copy p{font-size:19px}}
@media(max-width:1120px){.chapter-head,.chapter-content{grid-template-columns:210px minmax(0,1fr);gap:42px}.chapter-head h2{font-size:31px}.margin-note{font-size:16px;max-width:200px}.chapter{padding:58px 38px 42px}.opening{padding:80px 60px 58px}.hero h1{font-size:110px}.hero h2{font-size:37px}.hero{min-height:720px}.source-list{gap:0 24px}.step-buttons button{font-size:11px}.mechanism{padding:26px 24px}}
@media(max-width:760px){html{scroll-padding-top:70px}.topbar{height:58px;padding:0 21px;gap:12px}.brand{font-size:12px;letter-spacing:.02em}.brand em{font-size:18px;margin-right:8px}.top-actions{gap:20px;font-size:11px}.top-actions>a{display:none}.toc-menu{right:-2px;width:min(330px,calc(100vw - 42px))}.hero{height:calc(100svh - 58px);min-height:690px;max-height:960px}.hero>img{object-position:61% 66%}.hero:after{background:linear-gradient(90deg,#080c0b99,#080c0b24),linear-gradient(0deg,#080c0bee,transparent 40%),linear-gradient(180deg,#080c0b55,transparent 35%)}.hero-inner{padding:56px 26px 100px;justify-content:flex-start}.hero .eyebrow{font-size:10px;margin-bottom:28px}.hero h1{font-size:clamp(68px,16.5vw,112px);margin-bottom:26px}.hero h2{font-size:30px;line-height:1.6;max-width:290px;margin-bottom:20px}.hero-deck{font-size:14px;line-height:1.95;max-width:305px}.hero-bottom{left:26px;right:26px;bottom:23px;gap:18px;font-size:9px}.hero-bottom>div{max-width:270px}.hero-scroll{font-size:10px}.opening{padding:58px 25px 48px}.opening p{font-size:22px;line-height:1.95}.opening p:first-letter{font-size:38px}.meta-line{font-size:10px;gap:12px;margin-top:26px}.chapter{padding:42px 25px 38px}.chapter-head{display:block;margin-bottom:25px}.chapter-label{font-size:10px;padding:0;margin-bottom:17px;letter-spacing:.12em}.chapter-label b{font-size:25px;margin-right:14px}.chapter-head h2{font-size:28px;line-height:1.5}.chapter-content{display:flex;flex-direction:column;gap:0}.body-copy{width:100%}.body-copy p{font-size:17px;line-height:2.05;letter-spacing:.01em;margin-bottom:23px}.chapter-aside{order:2;width:100%;margin-top:3px}.margin-note{font-size:17px;max-width:none;margin-top:8px;padding-top:21px}.margin-note:before{margin-bottom:8px}.side-photo{margin-top:24px}.side-photo img{max-width:330px;max-height:380px;margin:0 auto;background:#fff}.side-photo figcaption{max-width:330px;margin:0 auto}.chapter-photo{margin:27px -25px 31px}.chapter-photo figcaption{padding:12px 25px 0}.photo figcaption{display:block;font-size:10px;line-height:1.85}.photo .credit{display:block;max-width:none;margin-top:6px}.chapter-photo img{max-height:none}.wide-photo{padding:0;margin:15px 0 50px}.wide-photo figcaption{padding:12px 25px 0}.timeline-strip{grid-template-columns:1fr 1fr}.timeline-item{border-bottom:1px solid #cec8ba;padding:19px 17px}.timeline-item:nth-child(2n){border-right:0}.timeline-item:last-child{grid-column:1 / -1}.timeline-item span{font-size:13px;margin-bottom:7px}.timeline-item b{font-size:12px}.timeline-caption{font-size:10px}.mechanism{padding:24px 17px 20px;margin:34px -12px 27px}.mechanism-head{display:block;padding-bottom:17px;margin-bottom:20px}.mechanism-head h3{font-size:21px;margin-bottom:6px}.mechanism-head span{font-size:9px}.step-buttons{gap:6px}.step-buttons button{font-size:10px;line-height:1.65;padding:11px 8px;text-align:center}.step-buttons button span{font-size:17px;margin-bottom:5px}.cross-section{margin:18px 0 13px;min-height:194px}.step-description{min-height:164px;padding-top:17px}.step-description h4{font-size:16px;margin-bottom:10px}.step-description p{font-size:13px;line-height:1.95}.legend{gap:13px;font-size:9px}.diagram-note{font-size:10px;margin-top:16px}.video-story h3{font-size:23px}.video-caption{font-size:11px}.short-film{grid-template-columns:1fr;gap:22px;margin-top:30px;padding-top:25px}.short-film iframe{width:min(100%,315px);height:560px;margin:0 auto}.short-film h3{font-size:23px}.epilogue{padding:54px 25px}.epilogue p{font-size:24px;line-height:1.9}.sources{padding:49px 25px 20px}.sources h2{font-size:25px}.source-list{grid-template-columns:1fr}.source-list li{padding:17px 0 18px 28px}.source-list a{font-size:11px}.sources-method{font-size:12px}.page-footer{margin-top:20px;padding:20px 25px 0;font-size:9px}.number-notes ul{padding-left:18px}.number-notes li{font-size:11px}}
@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}*,*:before,*:after{transition:none!important;animation:none!important}}
@media print{html{scroll-behavior:auto}body{background:white}.topbar,.progress,.skip,.hero-scroll,.step-buttons,.short-film iframe{display:none}.hero{height:620px;min-height:0;print-color-adjust:exact;-webkit-print-color-adjust:exact}.opening{padding-top:45px}.chapter{break-inside:avoid-page}.chapter-head,.chapter-content{grid-template-columns:190px 1fr;gap:32px}.body-copy p{font-size:12pt;line-height:1.85}.chapter-head h2{font-size:24pt}.mechanism,.epilogue{print-color-adjust:exact;-webkit-print-color-adjust:exact}.photo{break-inside:avoid}.sources{font-size:10pt}.source-list{display:block}.source-list li{break-inside:avoid}.page-footer{margin-top:10px}.video-story video{height:160px}.hero h1{font-size:96px}.hero h2{font-size:36px}}
"""

# Small editorial refinements are kept here to make subsequent rebuilds stable.
CSS += r"""
:root{--lava:#a63a1e}.hero h2{text-wrap:balance}.caption-date{font-weight:500}
.step-buttons button[aria-pressed="true"]{background:#9c3d23;border-color:#cf754b}
.step-buttons button[aria-pressed="true"] span{color:#fff6e6}
.body-copy p.diagram-note{font-size:10px;line-height:1.85;margin:21px 0 0;color:#b7bcaf}
.body-copy p.timeline-caption{font-size:11px;line-height:1.8;margin:0 0 30px;color:var(--muted)}
.body-copy p.video-caption{font-size:12px;line-height:1.9;margin:13px 0 0;color:var(--muted)}
.source-list li:target .source-meta{color:#56594f}
.short-media{min-width:0}.short-film [hidden]{display:none!important}
.youtube-gateway{height:498px;width:280px;max-width:100%;background:#1c211e;color:#eee7d8;padding:27px 24px;display:flex;flex-direction:column;justify-content:space-between}
.youtube-gateway .gateway-author{font-size:11px;letter-spacing:.1em;color:#d7ae7d}.youtube-gateway .gateway-number{font:italic 118px/.95 Georgia,serif;color:#d87b47;margin-top:36px}
.youtube-gateway h4{font:400 25px/1.7 "Songti SC",serif;margin:20px 0 0}.youtube-gateway p{font-size:11px;line-height:1.85;color:#b8bdad;margin:18px 0 0}
.youtube-gateway a{font-size:12px;color:#f1c497;text-decoration:none;border-top:1px solid #59604f;padding-top:19px;display:block;line-height:1.8}
@media(max-width:760px){.youtube-gateway{width:min(100%,315px);height:500px;margin:0 auto}.youtube-gateway h4{font-size:27px}}
@media(max-width:760px){.cross-section text{font-size:27px}.body-copy p.diagram-note{margin-top:16px}.body-copy p.video-caption,.body-copy p.timeline-caption{font-size:11px}}
"""


SVG = r"""<svg class="cross-section" id="cross-section" data-step="0" viewBox="0 0 840 440" role="img" aria-labelledby="diagram-title diagram-desc">
<title id="diagram-title">2018年的蓄压与改道：概念剖面</title>
<desc id="diagram-desc">左侧为山顶与推断的地下储浆区，右侧为较低海拔的东裂谷出口。用四个步骤切换蓄压、侧翼出浆、山顶下沉与塌陷压力反馈。</desc>
<defs>
 <linearGradient id="rock-fill" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#5e6756"/><stop offset="1" stop-color="#303d32"/></linearGradient>
 <linearGradient id="magma-fill" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#f7ad4e"/><stop offset=".55" stop-color="#d15a2a"/><stop offset="1" stop-color="#ab3422"/></linearGradient>
 <marker id="arrow-orange" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0,0 L10,5 L0,10" fill="#f2b56f"/></marker>
 <marker id="arrow-ivory" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0,0 L10,5 L0,10" fill="#f6e8b6"/></marker>
</defs>
<path class="ground" d="M32 192 L104 166 L159 147 L174 137 L235 137 L292 167 L397 185 L500 222 L619 247 L807 267 L807 399 L32 399 Z" fill="url(#rock-fill)"/>
<path d="M34 247 Q159 227 266 245 T508 282 T807 329" fill="none" stroke="#899078" stroke-opacity=".2" stroke-width="2"/>
<path d="M33 295 Q184 271 324 300 T572 348 T807 375" fill="none" stroke="#899078" stroke-opacity=".2" stroke-width="2"/>
<path d="M137 215 L139 340 M274 219 L280 338" fill="none" stroke="#b5b69b" stroke-width="2" stroke-dasharray="7 8" opacity=".5"/>
<path class="reservoir-outline" d="M144 257 C160 235 206 232 235 243 C271 247 281 277 263 303 C242 331 193 340 158 317 C135 303 131 275 144 257 Z" fill="#36352b" stroke="#d9c890" stroke-width="2" stroke-dasharray="8 7"/>
<path class="magma" d="M145 263 C165 245 197 251 223 257 C249 257 266 280 255 300 C238 323 197 329 167 311 C145 299 132 278 145 263 Z" fill="url(#magma-fill)"/>
<path d="M198 255 Q206 218 205 161" stroke="#a9875e" stroke-width="13" fill="none" opacity=".55"/>
<path class="support" d="M175 242 L172 194 M231 244 L235 193" stroke="#dabc88" stroke-width="2" stroke-dasharray="4 6" opacity=".45"/>
<g class="collapse-block"><path d="M174 137 L235 137 L237 186 L227 199 L186 200 L173 188 Z" fill="#79836b" stroke="#d2ceb5" stroke-width="2"/><path d="M176 136 L189 142 L209 136 L231 142" fill="none" stroke="#eddfac" stroke-width="3"/><path d="M191 182 L219 182" stroke="#d07542" stroke-width="4"/></g>
<path d="M254 290 Q321 277 398 279 Q482 281 554 290 L660 304 Q701 306 708 267" fill="none" stroke="#aaa38a" stroke-width="17" opacity=".35"/>
<g class="flow-channel"><path class="path-glow" d="M254 290 Q321 277 398 279 Q482 281 554 290 L660 304 Q701 306 708 267" fill="none" stroke="#e27a3c" stroke-width="10"/><path d="M330 281 L374 281 M464 284 L506 288 M590 295 L633 301" fill="none" stroke="#f3c980" stroke-width="3" marker-end="url(#arrow-orange)"/></g>
<g class="vent-flow"><path d="M708 267 Q708 235 700 218 M711 266 Q724 230 731 224 M708 267 Q693 241 686 240" stroke="#e38d40" stroke-width="4" fill="none"/><path d="M708 267 Q749 270 799 277" stroke="#ed9f49" stroke-width="7" fill="none"/><circle cx="717" cy="214" r="3" fill="#f4c377"/><circle cx="693" cy="228" r="2" fill="#f4c377"/></g>
<g class="down-arrows"><path d="M176 87 L176 119" fill="none" stroke="#f6e8b6" stroke-width="4" marker-end="url(#arrow-ivory)"/><path d="M234 87 L234 119" fill="none" stroke="#f6e8b6" stroke-width="4" marker-end="url(#arrow-ivory)"/></g>
<g class="feedback-pulse"><path d="M280 279 Q331 264 386 263" fill="none" stroke="#f6e8b6" stroke-width="4" marker-end="url(#arrow-ivory)"/><path d="M395 264 Q444 263 490 274" fill="none" stroke="#f6e8b6" stroke-width="4" marker-end="url(#arrow-ivory)"/></g>
<path d="M203 421 L203 352" fill="none" stroke="#dfab75" stroke-width="3" stroke-dasharray="5 7" marker-end="url(#arrow-orange)"/>
<text x="190" y="61" text-anchor="middle" font-size="25">山顶</text>
<text x="659" y="178" text-anchor="middle" font-size="25">低海拔裂谷出口</text>
<text x="369" y="239" text-anchor="middle" font-size="23">相连的岩浆系统</text>
<text x="270" y="407" font-size="21" fill="#c7c3aa">深部供浆</text>
</svg>"""


STEP_DATA = [
    {"title": "01 · 蓄压：变化发生前的背景", "text": "新岩浆进入山顶与裂谷系统，监测记录到膨胀与高位熔岩湖。压力累积提供变化的背景，但不能单独解释全部触发因素。", "short": "蓄压"},
    {"title": "02 · 下东裂谷出口打开", "text": "岩浆沿东裂谷向低海拔推进；新的地表出口打开后，输送与喷发持续。橙色线表示概念联系，通道形状与连通情况仍由监测和研究推断。", "short": "裂谷出浆"},
    {"title": "03 · 排浆后，山顶失去部分支撑", "text": "浅部系统持续排浆，压力下降。上覆岩石随后反复下沉，山顶火口扩大。岩浆并未被完全抽空，山体下沉体积也不能直接等同于喷出量。", "short": "山顶下沉"},
    {"title": "04 · 塌陷又能推动远处出浆", "text": "下沉岩块对储浆系统施加压力脉冲，沿联系通道影响低海拔出口。HVO 观察到山顶塌陷后数小时，远处第8号喷口的熔岩流出速率增强。", "short": "压力反馈"},
]


def mechanism():
    buttons = "".join(f'<button type="button" data-step="{i}" aria-pressed="{str(i == 0).lower()}" aria-controls="step-description"><span>{i+1:02d}</span>{e(s["short"])}</button>' for i, s in enumerate(STEP_DATA))
    return f'''<section class="mechanism" aria-label="2018年喷发与塌陷的交互概念剖面">
    <div class="mechanism-head"><h3>2018：把四个过程连起来</h3><span>点选步骤 · 观察同一系统怎样变化</span></div>
    <div class="step-buttons" role="group" aria-label="选择过程阶段">{buttons}</div>
    {SVG}
    <div class="legend"><span><i></i>岩浆与压力联系</span><span><i class="rock"></i>围岩</span><span><i class="inferred"></i>推断的形状与边界</span></div>
    <div class="step-description" id="step-description" aria-live="polite" aria-atomic="true"><h4>{e(STEP_DATA[0]['title'])}</h4><p>{e(STEP_DATA[0]['text'])}</p></div>
    <p class="diagram-note">概念示意，非比例；储浆形状、位置和连接属于推断。切换步幅不表示真实时间、深度或熔岩量。2018年的出口、塌陷与反馈相互影响，并非每次喷发都会重复同一路径。依据 <a href="#source-16">USGS / HVO [16]</a> 与 <a href="#source-17">2020年级联过程研究 [17]</a>。</p>
    </section>'''


def timeline():
    eras = [("约前200年—公元1000年", "爆炸主导 · 深火口与火山碎屑"), ("约1000—1500年", "溢流主导 · 熔岩填高旧火口"), ("约1500—1800年", "爆炸主导 · 新生破火山口"), ("约1800年起", "总体以熔岩流为主"), ("2018年至今", "塌陷、填充与新的出口")]
    return '<div class="timeline-strip" role="group" aria-label="喷发风格的近似历史阶段">' + "".join(f'<div class="timeline-item"><span>{e(date)}</span><b>{e(label)}</b></div>' for date, label in eras) + '</div><p class="timeline-caption">界线为近似历史阶段，长度不按比例。阶段内部仍有不同类型的事件；这幅时间轴不能预测下一次转换。</p>'


def video_content():
    video = MODERN["videos"][0]
    remote = e(video["playback_url"])
    description_track = "WEBVTT\n\n00:00.000 --> 00:45.500\n2026年8月25日，第54幕熔岩喷泉。\n约9小时活动压缩为45秒；可观察流场扩展与喷泉停止。\n"
    track_url = "data:text/vtt;base64," + base64.b64encode(tr(description_track).encode("utf-8")).decode("ascii")
    return f'''<div class="video-story">
    <h3>看见一幕喷泉的开始与结束</h3>
    <video controls preload="metadata" playsinline aria-label="USGS第54幕熔岩喷泉缩时视频，约9小时压缩为45秒"><source src="{remote}" type="video/mp4"><track kind="captions" srclang="{LANG}" label="中文画面说明（非旁白转录）" src="{track_url}">浏览器无法内嵌播放，请打开下方官方视频链接。</video>
    <p class="video-caption">2026年8月25日第54幕：约9小时喷泉活动压缩为45秒。留意启喷、流场扩展和喷泉停止；45秒是视频时长。USGS B1cam · 公共领域。<a href="{e(video['page_url'])}" target="_blank" rel="noopener noreferrer">打开官方视频页 ↗</a></p>
    </div>'''


def youtube_content():
    return '''<div class="short-film"><div><h3>带着三个问题观看</h3><p>片中的高喷泉，讲的是既往哪一类活动？新裂缝出现时，熔岩是高高喷出，还是沿地面溢流？多个喷口怎样联系同一套岩浆系统？</p><p>约6—13秒出现既往喷泉的辅助剪辑；约26—54秒可留意喷口群与夜间熔岩流。时点为画面抽样的近似定位，每段素材的实际拍摄日期未全部标明。</p><a href="https://www.youtube.com/shorts/Cq606VkcqIA" target="_blank" rel="noopener noreferrer">在 YouTube 观看你提供的短片 ↗</a><p class="video-fallback">Astrum Earth · 上传于2026年10月2日 · 98秒。</p></div><div class="short-media"><div class="youtube-gateway"><div><div class="gateway-author">Astrum Earth · 原片观看入口</div><div class="gateway-number">06</div><h4>Kīlauea 的<br>六个新喷口</h4><p>98秒 · 2026年10月2日上传<br>主题：9月14—16日的山顶新出口</p></div><a href="https://www.youtube.com/shorts/Cq606VkcqIA" target="_blank" rel="noopener noreferrer">在 YouTube 观看原短片 ↗</a></div><iframe hidden data-src="https://www.youtube.com/embed/Cq606VkcqIA" title="Astrum Earth：Kīlauea六个新喷口，用户提供的98秒短片" loading="lazy" allow="accelerometer; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe></div></div>'''


KICKERS = {"times": "时间与地表", "hotspot": "岛链与深部供浆", "plumbing": "储浆系统与裂谷", "cycles": "约2,500年的变化", "1790": "灰层、足迹与记忆", "1959": "熔岩湖成为地貌", "puu": "1983—2018 · Puʻu ʻŌʻō", "2018": "系统重新组织", "feedback": "山顶与裂谷的双向联系", "water": "2019—2023 · Halemaʻumaʻu", "today": "2024—2026 · 幕式喷泉", "video": "观察你提供的短片", "field": "现场地貌阅读", "future": "已知与仍未知的变化"}


def chapter(section):
    sid = section["id"]
    image_key = section.get("image")
    paragraphs = section["paragraphs"]
    aside_photo = photo(image_key, "side-photo") if sid == "times" else ""
    before = photo(image_key, "chapter-photo" + (" whole" if sid in ("2018", "water") else "")) if image_key and sid != "times" else ""
    if sid == "today":
        before = photo("current-crater", "chapter-photo")
    body = []
    if sid == "cycles":
        body.append(timeline())
    if before:
        body.append(before)
    for i, paragraph in enumerate(paragraphs):
        body.append(f'<p>{cited(paragraph)}</p>')
        if sid == "2018" and i == len(paragraphs) - 1:
            body.append(mechanism())
    if sid == "today":
        body.append(video_content())
    if sid == "video":
        body.append(youtube_content())
    if sid == "field":
        live = 'HVO 当前活动通报' if LANG == 'zh' else 'Current HVO activity'
        park = '国家公园开放与公告' if LANG == 'zh' else 'Park alerts and conditions'
        body.append(f'<div class="field-links"><a href="https://www.usgs.gov/volcanoes/kilauea/volcano-updates" target="_blank" rel="noopener noreferrer">{live} ↗</a><a href="https://www.nps.gov/havo/planyourvisit/conditions.htm" target="_blank" rel="noopener noreferrer">{park} ↗</a></div>')
    return f'''<section class="chapter" id="chapter-{e(sid)}" aria-labelledby="heading-{e(sid)}">
    <header class="chapter-head"><div class="chapter-label"><b>{e(section['number'])}</b>{e(KICKERS.get(sid,''))}</div><h2 id="heading-{e(sid)}">{e(section['title'])}</h2></header>
    <div class="chapter-content"><aside class="chapter-aside"><div class="margin-note">{e(section['takeaway'])}</div>{aside_photo}</aside><div class="body-copy">{''.join(body)}</div></div></section>'''


def sources():
    source_items = []
    for item in article_sources():
        extras = item.get("extra", [])
        if isinstance(extras, str):
            extras = [extras]
        extra = " ".join(f'<a class="source-extra" href="{e(url)}" target="_blank" rel="noopener noreferrer">相关原始资料{(i+1) if len(extras)>1 else ""} ↗</a>' for i, url in enumerate(extras))
        if str(item["url"]).startswith("http"):
            title = f'<a href="{e(item["url"])}" target="_blank" rel="noopener noreferrer">{e(item["title"])} ↗</a>'
        else:
            title = f'<span>{e(item["title"])} · 来源链接待最终核验</span>'
        if item['id'] == 26:
            snapshot_url = '../sources/hvo-2026-10-03.html' if LANG == 'en' else 'sources/hvo-2026-10-03.html'
            label = '已核验的当日通报摘录 · 08:50 HST' if LANG == 'zh' else 'Preserved dated excerpts · 08:50 HST'
            extra += f'<a class="source-extra" href="{snapshot_url}">{label} ↗</a>'
        source_items.append(f'<li id="source-{item["id"]}"><span class="source-number">{item["id"]:02d}</span>{title}<span class="source-meta">{e(item["publisher"])} · {e(item["date"])}</span>{extra}</li>')
    numeric = "".join(f'<li>{e(x)}</li>' for x in REPORT.get("numeric_notes", []))
    method = e(REPORT.get("method", ""))
    method = method.replace(tr("Karpathy 的 LLM Wiki"), f'<a href="{e(REPORT.get("karpathy_url", ""))}" target="_blank" rel="noopener noreferrer">{tr("Karpathy 的 LLM Wiki")}</a>')
    return f'''<section class="sources" id="sources"><h2>资料、时间与解释边界</h2><p class="sources-method">{method}</p>
    <details class="number-notes"><summary>数字口径与图示说明</summary><ul>{numeric}</ul></details><ol class="source-list">{''.join(source_items)}</ol></section>'''


def article_sources():
    return REPORT['sources'] + (FIELD_NOTES['sources'] if FIELD_NOTES else [])


def field_paragraphs(paragraphs):
    return ''.join(f'<p>{cited(paragraph)}</p>' for paragraph in paragraphs)


def field_section(note, content):
    sid = e(note['id'])
    return f'''<section class="chapter field-note" id="{sid}" aria-labelledby="heading-{sid}">
    <header class="chapter-head"><div class="chapter-label">{e(note['label'])}</div><h2 id="heading-{sid}">{e(note['title'])}</h2></header>
    <div class="chapter-content">{content}</div></section>'''


def trip_photo(item):
    file = item['file']
    with Image.open(BASE / 'site' / 'assets' / 'trip' / file) as image:
        width, height = image.size
    return f'''<figure class="photo field-photo"><img src="{ASSET_PREFIX}trip/{e(file)}" width="{width}" height="{height}" alt="{e(item['alt'])}" loading="lazy" decoding="async">
    <figcaption>{e(item['caption'])}</figcaption></figure>'''


def trip_video(item):
    stem = item['file']
    path = ASSET_PREFIX + 'trip/' + e(stem)
    feature = item.get('id')
    classes = 'field-player field-feature' if feature else 'field-player'
    anchor = f' id="{e(feature)}"' if feature else ''
    preview = '' if feature else ' data-trip-preview'
    captions = f'<track kind="captions" srclang="en" label="English" src="{path}.vtt">'
    return f'''<figure class="{classes}"{anchor}>
    <video controls playsinline preload="none"{preview} width="{item['width']}" height="{item['height']}" poster="{path}-poster.jpg" aria-label="{e(item['title'])}"><source src="{path}.mp4" type="video/mp4">{captions}<a href="{path}.mp4">Open the video</a></video>
    <figcaption><strong>{e(item['title'])}</strong><span>{e(item['description'])}</span></figcaption></figure>'''


def render_field_notes():
    visit = FIELD_NOTES['visit']
    main_photo, *more_photos = map(trip_photo, visit['photos'])
    photos = '<div class="field-pair">' + ''.join(more_photos) + '</div>'
    clips = '<div class="field-clips" id="kilauea-clips">' + ''.join(map(trip_video, visit['videos'])) + '</div>'
    visit_body = field_paragraphs(visit['paragraphs'][:1]) + main_photo + photos + field_paragraphs(visit['paragraphs'][1:])

    route = FIELD_NOTES['route']
    stops = ''.join(f'<li><h3>{e(stop["place"])}</h3><p>{e(stop["detail"])}</p></li>' for stop in route['stops'])
    links = ''.join(f'<a href="{e(link["url"])}">{e(link["title"])} ↗</a>' for link in route['links'])
    route_body = field_paragraphs(route['paragraphs']) + f'<ol class="route-stops">{stops}</ol>'
    route_body += field_paragraphs([route['closing']]) + f'<div class="field-links">{links}</div>'

    maunakea = FIELD_NOTES['maunakea']
    film_body = f'<div class="body-copy field-copy">{field_paragraphs([maunakea["opening"]])}</div>'
    film_body += trip_video(maunakea['film'])
    film_body += f'<div class="body-copy field-copy"><h3>{e(maunakea["history_title"])}</h3>{field_paragraphs(maunakea["paragraphs"])}</div>'

    return (
        field_section(visit, f'<div class="body-copy field-copy">{visit_body}</div>' + clips),
        field_section(route, f'<div class="body-copy field-copy">{route_body}</div>') + field_section(maunakea, film_body),
    )


def field_text():
    visit, route, maunakea = (FIELD_NOTES[k] for k in ('visit', 'route', 'maunakea'))
    visit_parts = [visit['title'], '', *visit['paragraphs'], '']
    route_parts = [route['title'], '', *route['paragraphs'], '']
    route_parts.extend(stop['place'] + '\n' + stop['detail'] for stop in route['stops'])
    route_parts.extend(['', route['closing'], *[link['url'] for link in route['links']], ''])
    maunakea_parts = [maunakea['title'], '', maunakea['opening'], '', maunakea['film']['description'], '', maunakea['history_title'], '', '\n\n'.join(maunakea['paragraphs']), '']
    return visit_parts, route_parts + maunakea_parts


JS = r"""
const steps=STEP_JSON;
const buttons=[...document.querySelectorAll('.step-buttons button')];
const diagram=document.getElementById('cross-section');
const youtubeFrame=document.querySelector('.short-film iframe');
if(/^https?:$/.test(location.protocol)){document.querySelector('.youtube-gateway').hidden=true;youtubeFrame.hidden=false;youtubeFrame.src=youtubeFrame.dataset.src;}
function selectStep(index,focus=false){
 buttons.forEach((button,i)=>button.setAttribute('aria-pressed',String(i===index)));
 diagram.dataset.step=String(index);
 const crown=index<2?'L174 137 L235 137':index===2?'L174 169 L235 169':'L174 180 L235 180';
 diagram.querySelector('.ground').setAttribute('d','M32 192 L104 166 L159 147 '+crown+' L292 167 L397 185 L500 222 L619 247 L807 267 L807 399 L32 399 Z');
 document.querySelector('#step-description h4').textContent=steps[index].title;
 document.querySelector('#step-description p').textContent=steps[index].text;
 document.getElementById('diagram-title').textContent=steps[index].title+'：概念剖面';
 document.getElementById('diagram-desc').textContent=steps[index].text+' 这幅图非比例，储浆形状和连接为推断。';
 if(focus)buttons[index].focus();
}
buttons.forEach((button,index)=>{button.addEventListener('click',()=>selectStep(index));button.addEventListener('keydown',event=>{let next=index;if(event.key==='ArrowRight')next=(index+1)%4;else if(event.key==='ArrowLeft')next=(index+3)%4;else if(event.key==='Home')next=0;else if(event.key==='End')next=3;else return;event.preventDefault();selectStep(next,true)});});
const progress=document.querySelector('.progress');
function updateProgress(){const height=document.documentElement.scrollHeight-innerHeight;progress.style.width=(height>0?Math.min(100,scrollY/height*100):0)+'%'}
addEventListener('scroll',updateProgress,{passive:true});addEventListener('resize',updateProgress);updateProgress();
document.querySelectorAll('.toc-menu a').forEach(link=>link.addEventListener('click',()=>document.querySelector('.toc').open=false));
document.addEventListener('keydown',event=>{if(event.key==='Escape')document.querySelector('.toc').open=false;});
"""

TRIP_PREVIEW_JS = r"""
const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');
if ('IntersectionObserver' in window && !reducedMotion.matches) {
  const previewObserver = new IntersectionObserver(entries => {
    for (const entry of entries) {
      if (!entry.isIntersecting || entry.intersectionRatio < 0.5) continue;
      const video = entry.target;
      previewObserver.unobserve(video);
      if (reducedMotion.matches || !video.paused || video.currentTime > 0 || video.ended) continue;
      // Browsers allow viewport-triggered playback with audio muted.
      video.muted = true;
      video.play().catch(() => {});
    }
  }, {threshold: 0.5});
  document.querySelectorAll('[data-trip-preview]').forEach(video => previewObserver.observe(video));
}
"""


ENGLISH_CSS = r"""
html[lang=en] .brand{font-family:Georgia,serif;font-size:15px;letter-spacing:.01em}
html[lang=en] .hero h2{font-family:Georgia,serif;letter-spacing:-.018em;line-height:1.22;max-width:620px;font-size:46px}
html[lang=en] .hero-deck{font:17px/1.8 Georgia,serif;max-width:470px}
html[lang=en] .opening p{font-family:Georgia,serif;line-height:1.65;letter-spacing:0}
html[lang=en] .chapter-head h2{font-family:Georgia,serif;letter-spacing:-.01em;line-height:1.25}
html[lang=en] .body-copy>p{font-family:Georgia,serif;font-size:20px;line-height:1.75;letter-spacing:0}
html[lang=en] .body-copy>p.timeline-caption{font:12px/1.8 Arial,sans-serif;color:var(--muted)}
html[lang=en] .margin-note{font-family:Georgia,serif;line-height:1.65;letter-spacing:0}
html[lang=en] .margin-note:before{content:"THE THREAD TO FOLLOW"}
html[lang=en] .chapter-label{letter-spacing:.055em;line-height:1.75}
html[lang=en] .chapter-label b{display:block;margin-bottom:10px}
html[lang=en] .epilogue p{font-family:Georgia,serif;line-height:1.6;letter-spacing:0}
html[lang=en] .mechanism-head h3,html[lang=en] .video-story h3,html[lang=en] .short-film h3,html[lang=en] .sources h2{font-family:Georgia,serif;line-height:1.35}
html[lang=en] .step-description{min-height:153px}
html[lang=en] .cross-section text{font-family:Arial,sans-serif;font-size:20px}
.cross-section text{fill:#f0ecdb}.language-switch{display:flex;gap:6px;align-items:center;white-space:nowrap;font:12px/1.4 Arial,sans-serif;letter-spacing:0}
.language-switch a,.language-switch span{padding:5px 7px;text-decoration:none}
.language-switch [aria-current]{color:var(--lava);border-bottom:1px solid var(--lava)}
.field-links{display:flex;gap:20px;flex-wrap:wrap;border-top:1px solid var(--line);padding-top:20px;margin:28px 0;font-size:13px;line-height:1.9}.field-links a{text-underline-offset:4px}.timeline-strip{grid-template-columns:repeat(5,minmax(0,1fr))}@media(min-width:761px) and (max-width:1120px){.timeline-strip{grid-template-columns:repeat(2,minmax(0,1fr))}.timeline-item:last-child{grid-column:1 / -1}.timeline-item{border-bottom:1px solid #cec8ba}.timeline-item:nth-child(2n){border-right:0}}.publication{display:flex;gap:20px;flex-wrap:wrap;line-height:1.8}
.publication a{text-underline-offset:3px}
@media(max-width:760px){.timeline-strip{grid-template-columns:repeat(2,minmax(0,1fr))}.topbar{padding:0 16px}.top-actions{gap:13px}.brand-label{display:none}.language-switch{font-size:11px;gap:1px}.language-switch a,.language-switch span{padding:5px}.hero-bottom>div{max-width:245px}.hero-scroll{white-space:normal}.hero-bottom{align-items:flex-end}.hero .eyebrow{line-height:1.7;max-width:285px}.hero-inner{padding-top:49px}html[lang=en] .hero{min-height:820px}html[lang=en] .hero h2{font-size:34px;max-width:320px;line-height:1.2}html[lang=en] .hero-deck{font-size:16px;line-height:1.6;max-width:300px}html[lang=en] .body-copy>p{font-size:18px;line-height:1.8}html[lang=en] .opening p{font-size:23px;line-height:1.65}html[lang=en] .chapter-label b{display:inline}html[lang=en] .cross-section text{font-size:30px}html[lang=en] .step-description{min-height:221px}html[lang=en] .chapter-head h2{font-size:30px}html[lang=en] .mechanism-head h3{font-size:21px}html[lang=en] .step-buttons button{font-size:10px;min-height:78px}.publication{gap:10px}}
"""

FIELD_CSS = r"""
html[lang=en]{scroll-behavior:auto}
.hero-credit{margin:18px 0 0;max-width:34ch;color:#f5ebda;font:13px/1.55 Arial,sans-serif}
.hero-film-link{display:inline-block;margin-top:16px;color:#f5ebda;font:13px/1.55 Arial,sans-serif;text-underline-offset:4px}
.field-nav{display:flex;gap:10px 22px;flex-wrap:wrap;margin-top:22px;font:14px/1.5 Arial,sans-serif}
.field-nav a,.field-links a{text-underline-offset:4px}
.field-note .chapter-content{row-gap:28px}
.field-copy{grid-column:-2/-1}
.field-copy>p:last-child{margin-bottom:0}
.field-photo,.field-player{margin:0;min-width:0}
.field-photo figcaption{display:block;font-size:12px}
.field-pair,.field-clips{display:grid;gap:18px}
.field-pair{grid-template-columns:repeat(2,minmax(0,1fr));margin:22px 0 32px}
.field-clips{grid-column:1/-1;grid-template-columns:repeat(3,minmax(0,1fr));scroll-margin-top:20px}
.field-player video{display:block;width:100%;height:auto;aspect-ratio:16/9;background:#141918}
.field-player figcaption{margin-top:9px;color:var(--muted);font:12px/1.55 Arial,sans-serif}
.field-player figcaption strong{display:block;margin-bottom:3px;color:var(--ink);font-size:13px}
.field-feature{grid-column:1/-1;scroll-margin-top:20px}
.field-feature figcaption{font-size:13px}
.field-feature figcaption strong{font:22px/1.35 Georgia,serif}
.field-copy h3{font:400 28px/1.25 Georgia,serif;margin:0 0 18px}
.route-stops{list-style:none;padding:0;margin:22px 0 27px;border-top:1px solid var(--line)}
.route-stops li{padding:15px 0;border-bottom:1px solid var(--line)}
.route-stops h3{font:400 21px/1.25 Georgia,serif;margin:0 0 5px}
.route-stops p{font:15px/1.7 Arial,sans-serif;margin:0;letter-spacing:0}
@media(max-width:760px){
  .hero-credit{margin-top:16px;font-size:12px}
  .field-feature{margin:22px 0 28px}
  .field-clips{grid-template-columns:1fr;gap:24px;margin-top:26px}
  .field-pair{gap:12px}
  .field-player figcaption{font-size:12px}
}
@media print{.field-nav,.field-player video,.hero-film-link{display:none}.field-feature{margin:18px 0}.field-note{break-inside:auto}}
"""

def enhance(output, hero_data):
    base_url = 'https://tianjingsteve123.github.io/kilauea/'
    canonical = base_url + ('en/' if LANG == 'en' else '')
    switch_url = '../' if LANG == 'en' else 'en/'
    switch = ('<div class="language-switch" role="group" aria-label="Language"><a data-language-link href="../" lang="zh-CN" hreflang="zh-CN">中文</a><span aria-current="page">EN</span></div>' if LANG == 'en' else '<div class="language-switch" role="group" aria-label="语言"><span aria-current="page">中文</span><a data-language-link href="en/" lang="en" hreflang="en">EN</a></div>')
    output = output.replace('<nav class="top-actions"', switch + '<nav class="top-actions"', 1)
    # Wrap the secondary brand so the header stays useful on smaller phones.
    brand_label = 'Natural history · Hawaiʻi' if LANG == 'en' else '自然史 · 夏威夷'
    output = output.replace('</em>' + brand_label, '</em><span class="brand-label">' + brand_label + '</span>')
    output = output.replace('</style>', ENGLISH_CSS + '</style>', 1) if LANG == 'zh' else output
    metadata = f'<link rel="canonical" href="{canonical}"><link rel="alternate" hreflang="zh-CN" href="{base_url}"><link rel="alternate" hreflang="en" href="{base_url}en/"><link rel="alternate" hreflang="x-default" href="{base_url}"><meta property="og:type" content="article"><meta property="og:title" content="{e(REPORT["title"] + ": " + REPORT["subtitle"])}"><meta property="og:description" content="{e(REPORT["deck"])}"><meta property="og:url" content="{canonical}"><meta property="og:image" content="{base_url}assets/fountain.jpg"><meta property="og:locale" content="{"en_US" if LANG == "en" else "zh_CN"}"><meta name="twitter:card" content="summary_large_image"><meta name="author" content="tianjingsteve123"><meta name="theme-color" content="#151715"><link rel="icon" href="{ASSET_PREFIX}favicon.svg" type="image/svg+xml">'
    output = output.replace('</head>', metadata + '</head>', 1)
    schema = {'@context': 'https://schema.org', '@type': 'Article', 'headline': REPORT['title'] + ': ' + REPORT['subtitle'], 'description': REPORT['deck'], 'inLanguage': 'en' if LANG == 'en' else 'zh-CN', 'datePublished': '2026-10-03', 'dateModified': '2026-10-03', 'url': canonical, 'image': base_url + 'assets/fountain.jpg', 'author': {'@type': 'Person', 'name': 'tianjingsteve123', 'url': 'https://github.com/tianjingsteve123'}}
    if FIELD_NOTES:
        film = FIELD_NOTES['maunakea']['film']
        film_asset = base_url + 'assets/trip/' + film['file']
        schema['dateModified'] = FIELD_NOTES['updated']
        schema['video'] = {
            '@type': 'VideoObject', 'name': film['title'], 'description': film['description'],
            'thumbnailUrl': film_asset + '-poster.jpg', 'contentUrl': film_asset + '.mp4',
            'uploadDate': FIELD_NOTES['updated'], 'duration': film['duration'],
            'url': canonical + '#' + film['id'],
        }
    schema_tag = '<script type="application/ld+json">' + json.dumps(schema, ensure_ascii=False).replace('<', '\u003c') + '</script>'
    output = output.replace('</head>', schema_tag + '</head>', 1)
    download = '../kilauea.en.txt' if LANG == 'en' else 'kilauea.zh.txt'
    text_label = 'Download the article' if LANG == 'en' else '下载全文'
    publication = f'<div class="publication"><a href="https://github.com/tianjingsteve123/kilauea" target="_blank" rel="noopener noreferrer">tianjingsteve123 / GitHub ↗</a><a href="{download}" download>{text_label} ↓</a></div>'
    output = output.replace('<footer class="page-footer"><div>', '<footer class="page-footer"><div>' + publication, 1)
    preserve_hash = "document.querySelectorAll('[data-language-link]').forEach(a=>{a.href=a.getAttribute('href')+location.hash;});addEventListener('hashchange',()=>document.querySelectorAll('[data-language-link]').forEach(a=>{a.href='" + switch_url + "'+location.hash;}));"
    if FIELD_NOTES:
        english_only = [FIELD_NOTES[key]['id'] for key in ('visit', 'route', 'maunakea')]
        english_only.append('kilauea-clips')
        english_only.append(FIELD_NOTES['maunakea']['film']['id'])
        english_only.extend('source-' + str(source['id']) for source in FIELD_NOTES['sources'])
        preserve_hash = f'''const englishOnly = new Set({json.dumps(['#' + fragment for fragment in english_only])});
function syncLanguageLink() {{
  const fragment = englishOnly.has(location.hash) ? '' : location.hash;
  document.querySelectorAll('[data-language-link]').forEach(link => {{link.href = '../' + fragment;}});
}}
syncLanguageLink();
addEventListener('hashchange', syncLanguageLink);'''
    output = output.replace('</body>', '<script>' + preserve_hash + '</script></body>', 1)
    output = output.replace('第08章', '<a href="#chapter-2018">第08章</a>', 1) if LANG == 'zh' else output.replace('Chapter 08', '<a href="#chapter-2018">Chapter 08</a>', 1)
    text_parts = [REPORT['title'] + ': ' + REPORT['subtitle'], REPORT['deck']]
    if FIELD_NOTES:
        before_chapters, after_chapters = field_text()
        text_parts.append(FIELD_NOTES['credit'])
    text_parts.extend([REPORT['asof'], '', REPORT['intro'], ''])
    if FIELD_NOTES:
        text_parts.extend(before_chapters)
    for section in REPORT['sections']:
        text_parts.extend([section['number'] + ' ' + section['title'], '', '\n\n'.join(section['paragraphs']), ''])
    if FIELD_NOTES:
        text_parts.extend(after_chapters)
    text_parts.extend(['Sources' if LANG == 'en' else '资料与来源', ''])
    for source in article_sources():
        text_parts.extend([f'[{source["id"]}] {source["title"]} / {source["publisher"]} / {source["date"]}', source['url'], *source.get('extra', []), ''])
    text_parts.extend(['Research notes' if LANG == 'en' else '研究说明', REPORT['method'], REPORT.get('video_inspection', ''), *REPORT['numeric_notes']])
    (BASE / 'site' / f'kilauea.{LANG}.txt').write_text('\n'.join(text_parts), encoding='utf-8')
    return output


def build():
    hero = photo_meta("cover")
    hero_data, hero_size = img_data(hero["path"])
    toc = "".join(f'<a href="#chapter-{e(s["id"])}"><b>{e(s["number"])}</b>{e(s["title"])}</a>' for s in REPORT["sections"])
    intro = cited(REPORT["intro"])
    all_chapters = []
    opening_note = closing_notes = field_nav = hero_credit = ''
    if FIELD_NOTES:
        opening_note, closing_notes = render_field_notes()
        credit = e(FIELD_NOTES['credit'])
        film = FIELD_NOTES['maunakea']['film']
        hero_credit = f'<p class="hero-credit">{credit}</p><a class="hero-film-link" href="#{e(film["id"])}">Watch {e(film["title"])} ↓</a>'
        field_nav = '<nav class="field-nav" aria-label="Explore the article"><a href="#field-visit">Our Kīlauea visit</a><a href="#chapter-times">The volcano’s history</a><a href="#trip-route">Our itinerary</a></nav>'
        visit, route, maunakea = (FIELD_NOTES[key] for key in ('visit', 'route', 'maunakea'))
        toc = f'<a href="#{e(visit["id"])}">{e(visit["title"])}</a>' + toc
        toc += ''.join(f'<a href="#{e(note["id"])}">{e(note["title"])}</a>' for note in (route, maunakea))
    for section in REPORT["sections"]:
        all_chapters.append(chapter(section))
        if section["id"] == "feedback":
            all_chapters.append(photo("moon-cover", "wide-photo"))
    footer_statement = REPORT["sections"][-1]["takeaway"]
    script = tr(JS).replace("STEP_JSON", json.dumps(STEP_DATA, ensure_ascii=False))
    if FIELD_NOTES:
        script += TRIP_PREVIEW_JS
    output = f'''<!doctype html><html lang="{"en" if LANG == "en" else "zh-CN"}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="light"><title>Kīlauea · {e(REPORT['subtitle'])}</title><meta name="description" content="{e(REPORT['deck'])}"><style>{CSS}</style></head><body id="top">
    <a href="#reading" class="skip">跳至正文</a><div class="progress" aria-hidden="true"></div>
    <header class="topbar"><a class="brand" href="#top"><em>Kīlauea</em>自然史 · 夏威夷</a><nav class="top-actions" aria-label="阅读导航"><a href="#sources">资料与来源</a><details class="toc"><summary>章节目录</summary><div class="toc-menu">{toc}<a href="#sources"><b>注</b>资料、时间与解释边界</a></div></details></nav></header>
    <section class="hero" aria-labelledby="title"><img src="{hero_data}" alt="{e(hero['caption'])}" width="{hero_size[0]}" height="{hero_size[1]}" fetchpriority="high"><div class="hero-inner"><div class="eyebrow">夏威夷大岛 · 活火山的生命史</div><h1 id="title">{e(REPORT['title'])}</h1><h2>{e(REPORT['subtitle'])}</h2><p class="hero-deck">{e(REPORT['deck'])}</p>{hero_credit}</div><div class="hero-bottom"><div>封面：2026年7月28日，第52幕北喷口喷泉。<br><a href="{e(hero['url'])}" target="_blank" rel="noopener noreferrer">USGS / K. Mulliken · 公共领域 ↗</a><br>这是历史喷发图像，不代表当前现场状态。</div><a class="hero-scroll" href="#reading">开始阅读<span>↓</span></a></div></section>
    <main id="reading"><div class="opening"><p>{intro}</p><div class="meta-line"><span>{e(REPORT['asof'])}</span><span class="pip">●</span><span>{len(REPORT['sections'])}章 · 地质机制 / 历史变迁 / 地貌观察</span></div>{field_nav}</div>{opening_note}{''.join(all_chapters)}
    <section class="epilogue" aria-label="阅读收束"><div class="epilogue-inner"><div class="eyebrow">仍在生成的土地</div><p>{e(footer_statement)}</p></div></section>{closing_notes}{sources()}<footer class="page-footer"><div>科学资料以 USGS / HVO、NPS 与所列研究为依据。<br>内嵌图像可离线阅读；在线视频需要网络。</div><a class="backtop" href="#top">回到开头 ↑</a></footer></main><script>{script}</script></body></html>'''
    output = enhance(localize_markup(output), hero_data)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(output, encoding="utf-8")
    print(json.dumps({"output": str(OUT), "bytes": OUT.stat().st_size, "chapters": len(REPORT["sections"]), "sources": len(REPORT["sources"]), "images": len(IMAGE_CACHE)}, ensure_ascii=False))


KICKERS = {key: tr(value) for key, value in KICKERS.items()}
STEP_DATA = [{key: tr(value) for key, value in step.items()} for step in STEP_DATA]
SVG = tr(SVG)
if LANG == 'en':
    # Short SVG labels fit the same geography without changing its scientific meaning.
    SVG = SVG.replace('>Lower-elevation rift outlet<', '>Lower rift outlet<')
    CSS += ENGLISH_CSS + FIELD_CSS
build()
