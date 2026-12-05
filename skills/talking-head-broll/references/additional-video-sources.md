# 再补 20 个视频来源：18 个检索源 + 2 个待验证入口

核查日期：2026-10-04。与原来的 26 个来源不重复。本轮新增 18 个有官方免费视频入口与使用依据的检索源，另保留 2 个尚未验证当前取用入口的线索；累计为 **44 个检索来源 + 2 个待验证入口**。其中一些只允许新闻、教育等用途，不能统一称为“无限制免费商用”。

本轮核查的是网站、官方说明和部分具体素材记录，没有注册账户、领取素材或逐一下载视频。以下入口用于人工／Codex 跨站发现；本来源收集轮没有新增自动接口；后续可靠性修复已为部分来源加入项目导入规则及本地文件导入，具体以 source_records.py 与 reliability-and-delivery.md 为准。

## 通用视频与补充素材

| # | 来源与入口 | 适合找什么 | 免费条件与依据 |
|---|---|---|---|
| 1 | [Adobe Stock 免费合集](https://stock.adobe.com/free) | 人物、工作、生活方式、商业场景；在免费合集里筛选视频 | 用免费 Adobe ID 领取标为免费的视频，适用 Enhanced License；排除试用领取和付费条目。[官方 FAQ](https://helpx.adobe.com/ca/stock/web/common-questions/faq.html) |
| 2 | [Pond5 Free Footage](https://www.pond5.com/free/footage) | 公路、交通、城市、自然及通用配画 | 免费合集可用于商业项目，须按条目提供作者署名；账户下领取。其 Public Domain Project 在平台条款下仅供 editorial 用途，不能混用两套规则。[官方说明](https://www.pond5.com/help/en/articles/10086064-where-can-i-find-free-footage-photos-and-music) |
| 3 | [Motion Array 免费 Stock Video](https://motionarray.com/stock-video/free/) | 免费区的视频片段、火焰、墨迹等；只筛 Stock Video | 免费账户可下载 Free 条目，可商用、不强制署名；排除 Editorial Only，核对账户和组织适用范围。不是全站免费。[商业使用说明](https://help.motionarray.com/hc/en-us/articles/8995511586717-Can-I-Use-Free-Assets-Commercially)；[下载说明](https://help.motionarray.com/hc/en-us/articles/8956920141597-How-To-Download-Free-Assets) |
| 4 | [CuteStockFootage](https://cutestockfootage.com/all-videos/) | 自然空镜、纹理、背景、视频特效 | 自有免费内容标为 CC BY 4.0，保留作者及许可署名、修改说明；不把外部广告当本站素材。[条款](https://cutestockfootage.com/terms-and-conditions/) |
| 5 | [Rawpixel 公共领域视频示例](https://www.rawpixel.com/video/17279430/video-public-domain-nature-landscape) | 农业、自然、历史和机构资料的整理入口 | 只选具体标注 Public Domain 且用途适用的视频；示例为 USDA 棉花收获，页面提供 MOV 规格。继续核对 Editorial 标签、原始记录与免费文件入口，不把全部 Rawpixel 内容视作免费。与 USDA 等原始来源去重。 |
| 6 | [Open Beelden / Open Images](https://www.openbeelden.nl/) | 荷兰历史、新闻资料、自然与文化影像 | 每条许可不同，有 CC BY-SA；须检查是否允许剪辑及成片能否履行相同方式共享要求。优先公共领域或 CC BY。[平台帮助](https://www.openbeelden.nl/help)；[贝壳自然视频记录](https://openbeelden.nl/media/745796/Schelpen.nl) |
| 7 | [ProductionCrate / FootageCrate](https://footagecrate.productioncrate.com/) | 烟雾、火焰、粒子、爆炸等合成视频元素 | 免费账户当前每天 5 次基础素材下载，只选无 PRO 星标内容，分辨率以免费档为准，可用于商业成片。[官方 FAQ](https://www.productioncrate.com/questions-answers.html)。这是特效补充，不当成真实事件现场。 |

## 专门的实拍、科研与历史资料

| # | 来源与入口 | 适合找什么 | 免费条件与依据 |
|---|---|---|---|
| 8 | [CDC B-roll](https://www.cdc.gov/media/b-roll/index.html) | 公共卫生实验室、设备、检验、疾控设施 | 官方 B-roll 为公共领域素材，建议署名 CDC；核对演员演示与实景的区别、真实地点及年份。[设施 B-roll 与下载](https://www.cdc.gov/media/media/b-roll/cdc-operations-and-facilities.html) |
| 9 | [NIH / NHGRI 实验室 B-roll](https://www.genome.gov/27555967/laboratory-broll-from-nhgri) | 提取 DNA、测序准备、研究人员、实验操作、CT 设备 | 专页明确这些政府制作片段可自由使用，建议署名 NHGRI；有 MP4 预览及 MXF 下载。多为历史资料，不能冒充当前现场。[NIEHS 园区素材](https://www.niehs.nih.gov/news/newsroom/photos)也归在这个来源，不另凑数量。 |
| 10 | [SAMHSA 988 B-roll](https://www.samhsa.gov/mental-health/988/newsroom/b-roll-videos) | 热线接听、手语服务、文字咨询、移动危机干预与急救 | 只选页面 **B-roll** 部分，官方标为公共领域，署名 Courtesy SAMHSA。同页成品宣传视频有禁止改动等不同条件，排除。页面本轮直接访问返回 403，核对依据为官方页面的搜索索引全文，未实测下载。 |
| 11 | [NIST 视频库](https://www.nist.gov/video-gallery) | 精密设备、加工、测量、工程与实验过程 | 政府自制、未另标版权的材料可复用，建议署名；逐片排除第三方材料。[版权规则](https://www.nist.gov/copyrights-disclaimers)；[时间胶囊制造 B-roll](https://www.nist.gov/video/b-roll-reel-a250-time-capsule-pt-01) |
| 12 | [USFA / FEMA 烟雾报警器 B-roll](https://www.usfa.fema.gov/gallery/smoke-alarms/b-roll/) | 报警器安装、更换电池、家庭消防、日常安全操作 | 官方提供 1080p MP4，适用于消防安全传播与教育材料；保留其真实演示语境。按页面用途范围使用，不扩展成整个 FEMA 网站任意商业用途均获授权。[素材库说明](https://www.usfa.fema.gov/gallery/) |
| 13 | [USDA 官方视频记录](https://www.flickr.com/photos/usdagov/51245168725/) | 农场、收获、养蜂、食品生产、农业劳动 | 示例明确是 2K VIDEO B-ROLL，署名 USDA/FPAC、Preston Keres，并标注 Public Domain；沿 USDA 官方账户查找视频，逐条核验。Flickr 是托管平台，不另算一个来源。 |
| 14 | [NARA 美国国家档案馆影片](https://www.archives.gov/research/motion-pictures) | 历史工业、交通、科技、社会生活与新闻档案 | 只选已数字化、免费可下载且条目权利允许复用的视频；非全部馆藏均属公共领域，不走收费复制订购。[下载与复制说明](https://www.archives.gov/research/motion-pictures/order)；[权限说明](https://www.archives.gov/research/motion-pictures/permissions) |
| 15 | [Rubin Observatory 视频与素材库](https://rubinobservatory.org/gallery) | 天文台建设、望远镜、相机、加工和星空 | 默认 CC BY 4.0，完整保留条目署名、说明修改，排除第三方例外；不暗示机构背书。[媒体规则](https://rubinobservatory.org/gallery/media-policy)；[原站视频目录](https://www.lsst.org/gallery/videos)含视频下载，但也有幻灯片和动画，选择时区分。 |

## 有用途限制的资讯画面

| # | 来源与入口 | 适合找什么 | 免费条件与依据 |
|---|---|---|---|
| 16 | [ESA 视频](https://www.esa.int/ESA_Multimedia/Keywords/Description/Creative_Commons/%28sortBy%29/view_count/%28result_type%29/videos_p) | 航天设施、发射、科研、地球观测 | 普通媒体条款允许教育、资讯及 editorial 使用，广告等用途另需授权；明确 CC 授权的子集按单条许可执行，CC BY-SA 不能忽略相同方式共享要求。区分实拍与模拟。[规则](https://www.esa.int/ESA_Multimedia/Terms_and_conditions_of_use_of_images_and_videos_available_on_the_esa_website) |
| 17 | [UNifeed 联合国视频](https://media.un.org/unifeed/en) | 国际会议、发展援助、人道救援、外交与公共事务 | 免费供新闻用途，需按片段列出的机构署名；不用于商业广告或素材转售。优先当前可下载报道包，老档案可能收费。[广播媒体使用说明](https://media.un.org/unifeed/en/information-for-broadcasters) |
| 18 | [NATO 官方多媒体](https://www.nato.int/en/multimedia) | 国际会议、演习、物流、设施和安全议题 | 可按官方规则免费用于客观资讯报道，署名 NATO；禁止广告、促销及转售。广播级下载可能需账户，不把军事机构或事件身份改写成别国现场。[内容使用规则](https://www.nato.int/en/about-us/official-texts-and-resources/use-of-nato-content-and-brand) |

## 另外 2 个待验证入口

| # | 来源 | 有价值的方向 | 本轮未完成的核验 |
|---|---|---|---|
| 19 | [CSIRO Science Image](https://www.csiro.au/en/about/policies/legal/copyright) | 澳大利亚农业、工业、环境与科学研究 | 官方明确该合集的图片和视频按 CC BY 开放，并链接 CommsHub 下载；本轮新下载入口被拦，未读到具体视频条目。只保留为线索，不宣称已可下载。不能把 Science Image 的开放规则套到整个 CSIRO 网站。 |
| 20 | [维也纳旅游局 Footage](https://footage.wien.info/) | 维也纳街景、地标、城市生活、HD/4K 城市实拍 | [官方 2021 年公告](https://b2b.wien.info/de/newsroom/corporate-news/corporate-news-archiv/archiv-2021-1-6/footage-datenbank-346156)说明可免费用于旅游相关的编辑报道，但本轮无法打开素材门户，当前账户、下载及许可需重新验证。旧公告不能证明今天能取用。 |

## 给口播检索的实际用法

- 人物、办公和日常生活：原有 Pexels / Mixkit / Coverr 不够，再查 Adobe 免费合集、Pond5 免费区；模板与特效不充当人物实拍。
- 科技、医疗研发、实验室：先查 NHGRI、CDC、NIST，再按科研主题查 Rubin、已有 CERN / ESO。保留机构、年份和画面性质。
- 农业、食品、生产：USDA 原始记录优先，Rawpixel 帮助发现；同一段收获视频被转存两次，只算一条候选。
- 国际事务：UNifeed、NATO、ESA 仅在许可和口播用途匹配时使用；广告、带货项目不默认采用仅新闻资讯许可的素材。
- 精确场景缺失时，按“同地域 → 同行业或动作 → 说明性的环境画面”扩展。例如德国机构找不到，可用来源确认的德国街头交代地域；维也纳街景不能当德国街景。

每条最终候选仍需保存：具体素材页、作者、地点／年份、视频而非图片的证明、适用许可与署名、免费取得的规格，以及“精确／相关替代／示意”关系。只有核查过文件和画面才标为已下载或已审片。

来源收集时未扩张 URL 白名单。后续修复已为核实过结构的来源加入手工记录入口；其余仍需验证具体视频详情页再加入。外站文件可在许可核验后经 import-media 导入，不因此扩张自动下载白名单。登录、用途受限或下载失败时保留原始状态，不写成 `free-commercial` 或 `ready_to_edit`。
