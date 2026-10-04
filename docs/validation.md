# 发布验证 / Release verification

验收对象是 `site/` 中实际发布的中英文页面。检查结果不构成任何杂志、机构或无障碍标准的认证。

## 内容与证据

- 两个版本完整保留章节、正文段落和逐段来源编号。
- 中文润色前后核对了数字、单位、时间顺序、否定与科学限定；新增的“第08章”只是图示定位。
- 2018年两个体积口径、2020—2023年回填量和短片英制单位换算分别复核。
- 古代阶段的时间轴与 USGS 正文对齐；约前200年至公元1000年标为早期爆炸主导期。
- 六新喷口事件与旧高喷射画面分开；没有把没有高喷射改成没有喷发。
- 2026-10-03 08:50 HST 通报摘录与当日原始资料逐字核对，并提供历史摘录和当前通报的不同入口。

## 页面与交互

中英文分别在360、390、768、1440像素宽度运行。修复平板时间轴溢出后，所有宽度均未出现横向溢出；英文SVG文字边界处于图框内。手机、桌面封面与交互图另作目视检查。

四步剖面通过点击与左右键、Home、End实测，选中态、说明、图形阶段与焦点对应。章节目录能跳转并关闭；语言切换保留当前章节。所有正文图像成功解码，原始资料链接与通报摘录入口经过检查。

官方视频在实际浏览器中通过播放按钮启动，时长45.5秒，无媒体错误。正文按官方说明使用“45秒”，并明确它压缩了约9小时的活动。英文说明轨成功加载；该说明不是旁白转录。

axe 4.12.1对本网站导航和交互剖面检测到0项确定违规。SVG背景的颜色对比需要人工判断，已目视检查并提高文字对比。该结果只适用于检查范围，不代表第三方YouTube播放器或整站认证。

## 复建与公开边界

从独立复制的目录删除生成文件，再运行两个语言的构建与检查。生成的页面及文字全文与待发布版本逐字节一致。公开文件不依赖个人工作区绝对路径，未包含凭证。GitHub Actions在发布前再次检查实际静态文件。

## English

Both editions were checked for complete content, retained citation IDs, local assets and navigation. Desktop, tablet and phone layouts were exercised. The four-stage diagram, keyboard focus, contents menu, language switch and dated bulletin excerpts were tested in a real browser.

A separate-directory rebuild reproduced the generated files exactly. The official video played without a media error, and its English description track loaded. Automated accessibility checks covered the site header and interactive diagram; SVG contrast was also reviewed visually. These are scoped observations, not an external certification.
