# -*- coding: utf-8 -*-
VERSION = "1.9.14"
# msda.py —— FANZA METADATA INDEX (fanza.fastcdn.dpdns.org) 爬虫
# v1.9.14 详情页「磁力 / 115离线 两个源不出现、没法用它们播放」修复：
# ①磁链落盘：取到过一次就按番号存盘 7 天，之后进详情直接出 磁力+115离线，
#   不再每次现抓（站点磁力接口受 CF/POW 影响时好时坏）。
# ②空结果不再钉 30 分钟：1.9.13 把「取到空」也缓存了 30min，首点赶上异步队列
#   就会半小时内一直只有预览/在线；现在空结果只缓 120s，成功结果才 30min/落盘。
# ③取磁链不再乱重试：失败后 45s 冷却 + 失败原因入卡片；res_token 疑似过期时
#   force 刷新一次 work 换新 rt 再取，不再拿同一个过期 rt 连打 4 次。
# ④res_token 不再被列表覆盖清空（_vid_meta 合并写），meta 兜底路径也允许按番号反查 rt。
# ⑤播放源顺序改为 115离线 → 磁力 → 预览 → 在线（可用 ext.playOrder 改），
#   点进详情默认就走磁力/115，不再默认落在预览伪链上。
# ⑥后台预热：deadline 90s→180s，低配盒子前几条作品的磁链先抓，点进去即命中。
# v1.9.13 电视盒子「详情进不去 / 转圈断续 / 分类时好时坏」修复：
# ①详情一次齐全（核心）：列表/首页返回后立刻在后台按序预热前 N 条的 work + 磁链
#   （低配 8 条 / 标准 16 条，1–2 个工作线程、unbounded 不受前端预算约束），命中即秒开；
#   未命中时详情页把 work 与磁链两个请求**并行**发出（原为串行，20s 预算常被两次请求吃穿），
#   单请求超时收紧到 6–7s、详情路径不重复重试；磁链缓存 120s → 1800s，预览结果加缓存。
# ②详情不再「返回再进一次」：拿不到磁链时不再写「本次未取，请返回再进一次」，
#   改为本次内继续取（预算内）＋后台补抓，已拿到的预览/在线源照常可播，详情页永远能进。
# ③work 接口偶发失败时用列表 meta（番号/标题/封面/类别）兜底构详情，不再整页白屏/诊断卡。
# ④分类时好时坏：域名探测改 2 域名并发（省一半等待）＋结果落盘 30 分钟跨重启复用；
#   POW_REQUIRED 时若后台解题在跑，当前调用等它（≤6s）再用新令牌重试一次；
#   分类失败除进程内重试外，再回放磁盘 last-good（24h），不再整栏空白。
# ⑤预览探测：候选并发 HEAD/GET + 300s 结果缓存，点开不再逐个串行等 10s。
# msda.py —— FANZA METADATA INDEX (fanza.fastcdn.dpdns.org) 爬虫
# 参照 javdbui.py 结构：分类/筛选与网页端对齐；磁力 + 115 离线可播放。
# 网页板块：AV档案(/) / FC2档案(/fc2) / 无码档案(/uncensored) / 国产(/cn) / 欧美(/western) / 女优(/actresses) / 厂商(/makers) / 发售日历(/calendar)
# 列表页签：全部新作(ui/s/n) / 有磁链(ui/s/m) / 可播(ui/s/p) / 排行榜(ui/s/r)
# 数据 API：fanza-api.fastcdn.dpdns.org/v1/ui/*；播放解析：站点 /api/rv/v1/resolve
# 说明：Cloudflare 对普通 requests 直接 403；OK/Chaquopy 优先宿主原生 OkHttp，PC 优先 curl_cffi 指纹。
# v1.9.12 32 位盒子 + OK影视电视版专项：①WebView 挑战的老内核兼容——32 位电视盒子
# 常驻 Android 5.1/6.0 原厂 WebView（Chrome 39–44），没有 fetch 也没有 Promise，
# 原实现直接抛 ReferenceError 导致 CF 挑战永远失败（首页/分类转圈后空）；现按内核能力
# 自动降级到 XMLHttpRequest（异步 + 20s 超时 + 错误回传），fetch/Promise 可用时行为不变。
# ②HLS 分片短链保留扩展名（.ts/.m4s/.aac/.key/.vtt…），本机服务按后缀回正确
# Content-Type——部分电视版播放器按扩展名判容器，无后缀会被当成未知流直接黑屏/放弃；
# ③设备档位自适应：探测 64 位 ABI 与进程堆上限，32 位或 ≤256MB 堆自动降为封面 4 并发/
# 400px/20 条内存缓存（高档维持 6/480/32），防止电视盒子解码位图 OOM 出白图；
# ④诊断卡追加设备行（位数/堆/WebView 内核），电视版出问题时一眼定位环境。
# v1.9.11 32 位盒子“转圈后找不到数据”修复：给 Home/分类/详情/播放每次调用加硬预算（20/25/20/90s），
# _http_get 按剩余预算收敛单请求超时，预算不足直接快速失败并出诊断卡，不再让详情串行请求叠加超过
# 客户端超时；详情预算不足时跳过磁力补取（先出预览/在线，回退再进一次即补齐）；POW 现场解题改为
# 后台线程（_start_pow_bg）+ 落盘，本次快速返回 pow_in_progress，后台完成后下次进入直接命中。
# v1.9.10 恢复 1.9.2–1.9.6 已验证修复 + 设备端补齐（1.9.9 基于 1.9.1 重做，这些修复被丢失）：
# ①destroy 不再清 _PIC_SRV.spider，homeContent 入口重注册——重建后旧 /pic/ 短链不再 404 白海报；
# ②域名探测超时 8s→4s + 进程内 120s 复用，destroy→重建不再重复吃探测超时；
# ③首页推荐 120s 成功缓存 + last-good 600s + 模块级跨实例回放，429 时不再兜底 q、不重试；
# ④分类/作品详情/磁力专区详情首点失败单次重试（429 不重试），mb: 详情成功缓存 120s（有源才缓存）；
# ⑤_api_get/_site_get/_site_get_raw 429 不再切备用域名（IP 级限流换域无效，只会放大请求）；
# ⑥详情缺 res_token 时按番号反查补全：详情接口偶发失败不再出现「只有预览/在线、磁力与115全空」；
# ⑦fc_pow 按服务端 Max-Age 落盘 + 进程内复用：新人等需 POW 的入口首次解题实测 11–53s，半小时内免重解；
# ⑧CAPTCHA 拼图解码加 Android BitmapFactory 兜底：OK/Chaquopy 无 Pillow 时 428 仍可自动通过（实测 cap/b ok）。
# v1.9.9 磁力 res_token 回归修复：①_work_links 恢复 rt=work.res_token（网页 links(code,rt) 同源），缺则 403 RES_TOKEN_REQUIRED；②detailContent/_detail_work 与 playerContent ms115 分支调用点补传 res_token——1.9.7/1.9.8 丢参后 /v1/ui/res 必 403，磁力/115 源全空。
# v1.9.8 CAPTCHA 拼图自动通过（428 CAPTCHA_REQUIRED，诊断卡曾误报 pow_required）：①_http_get 428 识别 CAPTCHA_REQUIRED 走 _captcha_refresh——GET /v1/ui/cap/a → PIL 按 tile alpha 不透明区做边缘不连续打分求缺口 x（实测 tile_x 不是答案）→ POST /v1/ui/cap/b {id,x,y:tile_y,duration_ms:2500} → fc_hpass 并会话 Cookie 后重试；②失败诊断串 captcha_required:*（cap_a_*/solve_*/cap_b_*）；③POW 分支保留，同请求先 captcha 后 pow 各解一次；④登录 428 也先过拼图再重登；失败原因写 _auth_last_err，401 出 login_required:ACCOUNT_BLOCKED 等，403 封号单独标 account_blocked（封号冷却 600s）。
# v1.9.7 POW 主页修复（pow_required）：①恢复 alg=v2 memory-hard 解题 _pow_solve_v2（对齐 pow.worker），tick/b payload 补 alg/spec——1.9.1 纯 SHA256 对 v2 必 400；②解题带 exp 截止 + 失败重取挑战一次——挑战 TTL 120s，bits=12 实测解题可 ~120s，解完即过期 tick/b 400；③失败写 _pow_last_err，_http_get 428 返回附带分步标记。
# v1.9.1 欧美详情空白修复：①诊断卡补全 vod 字段（含 vod_play_from/vod_play_url 空串），客户端详情渲染不再因缺播放字段白屏；②_magnet_board_detail 空返回（非法 vid/空 data）强制写 diag error，保证出诊断卡而非空 list；③尺寸仍受上游限制（多数条目无 size_bytes），有数据时 v1.9.0 标签路径不变。
# v1.9.0 国产/欧美详情小标题尺寸与115命名对齐：mb: 详情 115 选集小标题前显 [3.42G] 尺寸（_size_tag，G 两位小数/M 整数），off id 命名 label 同用 3.42G 裸串与展示同源（无尺寸回退 _magnet_label）；_offline_episode_label 加 size_text 可选参数，默认自算路径不变，AV 磁力/115 标签与命名行为不变。
# v1.8.5 欧美/国产 115 串片与命名修复：①串片根因——mb: 详情 number 恒空 + _submit_offline_115 先搜网盘用弱 label（磁力N/纯尺寸）子串碰撞，把错误 pickcode 写进本 hash 缓存；现 number 须强身份（番号/编码式）才先搜网盘，弱 label 置空，_offline_finish 名字回退同样仅强身份生效，弱身份直走 hash 任务不再模糊写缓存。②命名对齐 AV——mb: 详情严格从标题提取 code（_extract_strict_code，无 base[:40] 弱回退）作 number 编入 off id，_offline_new_name 出 番号_标题_标签；提不出 code 仍为 ''。AV 路径 number 恒有番号，行为不变。
# v1.8.4 CF 会话跨重启：挑战成功的 cf_clearance + 挑战 UA 原子落盘 ~/.msda_wv_session，进程重启 init 读回后带会话直连 OkHttp，免冷启动 WebView 挑战（原先 self.cookie/_webview_ua 仅内存，每次重启首请求必 403 → 串行挑战 + 域名探测，慢盒子上首页超时）；webview 挑战成功与 auth 续期写盘，缺 cf_clearance 或 UA 不写，读失败静默走正常挑战。
# v1.8.3 闪退回退：撤销 v1.8.2 的 WebView 改挂 HandlerThread（电视非主线程建 WebView 会原生闪退，进首页前即崩）；回退 1.8.1 的 MainLooper 路径；进 WebView 前检测当前线程为主线程则 fail-fast 抛错（防 MainLooper post + 调用线程 done.wait 死锁），非主线程行为与 1.8.1 完全一致；保留封面/HLS 本机服务首启失败后 60s 冷却重试（不再永久钉死到进程重启）。
# v1.8.2（已撤销其 WebView 部分）曾尝试：①封面/HLS tried 永久钉死改 60s 冷却重试（保留）；②WebView 回调改挂 HandlerThread（实机进首页前闪退，v1.8.3 已回退）。
# v1.8.1 国产/欧美预览图 403 根因修复：ixdifg 图床对 Chrome WEB_UA + 无 TLS 指纹（requests/urllib/OkHttp）回 403 HTML，导致本机 /pic/ 短链取图 404 白图；_fetch_pic 主路径未拿到字节时改用 okhttp UA 直连重试一次（实测 okhttp UA 无需指纹可 200，dmm 等既有图床两 UA 均通，不影响其他分类）。
# v1.8.0 国产/欧美磁力专区出预览图：列表 _magnet_board_list 与详情 _magnet_board_detail 的 vod_pic 改取上游 preview_images[0] 经 _proxy_pic 短链交付（原先硬编码空串）；无图条目仍回空串，不影响播放源/115离线/其他分类。
# v1.7.11 限流与诊断防污染：①_http_get 命中 429 后 break attempts_plan，不再换请求头重打（429 为 IP 级限流，换头无意义，限流期请求量减半）；②categoryContent/homeVideoContent/detailContent 入口清 _diag_local.error，同线程 stale error 不再污染缓存命中/空返回路径的诊断判断。
# v1.7.10 首页静默白屏第三轮修复：①homeContent 异常兜底 filters 补全板块空组（原 {} 会让客户端 filters[type_id] 取 undefined 崩首页聚合，对齐 1.6.0 实测根因）；②_http_get 对 200+空 JSON（{}/null/标量）改按失败写 error，不再清 error 静默白屏；③_api_get 对 {data:null}/{data:{}} 包装空载荷补写 diag，消除包装层静默空列表。
# v1.7.9 首页入口异常兜底：homeContent/homeVideoContent/detailContent/searchContent 补 try/except（对齐 categoryContent v1.7.3），Python 异常不再穿 Chaquopy/Java 边界打崩首页——homeContent 失败回最小 class/filters，其余回诊断卡/空 list；_entity_works_posters meta 失败（JSON error/缺 id）补写 diag，消除静默空列表。
# v1.7.8 首页分类修复：移除 v1.7.7 引入的 429 全局 20s 冷却 fail-fast（单次限流会级联打空首页全部分类，冷缓存实测 8/9 分类只剩诊断卡）；429 仍不自动重试、按请求独立失败。修复 _calendar_list 把限流空结果缓存 300s 的问题（错误空列表不入缓存）。
# v1.7.7 稳定性加固：①详情路径（ent:/mb:/work）失败改走诊断卡，不再静默空列表，_entity_detail meta 失败补写 diag；②homeContent 三板块 filters.value 深拷贝，修复板块间共享同一列表；③共享 dict 缓存（_pic/_cat/_ent/_star/_newface/_search/_cal 等）统一加 _cache_lock，消除封面服务并发写竞态；④429 命中后 20s 全局冷却，期间快速失败并写诊断（仍不自动重试）；⑤自检 star 改查 categoryContent 响应（按 v1.7.3 设计首页不预取），实体段失败打印 diag；⑥删 _movies_to_list 死代码、changelog v1.2.0 去重、search 缓存 LRU 淘汰替代 clear()。
# v1.7.6.1 仅修磁力专区详情小标题的单位：size 由字节改为 MB（否则显示 1048576.00GB），115 标签改用种子文件名；不涉及网络/WebView。
# v1.7.6 翻页与出图：分类页结果缓存 120s（翻回上一页/返回列表不再重新请求）；女优筛选下拉首屏缓存 300s，翻页不再每页下发不同人名；本机封面服务 backlog 由 5 提到 128（电视同时请求 30+ 张不再被拒），取图并发 4→6。
# v1.7.5 海报兼容与耗时修复：OK/Chaquopy 优先用宿主原生 OkHttp 下载二进制封面，无 requests/curl_cffi 时还有 urllib 兜底；显式代理失败后不再扫描 5 个本机代理端口，所有兜底延续显式代理，避免自动直连。
# v1.7.4 修复国产/欧美 115 离线漏拼磁力参数，磁力 hash 统一从 hash/uri 提取有效 btih；WebView 先载同源轻量根页再 fetch，只有仍遇挑战才加载目标 URL，减少新人/日历大响应重复渲染。
# v1.7.3 电视/32 位优化：首页取消女优下拉预取（进分类后用当页数据生成）；详情预告探测延后到播放；新人本地 36 条分页；封面限 4 并发、480px、RGB_565、32 条内存缓存，缓存命中不排队；分类 Python 异常转诊断卡，避免穿透 Java 边界。
# v1.7.2 针对新人/发售日历大 JSON 的 OK 闪退：evaluateJavascript 改为 8K 分块读取，规避原生大回调；域名探测遇 403/HTML 不再无效等待 WebView；挑战后复用 WebView UA + cf_clearance，后续分类优先走原生 OkHttp。
# v1.7.1 WebView 回退覆盖全部请求后端（含 OkHttpUtil 初始化失败后的 requests），并接入 POW/登录/域名探测；诊断错误以 W: 前缀置于标题最前，标题/备注均优先显示错误，避免关键异常被省略。
# v1.7.0 Cloudflare 实机回退：原生 OkHttp 返回 403/HTML 时，使用 Android 系统 WebView 执行 JS 挑战，再在同源页面内 fetch 目标 API；通过 Chaquopy dynamic_proxy 实现主线程 Runnable 与 ValueCallback，CookieManager 同步登录/POW/CF Cookie，无新增依赖。仅元数据请求启用，播放链路不变。
# v1.6.3 OK 实机诊断：请求彻底失败且列表为空时显示诊断卡片，包含精简异常/HTTP 状态和接口路径；按线程记录，正常有数据时不改变首页，不输出账号、密码或 Cookie。
# v1.6.2 首页空白修复：通过 java.jclass 调用 OK 影视内置 OkHttpUtil.defaultClient()，统一接管元数据 GET、域名探测、POW 与登录续期；支持查询参数、JSON POST、Cookie、超时及 HTTP 代理，无新增依赖；默认代理 http://192.168.1.8:7144，ext.proxy 仍可覆盖。
# v1.6.1 分类改名与顺序对齐网页：「欧美磁链」→「欧美」、「国产磁链」→「国产」；无码档案之后为 国产 → 欧美（navref /cn 先于 /western）；homeContent 给 newface/cn/western 补空 filters 组，防客户端 filters[type_id] 取 undefined 崩首页聚合（OK影视实测 1.6.0 首页各分类空白）。
# v1.6.0 新增磁力专区两分类「欧美」（type_id=western）「国产」（type_id=cn）：对接网页 magnet-board 同源 GET /v1/ui/m/{western|cn}?page=&limit=36（网页 l=36，无筛选 chip，登录态）；列表项 vod_id=mb:{cat}:{id}（与作品 id 隔离），remarks=大小+做种+tags+source；detailContent(mb:) 拉 /v1/ui/m/{cat}/{id} 出 磁力+115离线 源（与作品详情同构）；pagecount 按 total/36。
# v1.5.0 新增分类「新人」（type_id=newface，紧跟女优）：对接网页 newface-section 同源 API GET /v1/ui/t/newface（登录态，全量 ~88 人，limit/offset 实测不生效故单页返回）；列表项 folder → vod_id=ent:actress:{actress_id} 复用既有海报墙，vod_pic=image_url，remarks=出道日期+厂商+中文 catch；无 actress_id 且有 debut_work_id 时降级为作品详情条目。分类顺序：女优 → 新人 → 厂商。
# v1.4.1 女优/厂商实体筛选三组对齐网页实体页：①筛选 tab=有磁链/可播放/全部（默认 links，对齐网页 actress/maker 实体默认）；②板块 class=全部/有码/无码/FC2（默认全部，网页 selectedClass 初值 null）；③名义 alias_id=全部名义+该实体 aliases(works>0)（网页 filterAliasLabel，仅 actress 且 >1 名义时展示；TVBox 静态 filters 无法按实体变 options，homeContent 仅「全部名义」，categoryContent 海报墙响应附带当前实体完整名义组供支持动态 filters 的客户端）。海报墙查询透传 tab/class/alias_id。
# v1.4.0 女优/厂商海报墙 + 筛选补齐：①目录项 vod_tag=folder，点头像/厂商进 categoryContent(ent:kind:id) 出作品海报墙（对齐网页实体页网格），点海报走作品详情（含 115离线 源）；②框架不支持 folder 时 detailContent(ent:) 兜底补「115离线」播放源（ms115:{work_id} 前缀，playerContent 现场取磁力提交 115）；③actress 注册 star 筛选（参考 javbus _build_star_filters：目录首页 ≤50 位热门女优下拉，选中即出该女优海报墙；网页仅 q 文本框、TVBox 无输入控件故用下拉近似）；maker 保留 class 板块组对齐网页 seg-tabs。
# v1.3.0 新增女优/厂商分类：目录 GET /v1/ui/t/{actress|maker}（limit=48 offset 分页，maker 带 class=av|uncensored|fc2 筛选默认 av，对齐网页 seg-tabs）；详情 vod_id=ent:kind:id 实体页，作品选集按 全部/有磁链/可播 三播放源（class=primary_class），选集 id 为作品数字 id 走既有四级回退；页签文案 播放排行→排行榜（对齐 tabPlayRank）。
# v1.2.0 域名轮换：站点前端 fanza.fastcdn.dpdns.org ↔ www.sukebei.cv、数据 API fanza-api.fastcdn.dpdns.org ↔ api.sukebei.cv；首次使用探测择优，请求失败自动切到另一个可连域名（ext.host/ext.api 显式指定时不切换）。
# v1.1.8 在线兼容修复：保留 EXT-X-BYTERANGE 的 206 路径；播放器忽略 byte-range、整段请求时识别并去除 PNG 包装，输出纯 MPEG-TS + video/mp2t，避免伪装图片头导致部分播放器无法起播。
# v1.1.7 在线播放修复：本机 HLS 服务同时代理嵌套列表、分片和 URI 资源，由本机补 Range 后回传；不再依赖 OK 影视向 CDN 透传自定义 Range。
# v1.1.6 播放兼容修复：预览改用简洁 Mozilla UA（完整 Chrome UA + 普通播放器 TLS 会被 fastcdn 403）；在线 HLS 请求补 Range: bytes=0-，修部分 CDN 普通 GET 403、Range 206 导致无法起播。
# v1.1.5 首页登录态修复：上游按 IP 限额返回 401 IP_LOGIN_REQUIRED/LOGIN_REQUIRED 时，使用 ext.username/password 自动登录并合并会话 Cookie 后重试，不再静默显示空首页。
# v1.1.4 SPA 重写对齐：数据 API 全迁 /v1/ui/*（s/n|s/m|s/p|s/r|q|c|res，旧 /v1/lists|search|works|links 已 404/空）；_http_get 遇 428 POW_REQUIRED 自动 tick/a+tick/b 换 fc_pow 重试。
# v1.1.3 网页再对齐：列表/搜索 36/60、默认 links 与 links→playable→new 顺序、日历 both 改客户端交集（上游同时传 playable+links 会 500）、排行显示 play_count、日历跨度可 ext.calendarSpan 调整、图片代理可 ext.picProxy 覆盖。
# v1.1.2 网页查验同步：补播放排行页签 tab=play_rank + 周期筛选 period=all/7d/30d → /v1/lists/play-rank（网页新入口，实测 200）。
# v1.1.1 分类出图修复：正常图床直连；连接失败仅跳过该 host 的直连并自动回退显式/图片专用/本机代理（常见端口实测探测），成功线路缓存复用；单图 403/404/解码失败不再整 host 拉黑，冷却期也不再返回空 vod_pic；连接/读取超时拆为 4s/12s。
# v1.1.0 出图根因修复：自建 127.0.0.1/pic/ 封面服务（vod_pic 短链，盒子只拉本机）+ _shrink_pic Pillow 兜底降采样 ≤720px + 图片 8s 短超时 + 连接层失败整 host 冷却 600s（heydouga/tokyo-hot 等不拖页）；磁盘缓存键 v3。
# v1.0.9 验收修正：TLS verify 默认 True（ext.verify=false 显式关闭）；页签文案改回 filter-chip 的 有磁链/可播（v1.0.8 误用列表标题）；LTX 组名改回 LTX（同前误用标题）。115 cookie 默认保留（用户要求）。
# v1.0.8 页签与 LTX 筛选文案对齐网页：有磁链→最新有磁链、可播→现在可播；LTX 组名 LTX（仅可播）→现在可播 · LTX。
# v1.0.7 在线源不再受 playable 门控（网页「完整影片」页签同此；实测 resolve 对 playable=false 仍返回 HLS）+ 源顺序恢复 预览→在线；分类筛选撤回 8×否/是 子筛选、恢复单选磁力标签组（对齐网页标签名）；发售日历改 lists/new since/until + 今日±15 连续 31 天 + 可播/有磁力四态筛选；vod_remarks 徽章置首 ●可播；_today/_shift_days 固定 UTC+8。
# v1.0.6 在线 HLS data URI 落本机 .m3u8：_data_uri_to_text 完整解码校验 #EXTM3U，本地 ThreadingHTTPServer(/msda/<token>.m3u8) 交完整播放列表，修 OK影视 只播首分片；服务不可用回退 _play_err 不再取首分片。
# v1.0.5 115 离线选集标签：显示名改 [大小 格式 去码] 磁力文件名（_offline_episode_label，仅展示、off id 的 l 仍走 _magnet_label 短标签）；格式只认容器词（mp4/mkv/avi/mov/wmv/flv/ts/webm/rmvb/m2ts/m4v），h265/hevc/avc 等编码词不算，file_name 无容器词则不显示格式；tags 含 cracked 或文件名含 破解/Mosaic/去码 → 括号内加「去码」；展示名剥前导 [..] 块。
# v1.0.4 查验修复：①日历分页锁死 199（total 被 limit 截断）→ 单次拉 500 本地分页、total/pagecount 精确；②时长全链路缺失（duration_sec 在 versions[] 非顶层）→ _work_duration 取版本时长，恒秒转分废除 >10000 启发式（3664 分钟误显消失）；③FC2-* 反查硬编码 class=av 必空 → 按前缀选类+跨类兜底；④playerContent 裸番号分支只认 115 → 115→磁力→预览→在线 四级回退，终兜底带 msg 不再空 url 黑屏；⑤429 移出自动重试（对齐网页）；⑥task_del 删后确认 max_page=2 漏深页误判「已删」→ max_page=0 按 page_count 全页扫（上限 30 页）；⑦日历筛选补未来 14 天「预定」（接口实测有数据）；⑧has_source 消费为「有源」徽章；⑨分类名/顺序对齐网页（AV 档案→FC2 档案→无码档案）+ 筛选同步；⑩时间窗收敛 7/14/30；⑪删 _api_action 死字段；⑫_search_pagecount 用 search_limit、搜索 fetch 触顶 500、空页 pagecount 收口；⑬_vid_meta 超 128 淘汰最旧 1/4。
# v1.0.3 115 离线可用性：①失败任务不再永久卡死——ac=task_del(hash[0]) 删旧后自动重提；②/v1/links 失败/error 不写 120s 空缓存；③等待超时可配 ext.offlinePollTimeout（默认 20s），文案改为「云端下载中非失败」；④详情标注无做种/源站无磁链。
# v1.0.2 详情/磁力/115 对齐参照与网页：①size_bytes 误当 MB 致标签「7235174.40GB」→ 换算成 MB（6.90GB），115 命名不再带天文数字；②实体字段 name_ja（非 name）→ 演员/类别/简介恢复；③磁力只用 hash 重建+公共 tracker（去上游 dn=），115 用裸 btih，与 javdbui 同构；④vod_blurb 按 番号|日期|片商|导演|演员。
# v1.0.1 修复应用侧（无 curl_cffi）分类空列表：Chrome UA 被 CF 打回 403 HTML → 无指纹时用 okhttp 头，403/HTML/JSON 失败自动换头重试。
# v1.0.0 初版：板块/筛选/列表/详情/搜索/磁力+115 离线对齐网页端。
import os
import re
import json
import time
import datetime
import threading
import html as html_mod
import base64
import hashlib
import warnings
from urllib.parse import (quote, unquote, urljoin, urlsplit, urlunsplit,
                          urlencode, parse_qsl)

try:
    import requests
except ImportError:
    requests = None

try:
    from curl_cffi import requests as creq
except ImportError:
    creq = None

try:
    from java import jclass, dynamic_proxy
except ImportError:
    jclass = None
    dynamic_proxy = None

try:
    from urllib3.exceptions import InsecureRequestWarning
    warnings.simplefilter("ignore", InsecureRequestWarning)
except Exception:
    pass


# ===========================================================================
# 配置区
# ===========================================================================
# (1) 网页代理：只管「爬虫抓网页/下图片」，播放地址由 App 自己去取。
# 默认走用户提供的局域网代理；ext.proxy 可覆盖，0/off 可切换直连。
PROXY = "http://192.168.1.8:7144"
# 图片专用回退代理：未设置 ext.proxy 时，在原图直连失败后启用；ext.picProxy 可覆盖，0/off 置空（自动探测仍保留）。
PIC_PROXY = "http://192.168.1.8:7144"

# (2) 图片反代：图片显示不出来时再开（默认关闭）
IMG_PROXY = ""

# 站点 ext（TVBox 源里 ext 字段传 JSON）可覆盖上面两项及其它开关：
#   {
#     "proxy": "7890", "img": "https://...",
#     "host": "https://fanza.fastcdn.dpdns.org",
#     "api": "https://fanza-api.fastcdn.dpdns.org",
#     "username": "", "password": "",
#     "cookie115": "", "enableOffline115": true,
#     "offlineSavePath": "0", "offlineAppVer": "4.8.2",
#     "offlineProxy": "", "offlineDebug": 1,
#     "picProxy": "http://192.168.1.8:7144", "calendarSpan": 15
#   }

# FANZA 元数据索引：前端 SPA + 独立数据 API
HOSTS = ("https://fanza.fastcdn.dpdns.org",
         "https://www.sukebei.cv")
HOST = HOSTS[0]
APIS = ("https://fanza-api.fastcdn.dpdns.org",
        "https://api.sukebei.cv")
API_BASE = APIS[0]
# FANZA 私有登录配置（请勿分享包含凭据的文件）；ext.username/password 可覆盖
DEFAULT_FANZA_USERNAME = "yeeyeet"
DEFAULT_FANZA_PASSWORD = "niuniu5978"

# 预览：DMM 官方免费预告反代（挂在 host 上，部分番号有）
PREVIEW_API = "/api/dmm/preview"
# 预览伪链前缀（真正地址在播放时逐候选探测）
PREVIEW_PREFIX = "http://msdapv/"
# 在线解析伪链前缀（/api/rv/v1/resolve，播放时取 variants）
RESOLVE_PREFIX = "http://msdars/"
# v1.9.14：详情这一刻没取到磁链时的「现取」伪链——页签照样留着，
# 点播放时再用播放阶段的大预算去取（详情 18s 预算下常取不到）。
MAGNET_LIVE_PREFIX = "http://msdamag/"
OFFLINE_LIVE_PREFIX = "http://msda115/"

PAGE_SIZE = 36
SEARCH_LIMIT = 60
# 日历单日全量上限：接口 total 被 limit 截断，一次拉全后本地分页才能拿到真实总量
CALENDAR_FETCH_MAX = 500
# 搜索单次拉取上限（page*limit 线性增长的护栏；60*9=540 → 深页封顶）
SEARCH_FETCH_MAX = 500
# 115 离线任务列表扫描上限（删除确认按 page_count 全页扫，防失控）
OFFLINE_FIND_MAX_PAGES = 30
# 女优筛选最多显示多少个（参考 javbus STAR_FILTER_LIMIT）
STAR_FILTER_LIMIT = 50

# 网页板块 type_id → 上游 class 参数（注意：上游认 uncensored，不认 uc）
# resolve 的 type 参数另用 av/uc/fc2（前端 Hn 映射）
SECTION_CLASS = {"av": "av", "uncensored": "uncensored", "fc2": "fc2"}
# resolve type 映射（content_class → resolve?type=）
RESOLVE_TYPE = {"av": "av", "uncensored": "uc", "fc2": "fc2"}
# content_class 值域
CONTENT_CLASSES = ("av", "uncensored", "fc2")

HTTP_RETRY = 1
HTTP_RETRY_DELAY = 0.5
# 429 不自动重试（对齐网页端「HTTP 429 · 不自动重试」），避免限流时反复打接口
HTTP_RETRY_STATUS = (500, 502, 503, 504)

WEB_UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
          "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
# 视频 CDN 兼容 UA：完整 Chrome UA + 普通播放器 TLS 会触发 fastcdn 403
MEDIA_UA = "Mozilla/5.0"

LIST_HEADERS = {
    "User-Agent": WEB_UA,
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "zh-CN,zh;q=0.9,ja;q=0.8,en;q=0.7",
}
# 无 curl_cffi 指纹时：Chrome UA + Accept-Language 会被 Cloudflare 打回 403 HTML。
# 实测 okhttp / 简洁 Mozilla UA 可直接拿到 JSON，作 requests 兜底头。
LIST_HEADERS_PLAIN = {
    "User-Agent": "okhttp/3.12.1",
    "Accept": "application/json, text/plain, */*",
}

# ============ 115 离线 ============
DEFAULT_COOKIE_115 = ("UID=7090991_R1_1797055783; CID=fe719933f76f75268c521bcce00a22ad; "
                      "SEID=b9f6f286b79fc83c51a612de1162318c0b1a7d7cb377d4b005100b625fd0b5663c04d1be944f3e02436773b1ff7d9df8ed88974a789563353e469b60; "
                      "KID=7612121e7fa241ebf17fe13fc2df1d3a")

OFF_PREFIX_115 = "http://115off/"
OFF_TRACE_FILE = os.path.join(os.path.expanduser("~"), "javbus_off_trace.txt")
OFF_PENDING_FILE = os.path.join(os.path.expanduser("~"), "javbus_off_pending.json")
# AI 封面解码成品磁盘缓存（跨重启，避免冷启动重解密；键=去 auth_key 后 URL 的 md5）
PIC_DISK_DIR = os.path.join(os.path.expanduser("~"), ".javdbui_pic_cache")
# CF 会话（cf_clearance + 挑战 UA）跨重启落盘：进程重启后免冷启动 WebView 挑战
WV_SESSION_FILE = os.path.join(os.path.expanduser("~"), ".msda_wv_session")
# POW 会话（fc_pow）跨重启落盘：单次解题实测 5–50s，32 位盒子更慢；
# tick/b 下发 Max-Age=1800，落盘后 30 分钟内免重复解题。
POW_SESSION_FILE = os.path.join(os.path.expanduser("~"), ".msda_pow")


def _trace_write(text):
    try:
        with open(OFF_TRACE_FILE, "w", encoding="utf-8") as f:
            f.write(_to_text(text))
    except Exception:
        pass


def _prune_pic_cache(keep=400):
    """图片磁盘缓存按 mtime 裁到 keep 条：单张约 80KB，400 条约 32MB 封顶。"""
    try:
        paths = [os.path.join(PIC_DISK_DIR, n) for n in os.listdir(PIC_DISK_DIR)]
        if len(paths) <= keep:
            return
        paths.sort(key=os.path.getmtime)      # 最旧在前
        for p in paths[:len(paths) - keep]:
            try:
                os.remove(p)
            except Exception:
                pass
    except Exception:
        pass


def _fc(item):
    v = item.get("fc") if isinstance(item, dict) else None
    return "" if v is None else str(v).strip()


def _off_id_encode(magnet, title="", label="", number=""):
    payload = {"m": _to_text(magnet)}
    if _to_text(title):
        payload["t"] = _to_text(title)
    if _to_text(label):
        payload["l"] = _to_text(label)
    if _to_text(number):
        payload["n"] = _to_text(number)
    raw = json.dumps(payload, ensure_ascii=False)
    return base64.b64encode(raw.encode("utf-8")).decode("ascii")


def _off_id_decode(text):
    text = _to_text(text).strip().split("#")[0].split("?")[0]
    try:
        raw = base64.b64decode(text.encode("ascii")).decode("utf-8")
    except Exception:
        return "", "", "", ""
    raw = raw.strip()
    if raw.startswith("{"):
        try:
            data = json.loads(raw)
        except Exception:
            data = {}
        if isinstance(data, dict):
            return (_to_text(data.get("m") or ""),
                    _to_text(data.get("t") or ""),
                    _to_text(data.get("l") or ""),
                    _to_text(data.get("n") or ""))
    return raw, "", "", ""


def _play_err(msg):
    return {"parse": 0, "jx": 0, "playUrl": "", "url": "", "header": {},
            "msg": _to_text(msg)}


OFFLINE_UA = WEB_UA + " 115Browser/36.0.0"
OFFLINE_VIDEO_EXTS = (".mp4", ".mkv", ".avi", ".mov", ".flv", ".ts", ".m4v",
                      ".wmv", ".rm", ".rmvb", ".iso", ".mpg", ".mpeg", ".3gp",
                      ".webm", ".m2ts", ".vob", ".mp2")
OFFLINE_ADD_API = "https://115.com/web/lixian/?ct=lixian&ac=add_task_urls"
OFFLINE_LIST_API = "https://115.com/web/lixian/?ct=lixian&ac=task_lists"
OFFLINE_POLL_TIMEOUT = 20
OFFLINE_POLL_INTERVAL = 1
OFFLINE_FINISH_BUDGET = 9
OFFLINE_TASK_DEL_API = "https://115.com/web/lixian/?ct=lixian&ac=task_del"
OFFLINE_TEST_MP4 = ("https://commondatastorage.googleapis.com/gtv-videos-bucket/"
                    "sample/BigBuckBunny.mp4")
OFFLINE_TEST_HEADER = {
    "User-Agent": OFFLINE_UA,
    "Referer": "https://115.com/",
    "Accept": "*/*",
}

# ==================== 通用工具 ====================

# ---- 设备档位（32 位盒子 / 电视低配自适应） ----
# 32 位 Android 单进程堆上限常见 128/192/256MB，64 位盒子多为 512MB 以上。
# 封面下载线程、解码位图、WebView 里的大 JSON 都吃堆，档位错配的表现就是
# 白图、OOM、进首页闪退，所以并发/尺寸/缓存条数按实测能力给，不写死。
_DEV = {"probed": False, "bit64": True, "heap_mb": 0, "webview": ""}
_DEV_LOCK = threading.Lock()


def _java_len(arr):
    """Chaquopy 的 Java 数组既可能支持 len() 也可能只有 .length。"""
    if arr is None:
        return 0
    try:
        n = getattr(arr, "length", None)
        if n is not None:
            return int(n)
    except Exception:
        pass
    try:
        return len(arr)
    except Exception:
        return 0


def _dev_probe():
    """探测位数/堆上限；无 Java 环境（PC 调试）一律按高档处理。"""
    if _DEV["probed"]:
        return _DEV
    with _DEV_LOCK:
        if _DEV["probed"]:
            return _DEV
        _DEV["probed"] = True
        if jclass is None:
            return _DEV
        try:
            build = jclass("android.os.Build")
            # 只有 32 位 ABI（armeabi-v7a）时该数组为空 → 32 位系统/32 位安装包；
            # 字段取不到（机型差异）就保持默认高档，不误降档。
            abis = getattr(build, "SUPPORTED_64_BIT_ABIS", None)
            n = _java_len(abis)
            if n > 0:
                _DEV["bit64"] = True
            elif abis is not None:
                _DEV["bit64"] = False
        except Exception:
            pass
        try:
            rt = jclass("java.lang.Runtime").getRuntime()
            _DEV["heap_mb"] = int(int(rt.maxMemory()) // (1024 * 1024))
        except Exception:
            pass
        return _DEV


def _dev_low():
    """是否为低配档：32 位系统，或进程堆上限 ≤256MB。"""
    d = _dev_probe()
    if not d["bit64"]:
        return True
    heap = int(d.get("heap_mb") or 0)
    return 0 < heap <= 256


def _dev_text():
    """诊断卡用的一行设备信息（不含任何账号/Cookie）。"""
    d = _dev_probe()
    bits = "64位" if d["bit64"] else "32位"
    heap = ("%dMB" % d["heap_mb"]) if d["heap_mb"] else "--"
    wv = _to_text(d.get("webview") or "")
    tail = (" Wv" + wv[:28]) if wv else ""
    return "%s/堆%s/封面%s" % (bits, heap, "低配档" if _dev_low() else "标准档") + tail


def _env(name, default=""):
    try:
        return os.environ.get(name, default) or default
    except Exception:
        return default


def _to_text(v):
    return str(v or "").strip()


def _safe_json(text, fallback=None):
    try:
        return json.loads(str(text or ""))
    except Exception:
        return fallback if fallback is not None else {}


def _safe_int(v, default=0):
    try:
        return int(v)
    except Exception:
        try:
            return int(str(v or "").strip() or default)
        except Exception:
            return default


_SIZE_TOKEN_RE = re.compile(r"\d+(?:\.\d+)?\s*(?:TB|GB|MB|KB|B)(?![A-Za-z])", re.I)


def _extract_size_token(text):
    m = _SIZE_TOKEN_RE.search(_to_text(text) or "")
    return m.group(0).lower() if m else ""


# 公共 tracker：磁力直连播放时附加，加速 DHT 找 peer（救活低种子片）。
# API 磁力字段不含 tracker/seed 数，播放器只能靠 DHT/PEX，慢且易超时失败。
MAGNET_TRACKERS = (
    "udp://tracker.opentrackr.org:1337/announce",
    "udp://open.demonii.com:1337/announce",
    "udp://tracker.torrent.eu.org:451/announce",
    "udp://open.stealth.si:80/announce",
    "udp://exodus.desync.com:6969/announce",
    "udp://tracker.bt4g.com:2095/announce",
)


def _magnet_with_trackers(infohash):
    """infohash → 带公共 tracker 的磁力链接（加速 peer 发现）。"""
    m = "magnet:?xt=urn:btih:" + _to_text(infohash)
    for tr in MAGNET_TRACKERS:
        m += "&tr=" + quote(tr, safe=":/")
    return m


def _normalize_magnet(magnet):
    if not magnet:
        return ""
    m = re.search(r"btih:([0-9a-fA-F]{40}|[0-9a-zA-Z]{32})", magnet)
    if not m:
        return magnet
    base = "magnet:?xt=urn:btih:" + m.group(1)
    # 保留 tr=（tracker）以加速 peer 发现；其它参数（dn 等）仍丢弃
    for tr in re.findall(r"[?&]tr=([^&]+)", magnet):
        base += "&tr=" + tr
    return base


def _sanitize_play(v):
    if not v:
        return v
    return (_to_text(v)
            .replace("#", "%23")
            .replace("$", "%24")
            .replace("\r", " ")
            .replace("\n", " "))


def _norm_proxy(v):
    p = _to_text(v)
    if not p:
        return ""
    if p.lower() in ("0", "off", "none", "no", "false", "直连", "disable", "disabled"):
        return ""
    if p.isdigit():
        return "http://127.0.0.1:%s" % p
    if "://" not in p:
        return "http://" + p
    return p


class _AndroidCookies:
    def __init__(self, set_cookies):
        self._data = {}
        for header in set_cookies:
            pair = _to_text(header).split(";", 1)[0]
            if "=" not in pair:
                continue
            key, value = pair.split("=", 1)
            key = key.strip()
            if key:
                self._data[key] = value.strip()

    def get(self, key, default=None):
        return self._data.get(key, default)

    def get_dict(self):
        return dict(self._data)


class _AndroidResponse:
    def __init__(self, response):
        self.status_code = int(response.code())
        cookie_headers = response.headers("Set-Cookie")
        set_cookies = []
        if cookie_headers is not None:
            for i in range(cookie_headers.size()):
                set_cookies.append(_to_text(cookie_headers.get(i)))
        self.headers = {
            "Content-Type": _to_text(response.header("Content-Type")),
            "Set-Cookie": "\n".join(set_cookies),
        }
        self.cookies = _AndroidCookies(set_cookies)
        body = response.body()
        text = body.string() if body is not None else ""
        self.text = str(text) if text is not None else ""

    def json(self):
        return json.loads(self.text)


class _WebViewResponse:
    def __init__(self, payload, cookie_header=""):
        self.status_code = int(payload.get("status") or 0)
        self.text = str(payload.get("text") or "")
        self.headers = {
            "Content-Type": _to_text(payload.get("contentType")),
            "Set-Cookie": _to_text(cookie_header),
        }
        pairs = [part.strip() for part in _to_text(cookie_header).split(";")
                 if "=" in part]
        self.cookies = _AndroidCookies(pairs)

    def json(self):
        return json.loads(self.text)


def _format_size_mb(mb):
    """JavDB 的 size 字段是 MB 整数 → 人类可读"""
    try:
        mb = float(mb)
    except Exception:
        return ""
    if mb >= 1024:
        return "%.2fGB" % (mb / 1024.0)
    if mb >= 1:
        return "%.0fMB" % mb
    return ""


def _size_tag(size_bytes, bracket=True):
    """统一尺寸标签（mb: 详情小标题与 115 命名对齐用）：
    ≥1G → 3.42G（两位小数）；≥1M → 761M；无尺寸 → ''。
    bracket=True 包 [..]（展示），False 裸串（编入 off id label）。"""
    try:
        raw = int(size_bytes or 0)
    except Exception:
        return ""
    if raw <= 0:
        return ""
    if raw >= 1024 ** 3:
        s = "%.2fG" % (raw / float(1024 ** 3))
    else:
        s = "%.0fM" % (raw / float(1024 ** 2))
    return "[%s]" % s if bracket else s


def _magnet_label(g, idx):
    """磁力条目 → 播放列表显示名（高清/字幕/大小）；磁力源与 115 离线源共用"""
    parts = []
    if bool(g.get("hd")):
        parts.append("高清")
    if bool(g.get("cnsub")):
        parts.append("字幕")
    s = _format_size_mb(g.get("size"))
    if s:
        parts.append(s)
    return " ".join(parts) or ("磁力%d" % (idx + 1))


def _offline_episode_label(g, idx, size_text=None):
    """115 离线选集显示名：[大小 格式 去码] 磁力文件名。
    仅用于详情页展示；编入 off id 的功能标签仍走 _magnet_label。
    size_text 可选：外部指定尺寸串（如 3.42G，不带括号），mb: 详情
    传 _size_tag 裸串以对齐 [3.42G] 展示与 115 命名；None（默认）
    按 size_bytes/size 自算，AV 路径行为不变。
    格式只认容器词（mp4/mkv/...），h265/hevc 等编码词不算；
    file_name 无容器词则不显示格式。去码 = tags 含 cracked 或
    文件名含 破解/Mosaic/去码。展示名剥前导 [..] 块。"""
    name = _to_text(g.get("name") or g.get("file_name") or "")
    parts = []
    if size_text is not None:
        st = _to_text(size_text).strip()
        if st.startswith("[") and st.endswith("]"):
            st = st[1:-1].strip()
        if st:
            parts.append(st)
    else:
        raw = _safe_int(g.get("size_bytes"), 0)
        if raw <= 0:
            try:
                raw = int(float(g.get("size") or 0) * 1024 * 1024)
            except Exception:
                raw = 0
        if raw > 0:
            if raw >= 1024 ** 3:
                parts.append("%.1fG" % (raw / float(1024 ** 3)))
            else:
                parts.append("%.0fM" % (raw / float(1024 ** 2)))
    m = re.search(
        r"(?<![a-z0-9])(mp4|mkv|avi|mov|wmv|flv|ts|webm|rmvb|m2ts|m4v)(?![a-z0-9])",
        name, re.I)
    if m:
        parts.append(m.group(1).lower())
    tags = g.get("tags") or []
    cracked = (isinstance(tags, (list, tuple)) and
               any(_to_text(t).lower() == "cracked" for t in tags))
    if not cracked:
        cracked = bool(re.search(r"破解|mosaic|去码", name, re.I))
    if cracked:
        parts.append("去码")
    show = re.sub(r"^(?:\s*\[[^\]]*\])+\s*", "", name).strip() or name
    if parts and show:
        return "[%s] %s" % (" ".join(parts), show)
    if show:
        return show
    return _magnet_label(g, idx)


# ==================== 日期工具 ====================

def _today():
    # 固定 UTC+8（对齐网页浏览器时区；UTC 服务器凌晨 0-8 点不再差一天）
    return time.strftime("%Y-%m-%d", time.gmtime(time.time() + 8 * 3600))


def _shift_days(days):
    return time.strftime("%Y-%m-%d",
                         time.gmtime(time.time() - days * 86400 + 8 * 3600))


# ==================== 115 加密工具 ====================

RSA_N = 0x8686980c0f5a24c4b9d43020cd2c22703ff3f450756529058b1cf88f09b8602136477198a6e2683149659bd122c33592fdb5ad47944ad1ea4d36c6b172aad6338c3bb6ac6227502d010993ac967d1aef00f0c8e038de2e4d3bc2ec368af2e9f10a6f1eda4f7262f136420c07c331b871bf139f74f3010e3c4fe57df3afb71683
RSA_E = 0x10001
KEY_TABLE = bytes([
    240, 229, 105, 174, 191, 220, 191, 138, 26, 69, 232, 190, 125, 166, 115, 184,
    222, 143, 231, 196, 69, 218, 134, 196, 155, 100, 139, 20, 106, 180, 241, 170,
    56, 1, 53, 158, 38, 105, 44, 134, 0, 107, 79, 165, 54, 52, 98, 166,
    42, 150, 104, 24, 242, 74, 253, 189, 107, 151, 143, 77, 143, 137, 19, 183,
    108, 142, 147, 237, 14, 13, 72, 62, 215, 47, 136, 216, 254, 254, 126, 134,
    80, 149, 79, 209, 235, 131, 38, 52, 219, 102, 123, 156, 126, 157, 122, 129,
    50, 234, 182, 51, 222, 58, 169, 89, 52, 102, 59, 170, 186, 129, 96, 72,
    185, 213, 129, 156, 248, 108, 132, 119, 255, 84, 120, 38, 95, 190, 232, 30,
    54, 159, 52, 128, 92, 69, 44, 155, 118, 213, 27, 143, 204, 195, 184, 245,
])


def _chunks(start, end, step=1):
    out = []
    nxt = start + step
    while nxt < end:
        out.append((start, nxt))
        start = nxt
        nxt += step
    if start != end:
        out.append((start, end))
    return out


def _bytes_to_int(b):
    out = 0
    for byte in b:
        out = (out << 8) | byte
    return out


def _int_to_bytes(value, length=None):
    if length is None:
        length = max(1, (value.bit_length() + 7) // 8)
    out = bytearray(length)
    for i in range(length - 1, -1, -1):
        out[i] = value & 0xFF
        value >>= 8
    return bytes(out)


def _xor_bytes(a, b):
    return bytes(x ^ y for x, y in zip(a, b))


def _xor_by_key(input_bytes, key):
    out = bytearray(len(input_bytes))
    head = len(input_bytes) & 3
    if head:
        out[0:head] = _xor_bytes(input_bytes[0:head], key[0:head])
    for (f, t) in _chunks(head, len(input_bytes), len(key)):
        seg = input_bytes[f:t]
        klen = len(key)
        for i in range(len(seg)):
            out[f + i] = seg[i] ^ key[i % klen]
    return bytes(out)


def _mod_pow(base, exp, mod):
    if mod == 1:
        return 0
    result = 1
    base %= mod
    while exp:
        if exp & 1:
            result = (result * base) % mod
        exp >>= 1
        base = (base * base) % mod
    return result


def _encode_block(input_bytes):
    block = bytearray(128)
    fill_end = 127 - len(input_bytes)
    for i in range(1, max(1, fill_end)):
        block[i] = 2
    block[0] = 0
    block[128 - len(input_bytes):128] = input_bytes
    return _bytes_to_int(bytes(block))


def _table_key(seed, length):
    out = bytearray(length)
    n = length * (length - 1)
    s = 0
    for i in range(length):
        mixed = (seed[i] + KEY_TABLE[s]) & 255
        out[i] = KEY_TABLE[n] ^ mixed
        n -= length
        s += length
    return bytes(out)


def _encrypt_payload(value):
    input_bytes = value.encode("utf-8") if isinstance(value, str) else bytes(value)
    step1 = _xor_by_key(input_bytes, bytes([141, 165, 165, 141]))
    step2 = step1[::-1]
    step3 = _xor_by_key(step2, bytes([120, 6, 173, 76, 51, 134, 93, 24, 76, 1, 63, 70]))
    padded = bytes(16) + step3
    blocks = _chunks(0, len(padded), 117)
    out = bytearray(len(blocks) * 128)
    pos = 0
    for (f, t) in blocks:
        enc = _mod_pow(_encode_block(padded[f:t]), RSA_E, RSA_N)
        out[pos:pos + 128] = _int_to_bytes(enc, 128)
        pos += 128
    return base64.b64encode(bytes(out)).decode("ascii")


def _decrypt_payload(value):
    raw = base64.b64decode(value)
    merged = bytearray()
    for (f, t) in _chunks(0, len(raw), 128):
        dec = _int_to_bytes(_mod_pow(_bytes_to_int(raw[f:t]), RSA_E, RSA_N))
        idx = dec.find(b"\x00")
        merged.extend(dec[idx + 1:] if idx >= 0 else dec)
    if len(merged) < 16:
        return ""
    seed = merged[0:16]
    key = _table_key(seed, 12)
    body = _xor_by_key(merged[16:], key)[::-1]
    plain = _xor_by_key(body, bytes([141, 165, 165, 141]))
    try:
        return plain.decode("utf-8")
    except Exception:
        return ""


def _build_downurl_body(payload_dict):
    enc = _encrypt_payload(json.dumps(payload_dict, separators=(",", ":")))
    return "data=" + quote(enc, safe="")


def _extract_encrypted(data):
    if isinstance(data, str):
        try:
            parsed = json.loads(data)
        except Exception:
            return data, None
        return _extract_encrypted(parsed)
    if isinstance(data, dict):
        enc = ""
        d = data.get("data")
        if isinstance(d, str):
            enc = d
        elif isinstance(d, dict) and isinstance(d.get("data"), str):
            enc = d["data"]
        return enc, data
    return "", data


def _decode_downurl_response(data):
    enc, payload = _extract_encrypted(data)
    if not enc:
        return payload or {}
    try:
        return json.loads(_decrypt_payload(enc))
    except Exception:
        if isinstance(payload, dict):
            return payload
        raise


def _find_url_deep(obj):
    if not isinstance(obj, dict):
        return ""
    u = obj.get("url")
    if isinstance(u, str) and u:
        return u
    if isinstance(u, dict) and isinstance(u.get("url"), str) and u["url"]:
        return u["url"]
    d = obj.get("data")
    if isinstance(d, dict) and isinstance(d.get("url"), str) and d["url"]:
        return d["url"]
    for v in obj.values():
        hit = _find_url_deep(v)
        if hit:
            return hit
    return ""


def _find_msg_deep(obj):
    if not isinstance(obj, dict):
        return ""
    for key in ("msg", "message", "error"):
        v = obj.get(key)
        if isinstance(v, str) and v.strip():
            return v.strip()
    for v in obj.values():
        hit = _find_msg_deep(v)
        if hit:
            return hit
    return ""


def _set_cookie_text(set_cookie):
    if not set_cookie:
        return ""
    if isinstance(set_cookie, str):
        set_cookie = [set_cookie]
    return "; ".join(str(v).split(";")[0].strip() for v in set_cookie if str(v).split(";")[0].strip())


def _shrink_pic(data, mime, max_w=480):
    """大封面降采样后再缓存/交付（Android 原生优先，Pillow 兜底）。

    实测 DMM pl.jpg 约 2184×1464 / ~1MB，盒子一屏十几张解码即白图。
    Android 用 inSampleSize + RGB_565，非 Android 用 Pillow 缩到 ≤480px；
    480px 足够电视海报/详情封面，可显著降低 32 位进程内存峰值。
    两边都失败则原样返回（不因降采样拖垮出图）。
    """
    if not data or not mime.startswith(("image/jpeg", "image/png",
                                        "image/webp")):
        return data, mime
    try:
        from android.graphics import BitmapFactory, Bitmap
        from java.io import ByteArrayOutputStream
        probe = BitmapFactory.Options()
        probe.inJustDecodeBounds = True
        BitmapFactory.decodeByteArray(data, 0, len(data), probe)
        w = int(probe.outWidth or 0)
        if w <= 0 or w <= max_w:
            return data, mime
        sample = 1
        while (w // sample) > max_w:       # 取到「降完仍不超 max_w」的最小 2 的幂
            sample *= 2
        opts = BitmapFactory.Options()
        opts.inSampleSize = sample
        try:
            # 海报不需要 Alpha；RGB_565 比默认 ARGB_8888 少一半位图内存。
            opts.inPreferredConfig = Bitmap.Config.RGB_565
        except Exception:
            pass
        bmp = BitmapFactory.decodeByteArray(data, 0, len(data), opts)
        if bmp is None:
            return data, mime
        bos = ByteArrayOutputStream()
        try:
            bmp.compress(Bitmap.CompressFormat.JPEG, 82, bos)
            raw_out = bos.toByteArray()
        finally:
            try:
                bmp.recycle()
            except Exception:
                pass
            try:
                bos.close()
            except Exception:
                pass
        try:
            out = bytes(raw_out)
        except Exception:
            out = bytes(bytearray(raw_out))
        if out:
            return out, "image/jpeg"
    except Exception:
        pass
    try:
        from PIL import Image
        import io as _io
        im = Image.open(_io.BytesIO(data))
        w, h = im.size
        if w <= 0 or w <= max_w:
            return data, mime
        nh = max(1, int(h * (max_w / float(w))))
        im = im.resize((max_w, nh), Image.LANCZOS)
        if im.mode not in ("RGB", "L"):
            im = im.convert("RGB")
        buf = _io.BytesIO()
        im.save(buf, format="JPEG", quality=82)
        out = buf.getvalue()
        if out:
            return out, "image/jpeg"
    except Exception:
        pass
    return data, mime


# ==================== 本地 HLS 播放列表/分片服务 ====================
# 在线 resolve 返回的 data URI 是完整 M3U8。播放器不认 data:，且部分 CDN
# 普通 GET 403、Range 才返回视频。这里把列表内 URL 全部改写到本机服务，
# 由本机补 Range 并转发嵌套列表、分片和密钥，播放器不再直接请求 CDN。
_HLS_CACHE = {}            # token -> (ts, text)
_HLS_CACHE_MAX = 8
_HLS_TTL = 1800
_HLS_SRV = {"base": "", "retry_after": 0.0, "spider": None}
_HLS_SRV_LOCK = threading.Lock()
# 与封面服务同款：首启失败不永久钉死，冷却 60s 后允许再试。
_HLS_SRV_RETRY = 60.0


def _hls_put(text):
    """缓存完整 m3u8 文本，返回 token（内容 sha1 前 16 位）。"""
    tok = hashlib.sha1(text.encode("utf-8")).hexdigest()[:16]
    now = time.time()
    for k in [k for k, (ts, _) in list(_HLS_CACHE.items())
              if now - ts >= _HLS_TTL]:
        _HLS_CACHE.pop(k, None)
    if len(_HLS_CACHE) >= _HLS_CACHE_MAX and tok not in _HLS_CACHE:
        oldest = min(_HLS_CACHE, key=lambda k: _HLS_CACHE[k][0])
        _HLS_CACHE.pop(oldest, None)
    _HLS_CACHE[tok] = (now, text)
    return tok


def _hls_open(url, client_range=""):
    """以播放器无关的请求头读取 CDN；显式代理不可用时禁止降级直连。"""
    import urllib.request
    spider = _HLS_SRV.get("spider")
    headers = {"User-Agent": MEDIA_UA, "Accept": "*/*",
               "Accept-Encoding": "identity",
               "Range": client_range or "bytes=0-"}
    if spider is not None:
        headers["Referer"] = spider.host + "/"
    req = urllib.request.Request(url, headers=headers)
    proxy = getattr(spider, "proxy", "") if spider is not None else ""
    handlers = [urllib.request.ProxyHandler(
        {"http": proxy, "https": proxy} if proxy else {})]
    if spider is not None and not spider.verify:
        import ssl
        handlers.append(urllib.request.HTTPSHandler(
            context=ssl._create_unverified_context()))
    opener = urllib.request.build_opener(*handlers)
    return opener.open(req, timeout=30)


def _hls_ts_offset(data):
    """识别原样 TS 或 PNG 包装后的 TS 同步偏移，其它格式不碰。"""
    if not data.startswith((b"\x89PNG\r\n\x1a\n", b"G")):
        return -1
    limit = min(4096, len(data) - 188 * 3 + 1)
    for offset in range(max(0, limit)):
        if all(data[offset + 188 * n] == 0x47 for n in range(3)):
            return offset
    return -1


_HLS_EXT_KEEP = (".ts", ".m4s", ".m4a", ".m4v", ".mp4", ".aac", ".mp3",
                 ".cmfv", ".cmfa", ".key", ".vtt", ".webvtt", ".jpg",
                 ".jpeg", ".png", ".ico", ".gif")
_HLS_CTYPE_BY_EXT = {
    ".m3u8": "application/vnd.apple.mpegurl",
    ".ts": "video/mp2t",
    ".m4s": "video/iso.segment",
    ".m4v": "video/mp4",
    ".mp4": "video/mp4",
    ".m4a": "audio/mp4",
    ".aac": "audio/aac",
    ".mp3": "audio/mpeg",
    ".cmfv": "video/mp4",
    ".cmfa": "audio/mp4",
    ".key": "application/octet-stream",
    ".vtt": "text/vtt",
    ".webvtt": "text/vtt",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".ico": "image/x-icon",
    ".gif": "image/gif",
}


def _hls_suffix(absolute, kind=""):
    """给本机短链还原扩展名。

    v1.9.12：部分电视版播放器（尤其 32 位盒子上常见的 IJK 老版本）只按
    URL 后缀判容器，`/msda/u/<token>` 这种无后缀地址会被当成未知流，
    表现为点开不缓冲/直接黑屏。这里按原地址后缀还原，取不到时按标签类型给。
    """
    path = absolute.split("?", 1)[0].split("#", 1)[0].lower()
    for ext in _HLS_EXT_KEEP:
        if path.endswith(ext):
            return ext
    if "m3u8" in path:
        return ".m3u8"
    if kind == "playlist":
        return ".m3u8"
    if kind == "key":
        return ".key"
    if kind == "init":
        return ".mp4"
    if kind == "image":
        return ".jpg"
    return ".ts"


def _hls_rewrite(text, base, origin=""):
    """把播放列表中的分片、嵌套列表及 URI 资源改写到本机服务。"""
    def wrap(value, kind=""):
        value = value.strip()
        absolute = urljoin(origin, value) if origin else value
        if not absolute.startswith(("http://", "https://")):
            return value
        return "%s/msda/u/%s%s" % (base, _pic_pack(absolute),
                                   _hls_suffix(absolute, kind))

    def wrap_tag(match, kind=""):
        return 'URI="%s"' % wrap(match.group(1), kind)

    out = []
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("#"):
            if 'URI="' in line:
                upper = stripped[:32].upper()
                if "EXT-X-KEY" in upper:
                    kind = "key"
                elif "EXT-X-MAP" in upper:
                    kind = "init"
                elif "EXT-X-MEDIA" in upper:
                    kind = "playlist"
                elif "IMAGE" in upper or "EXT-X-IMG" in upper:
                    kind = "image"
                else:
                    kind = ""
                line = re.sub(r'URI="([^"]+)"',
                              lambda m: wrap_tag(m, kind), line)
        elif stripped:
            line = wrap(stripped)
        out.append(line)
    return "\n".join(out) + "\n"


def _hls_server_base():
    """懒启动 127.0.0.1 本地服务，返回 base（http://127.0.0.1:port）或 ""。"""
    if _HLS_SRV["base"]:
        return _HLS_SRV["base"]
    if time.time() < float(_HLS_SRV.get("retry_after") or 0):
        return ""
    with _HLS_SRV_LOCK:
        if _HLS_SRV["base"]:
            return _HLS_SRV["base"]
        if time.time() < float(_HLS_SRV.get("retry_after") or 0):
            return ""
        _HLS_SRV["retry_after"] = time.time() + _HLS_SRV_RETRY
        try:
            try:
                from http.server import (BaseHTTPRequestHandler,
                                         ThreadingHTTPServer)
            except ImportError:      # Python 3.6 没有 ThreadingHTTPServer
                import socketserver
                from http.server import BaseHTTPRequestHandler, HTTPServer

                class ThreadingHTTPServer(socketserver.ThreadingMixIn,
                                          HTTPServer):
                    daemon_threads = True

            class _HlsHandler(BaseHTTPRequestHandler):
                server_version = "msda-hls"

                def log_message(self, fmt, *args):
                    pass                # 电视端 stdout 很贵，别刷日志

                def _serve_upstream(self, tok, with_body, ext=""):
                    url = _pic_unpack(tok)
                    if not url:
                        self.send_error(404)
                        return
                    try:
                        upstream = _hls_open(
                            url, self.headers.get("Range", ""))
                    except Exception as e:
                        self.send_error(getattr(e, "code", None) or 502)
                        return
                    responded = False
                    try:
                        status = getattr(upstream, "status", None) or upstream.getcode()
                        ctype = upstream.headers.get("Content-Type", "")
                        final_url = upstream.geturl()
                        is_playlist = ("mpegurl" in ctype.lower() or
                                       final_url.split("?", 1)[0].lower().endswith(".m3u8"))
                        body = None
                        initial = b""
                        strip_prefix = 0
                        ts_offset = -1
                        if is_playlist:
                            text = upstream.read().decode("utf-8-sig", "replace")
                            if not text.lstrip().startswith("#EXTM3U"):
                                raise ValueError("invalid upstream playlist")
                            body = _hls_rewrite(
                                text, _HLS_SRV["base"], final_url).encode("utf-8")
                            status = 200
                            ctype = "application/vnd.apple.mpegurl"
                        client_range = self.headers.get("Range", "")
                        content_range = upstream.headers.get("Content-Range", "")
                        if body is None:
                            initial = upstream.read(4096)
                            ts_offset = _hls_ts_offset(initial)
                            if ts_offset >= 0 and (ts_offset == 0 or
                                                   client_range in ("", "bytes=0-")):
                                ctype = "video/mp2t"
                                # 标准播放器按 EXT-X-BYTERANGE 请求时保留 206；
                                # 忽略该标签的播放器拿整段时，去掉 PNG 包装再发。
                                if client_range in ("", "bytes=0-"):
                                    strip_prefix = ts_offset
                                    status = 200
                                    content_range = ""
                        if status == 206 and not client_range and body is None:
                            status = 200
                            content_range = ""
                        length = (len(body) if body is not None else
                                  upstream.headers.get("Content-Length"))
                        if strip_prefix and length is not None:
                            length = str(max(0, int(length) - strip_prefix))
                        self.send_response(status)
                        responded = True
                        if not ctype and ext:
                            ctype = _HLS_CTYPE_BY_EXT.get(ext, "")
                        self.send_header("Content-Type",
                                         ctype or "application/octet-stream")
                        if length is not None:
                            self.send_header("Content-Length", str(length))
                        if content_range:
                            self.send_header("Content-Range", content_range)
                        accept_ranges = upstream.headers.get("Accept-Ranges")
                        if accept_ranges:
                            self.send_header("Accept-Ranges", accept_ranges)
                        self.send_header("Cache-Control", "no-store")
                        self.send_header("Access-Control-Allow-Origin", "*")
                        self.end_headers()
                        if with_body:
                            if body is not None:
                                self.wfile.write(body)
                            else:
                                pending = initial[strip_prefix:]
                                while True:
                                    if pending:
                                        chunk = pending
                                        pending = b""
                                    else:
                                        chunk = upstream.read(64 * 1024)
                                    if not chunk:
                                        break
                                    self.wfile.write(chunk)
                    except (BrokenPipeError, ConnectionResetError):
                        pass
                    except Exception:
                        if not responded:
                            try:
                                self.send_error(502)
                            except Exception:
                                pass
                        self.close_connection = True
                    finally:
                        upstream.close()

                def _serve(self, with_body):
                    path = (self.path or "").split("?", 1)[0]
                    if path.startswith("/msda/u/"):
                        tok = path[len("/msda/u/"):]
                        # v1.9.12：短链带 .ts/.m4s/.key 等后缀（播放器按后缀判容器），
                        # token 本身是 base64url 不含点，这里按最后一个点剥离。
                        ext = ""
                        if "." in tok:
                            tok, tail = tok.rsplit(".", 1)
                            ext = "." + tail.lower()
                        self._serve_upstream(tok, with_body, ext)
                        return
                    body = b""
                    if path.startswith("/msda/") and path.endswith(".m3u8"):
                        tok = path[len("/msda/"):-len(".m3u8")]
                        ent = _HLS_CACHE.get(tok)
                        if ent and time.time() - ent[0] < _HLS_TTL:
                            body = ent[1].encode("utf-8")
                    if not body:
                        self.send_error(404)
                        return
                    self.send_response(200)
                    self.send_header("Content-Type",
                                     "application/vnd.apple.mpegurl")
                    self.send_header("Content-Length", str(len(body)))
                    self.send_header("Cache-Control", "no-store")
                    self.send_header("Access-Control-Allow-Origin", "*")
                    self.end_headers()
                    if with_body:
                        self.wfile.write(body)

                def do_GET(self):
                    self._serve(True)

                def do_HEAD(self):
                    self._serve(False)

            httpd = ThreadingHTTPServer(("127.0.0.1", 0), _HlsHandler)
            httpd.daemon_threads = True
            t = threading.Thread(target=httpd.serve_forever,
                                 kwargs={"poll_interval": 0.2})
            t.daemon = True
            t.start()
            base = "http://127.0.0.1:%d" % httpd.server_address[1]
            # 回环自检：绕开 http_proxy（配了代理没写 no_proxy 时
            # 127.0.0.1 会被丢给代理，探活误判成服务不可用）。
            alive = False
            try:
                import urllib.request as _urlreq
                opener = _urlreq.build_opener(_urlreq.ProxyHandler({}))
                opener.open(base + "/msda/__probe__.m3u8", timeout=3)
            except Exception as e:
                alive = getattr(e, "code", None) == 404
            if alive:
                _HLS_SRV["base"] = base
            else:
                try:
                    httpd.shutdown()
                except Exception:
                    pass
                _HLS_SRV["base"] = ""
        except Exception:
            _HLS_SRV["base"] = ""
        return _HLS_SRV["base"]


def _hls_local_url(text, spider=None):
    """完整 m3u8 → 本机播放列表，列表内媒体资源也走本机代理。"""
    base = _hls_server_base()
    if not base:
        return ""
    if spider is not None:
        _HLS_SRV["spider"] = spider
    rewritten = _hls_rewrite(text, base)
    return "%s/msda/%s.m3u8" % (base, _hls_put(rewritten))


# ==================== 本机封面图片服务 ====================
# 根因：列表 vod_pic 直出 DMM 等海外原图（~1MB/张、无 Cache-Control），
# 盒子一屏 24 张 ≈ 20MB 且部分图床 IPv6/超时 → 整栏白图。
# 对齐 javdbui v1.5.6：vod_pic 改给 127.0.0.1 短链，本机取图+降采样+缓存。
_PIC_DEAD = {}                 # host -> expire_ts（只跳过直连，不影响代理/缓存/URL 输出）
_PIC_DEAD_TTL = 180
_PIC_DEAD_LOCK = threading.Lock()
_PIC_SRV = {"base": "", "retry_after": 0.0, "spider": None}
_PIC_SRV_LOCK = threading.Lock()
# 首启失败不再永久钉死：慢盒子上 3s 探活可能超时，冷却 60s 后允许再试
#（原先 tried=True 直到进程重启，海报短链一直空、只能重启 OK 才出图）。
_PIC_SRV_RETRY = 60.0
# 域名探测结果进程内共享 120s：destroy→重建新实例免再吃 2×探测超时
_MOD_PROBE = {"ts": 0.0, "api_idx": 0, "host_idx": 0,
              "api_done": False, "host_done": False}
_MOD_PROBE_LOCK = threading.Lock()
_MOD_PROBE_TTL = 120.0
# 域名探测结果落盘：进程重启（电视盒子每次进源都可能重建）后 30 分钟内
# 直接复用上次可用域名，免再吃一轮 4s×N 探测——冷启动首屏慢的主因之一。
_BASE_PREF_FILE = os.path.join(os.path.expanduser("~"), ".msda_base_pref.json")
_BASE_PREF_TTL = 1800.0
# 分类列表磁盘 last-good：上游抖动/挑战时回放上次成功结果（24h），
# 32 位盒子翻分类不再整栏空白。只存渲染必需字段，单文件 <60KB。
_CAT_DISK_DIR = os.path.join(os.path.expanduser("~"), ".msda_cat_cache")
_CAT_DISK_TTL = 86400.0
_CAT_DISK_MAX = 40
# 磁链磁盘缓存（按番号）：取到过一次就落盘 7 天。站点磁力接口受 CF/POW 影响
# 时好时坏，落盘后再次进详情**不必**再等网络，磁力/115离线 两个源稳定在。
_MAG_DISK_DIR = os.path.join(os.path.expanduser("~"), ".msda_magnet_cache")
_MAG_DISK_TTL = 604800.0
_MAG_DISK_MAX = 400
# 取磁链失败后的冷却（秒）：原来一次失败会在同一个详情里连打 3–4 次
# （6s+4s+3.5s+4s），预算全耗在这上面，最后反而一条磁力源都没有。
_LINK_FAIL_COOL = 45.0
# 首页推荐 last-good：跨实例回放，destroy 重建后 600s 内首页不裸奔
_MOD_HOME_VIDEO = {"ts": 0.0, "list": None}
# POW 令牌：跨实例/跨重启复用，避免每个新实例重新解题
_MOD_POW = {"cookie": "", "exp": 0.0}
# 探测偏好进程内缓存：别每个实例都读一次盘
_MOD_BASE_PREF = {"loaded": 0.0, "api": "", "host": ""}
_MOD_BASE_PREF_LOCK = threading.Lock()


def _base_pref_load(force=False):
    """读探测偏好（30 分钟有效）；失败一律当没有，不挡启动。"""
    with _MOD_BASE_PREF_LOCK:
        now = time.time()
        if (not force) and now - float(_MOD_BASE_PREF.get("loaded") or 0) < 60:
            return dict(_MOD_BASE_PREF)
        out = {"loaded": now, "api": "", "host": ""}
        try:
            with open(_BASE_PREF_FILE, "r", encoding="utf-8") as f:
                d = json.load(f)
            if isinstance(d, dict) and now - float(d.get("ts") or 0) < _BASE_PREF_TTL:
                out["api"] = _to_text(d.get("api") or "")
                out["host"] = _to_text(d.get("host") or "")
        except Exception:
            pass
        _MOD_BASE_PREF.update(out)
        return dict(_MOD_BASE_PREF)


def _base_pref_pick(kind):
    return _to_text(_base_pref_load().get(kind) or "")


def _base_pref_save(kind, base):
    """落盘可用域名：原子替换，失败静默（不影响当前请求）。"""
    base = _to_text(base or "")
    if not base or kind not in ("api", "host"):
        return
    try:
        with _MOD_BASE_PREF_LOCK:
            d = {}
            try:
                with open(_BASE_PREF_FILE, "r", encoding="utf-8") as f:
                    old = json.load(f)
                if isinstance(old, dict):
                    d = dict(old)
            except Exception:
                d = {}
            d[kind] = base
            d["ts"] = time.time()
            tmp = _BASE_PREF_FILE + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(d, f, ensure_ascii=False)
            os.replace(tmp, _BASE_PREF_FILE)
            _MOD_BASE_PREF[kind] = base
            _MOD_BASE_PREF["loaded"] = time.time()
    except Exception:
        pass
# 显式 ext.proxy 永远优先；未配置时才在实际失败图片上探测常见本机代理端口。
_PIC_AUTO_PROXY_PORTS = (7897, 7890, 10809, 10808, 1080)
_PIC_AUTO_PROXY = {"active": "", "retry_after": 0.0}
_PIC_PROXY_LOCK = threading.Lock()
# ThreadingHTTPServer 会按图片数创建线程；限制同时下载/解码的任务数，
# 防止 36～87 张封面同时占用原始字节、Java 位图和 Python 缓冲区。
# 6 路在 32 位电视上仍属有界占用（单张解码约 0.4MP），但比 4 路更快铺满一屏。
# 32 位/低堆设备改用 4 路：电视盒子同时铺 30+ 张封面时，6 路解码峰值会顶到
# 128–192MB 堆上限，表现就是整栏白图。首次用到时才建，档位探测只跑一次。
_PIC_FETCH_SLOTS = None
_PIC_FETCH_SLOTS_LOCK = threading.Lock()


def _pic_slots():
    global _PIC_FETCH_SLOTS
    if _PIC_FETCH_SLOTS is None:
        with _PIC_FETCH_SLOTS_LOCK:
            if _PIC_FETCH_SLOTS is None:
                _PIC_FETCH_SLOTS = threading.BoundedSemaphore(
                    4 if _dev_low() else 6)
    return _PIC_FETCH_SLOTS


def _pic_max_w():
    """封面降采样宽度：低配档 400px，够电视海报用且解码峰值更低。"""
    return 400 if _dev_low() else 480


def _pic_cache_cap():
    """封面内存缓存条数（单条约 60–80KB）。"""
    return 20 if _dev_low() else 32


def _pic_host(url):
    try:
        return (url.split("://", 1)[1].split("/", 1)[0].split("?", 1)[0]
                .lower())
    except Exception:
        return ""


def _pic_mark_dead(url, ttl=None):
    host = _pic_host(url)
    if not host:
        return
    with _PIC_DEAD_LOCK:
        _PIC_DEAD[host] = time.time() + (ttl if ttl is not None
                                         else _PIC_DEAD_TTL)


def _pic_is_dead(url):
    host = _pic_host(url)
    if not host:
        return False
    with _PIC_DEAD_LOCK:
        exp = _PIC_DEAD.get(host)
        if not exp:
            return False
        if time.time() >= exp:
            _PIC_DEAD.pop(host, None)
            return False
        return True


def _pic_pack(url):
    """原图 URL → urlsafe base64（无 padding），与 _unpack_pic_token 对称。"""
    return base64.urlsafe_b64encode(
        _to_text(url).encode("utf-8")).decode("ascii").rstrip("=")


def _pic_unpack(tok):
    try:
        s = _to_text(tok or "").strip()
        if not s:
            return ""
        s = s.replace("-", "+").replace("_", "/")
        s += "=" * (-len(s) % 4)
        u = base64.b64decode(s).decode("utf-8", "ignore")
        return u if u.startswith(("http://", "https://")) else ""
    except Exception:
        return ""


def _pic_server_base():
    """懒启动 127.0.0.1 封面服务，返回 base 或 ""（探活绕开系统 http_proxy）。"""
    if _PIC_SRV["base"]:
        return _PIC_SRV["base"]
    if time.time() < float(_PIC_SRV.get("retry_after") or 0):
        return ""
    with _PIC_SRV_LOCK:
        if _PIC_SRV["base"]:
            return _PIC_SRV["base"]
        if time.time() < float(_PIC_SRV.get("retry_after") or 0):
            return ""
        _PIC_SRV["retry_after"] = time.time() + _PIC_SRV_RETRY
        try:
            try:
                from http.server import (BaseHTTPRequestHandler,
                                         ThreadingHTTPServer)
            except ImportError:
                import socketserver
                from http.server import BaseHTTPRequestHandler, HTTPServer

                class ThreadingHTTPServer(socketserver.ThreadingMixIn,
                                          HTTPServer):
                    daemon_threads = True

            class _PicHandler(BaseHTTPRequestHandler):
                server_version = "msda-pic"

                def log_message(self, fmt, *args):
                    pass

                def _serve(self, with_body):
                    path = (self.path or "").split("?", 1)[0]
                    body = b""
                    mime = "image/jpeg"
                    if path.startswith("/pic/") and path.endswith(".jpg"):
                        tok = path[len("/pic/"):-len(".jpg")]
                        url = _pic_unpack(tok)
                        if url:
                            sp = _PIC_SRV.get("spider")
                            try:
                                if sp is not None:
                                    body, mime = sp._fetch_pic(url)
                                else:
                                    body, mime = b"", ""
                            except Exception:
                                body, mime = b"", ""
                    if not body:
                        self.send_error(404)
                        return
                    self.send_response(200)
                    self.send_header("Content-Type",
                                     mime or "image/jpeg")
                    self.send_header("Content-Length", str(len(body)))
                    self.send_header("Cache-Control", "public, max-age=1800")
                    self.send_header("Access-Control-Allow-Origin", "*")
                    self.end_headers()
                    if with_body:
                        self.wfile.write(body)

                def do_GET(self):
                    self._serve(True)

                def do_HEAD(self):
                    self._serve(False)

            # 电视端一次翻页会同时请求 30+ 张封面；TCPServer 默认 backlog=5，
            # 超出后新连接直接被拒（表现为白图/延迟重试），这里放大排队。
            class _PicHTTPServer(ThreadingHTTPServer):
                daemon_threads = True
                request_queue_size = 128

            httpd = _PicHTTPServer(("127.0.0.1", 0), _PicHandler)
            t = threading.Thread(target=httpd.serve_forever,
                                 kwargs={"poll_interval": 0.2})
            t.daemon = True
            t.start()
            base = "http://127.0.0.1:%d" % httpd.server_address[1]
            alive = False
            try:
                import urllib.request as _urlreq
                opener = _urlreq.build_opener(_urlreq.ProxyHandler({}))
                opener.open(base + "/pic/__probe__.jpg", timeout=3)
            except Exception as e:
                alive = getattr(e, "code", None) == 404
            if alive:
                _PIC_SRV["base"] = base
            else:
                try:
                    httpd.shutdown()
                except Exception:
                    pass
                _PIC_SRV["base"] = ""
        except Exception:
            _PIC_SRV["base"] = ""
        return _PIC_SRV["base"]


def _pic_local_url(url):
    """原图 URL → 本机短链；直连冷却时仍保留 URL，由取图层切换代理。"""
    if not url:
        return ""
    base = _pic_server_base()
    if not base:
        return ""
    return "%s/pic/%s.jpg" % (base, _pic_pack(url))


def _pic_proxy_candidates(configured=""):
    """显式代理只走该线路；未配置时才在实际失败图片上探测本机代理。"""
    explicit = _norm_proxy(configured) if configured else ""
    if explicit:
        return [explicit], False
    with _PIC_PROXY_LOCK:
        active = _PIC_AUTO_PROXY.get("active") or ""
        allow_auto = time.time() >= float(
            _PIC_AUTO_PROXY.get("retry_after") or 0)
    out = [active] if active else []
    if allow_auto:
        for port in _PIC_AUTO_PROXY_PORTS:
            proxy = "http://127.0.0.1:%d" % port
            if proxy not in out:
                out.append(proxy)
    return out, allow_auto


def _pic_proxy_mark(proxy="", success=False):
    """缓存可用线路；单线路失败只清自身，全部失败时暂停自动扫描 60 秒。"""
    with _PIC_PROXY_LOCK:
        if success and proxy:
            _PIC_AUTO_PROXY["active"] = proxy
            _PIC_AUTO_PROXY["retry_after"] = 0.0
        elif proxy:
            if _PIC_AUTO_PROXY.get("active") == proxy:
                _PIC_AUTO_PROXY["active"] = ""
        else:
            _PIC_AUTO_PROXY["retry_after"] = time.time() + 60


# ==================== Spider ====================

class Spider:
    def __init__(self):
        self.s = None          # FANZA API 会话（curl_cffi 优先）
        self.s115 = None       # 115 接口会话
        self._android_okhttp = None
        if jclass is not None:
            try:
                self._android_okhttp = jclass(
                    "com.github.catvod.utils.okhttp.OkHttpUtil").defaultClient()
            except Exception:
                self._android_okhttp = None
        self.api = API_BASE
        self.apis = list(APIS)
        self._api_idx = 0
        self._api_locked = False
        self._api_probed = False
        self.host = HOST
        self.hosts = list(HOSTS)
        self._host_idx = 0
        self._host_probed = False
        self.ua = WEB_UA
        self.timeout = 20
        # 单次 Spider 调用的硬预算（秒）：盒子端串行请求叠加会超过 OK 的
        # 客户端超时，表现为转圈后「找不到数据」。到点快速失败并给诊断卡。
        self._call_until = 0.0
        self._pow_bg = None
        self.page_size = PAGE_SIZE
        self.search_limit = SEARCH_LIMIT
        self.calendar_span = 15
        self.enable_magnet = True
        self.enable_uncensored = True
        self.cookie = ""
        self.img_proxy = IMG_PROXY
        self.proxy = PROXY
        self.pic_proxy = PIC_PROXY
        self.lang = "zh"
        self.verify = True   # 默认校验 TLS；ext.verify=false 显式关闭
        self.img_proxy_off = False
        self._ext_site_key = ""
        self._pow_lock = threading.Lock()
        self._pow_cookie_full = ""
        self.auth_username = DEFAULT_FANZA_USERNAME
        self.auth_password = DEFAULT_FANZA_PASSWORD
        self._auth_lock = threading.Lock()
        self._auth_block_until = 0.0
        self._diag_local = threading.local()
        self._webview_lock = threading.Lock()
        self._webview_ua = ""
        self._load_wv_session()
        self._load_pow_session()

        # 115 离线
        self.cookie_115 = DEFAULT_COOKIE_115
        self.enable_offline_115 = True
        self.offline_save_path = "0"
        self.offline_app_ver = "4.8.2"
        self.offline_timeout = 10
        self.offline_poll_timeout = OFFLINE_POLL_TIMEOUT
        self.offline_proxy = ""
        self.offline_debug = True
        self.offline_test_mp4 = ""
        self.offline_local_proxy_cfg = ""
        self._off_pp_base = None
        self._off_cache = {}
        self._off_name = {}
        self._off_syn = {}
        self._off_verified = {}
        self._off_pending_trash = []
        try:
            with open(OFF_PENDING_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, list):
                self._off_pending_trash = [_to_text(x) for x in data
                                           if _to_text(x)][:50]
        except Exception:
            pass
        self._vid_meta = {}       # id -> {number,title,pic,...}
        self._work_cache = {}     # id -> (ts, work dict)
        self._magnets_cache = {}  # code -> (ts, [link], ttl)；空结果短 TTL
        # v1.9.14：磁链失败冷却（code -> ts）与播放源顺序
        self._links_fail = {}
        self.play_order = "115,magnet,preview,online"
        # v1.9.13 详情预热：列表返回后后台按序抓 work + 磁链，点进详情直接命中
        #（盒子上详情只有 20s 预算，work + 磁链串行两次请求常被吃穿 → 转圈/白页）
        self._pre_q = []          # 待预热 vid（按列表顺序，队首最急）
        self._pre_seen = {}       # vid -> ts（60s 内不重复排队）
        self._pre_evt = {}        # vid -> threading.Event（正在抓）
        self._pre_run = False     # worker 是否在跑
        self._pre_lock = threading.Lock()
        self._pre_stop = False
        self._work_ttl = 1800.0   # work 缓存 5min → 30min（详情字段基本不变）
        self._magnet_ttl = 1800.0  # 磁链缓存 120s → 30min（磁链不会两分钟就变）
        self._preview_cache = {}  # 番号 -> (ts, url)：预览探测结果 300s
        self._dmm_cache = {}      # number -> (ts, [candidate])；空列表=确定无预览
        self._cal_cache = {}      # date -> (ts, norm list)；TTL 300s，翻页复用
        self._cat_cache = {}      # 分类页 -> (ts, result)；TTL 120s，翻回/返回复用
        self._star_filter_cache = (0.0, [])   # 女优下拉首屏 → TTL 300s
        self._newface_cache = (0.0, [])       # 新人目录全量 → TTL 300s
        self._home_video_cache = (0.0, [])    # 首页推荐成功缓存 120s
        self._home_video_last_good = (0.0, [])  # 首页推荐 last-good 600s
        self._mb_detail_cache = {}            # mb: 详情成功缓存 120s
        self._search_cache = {}   # "kw|class|page" -> (ts, list, total)
        # 共享 dict 缓存的读改写锁：封面服务 ThreadingHTTPServer 与主请求并发
        # 触达 _pic_cache/_cat_cache 等，裸 pop+reinsert 竞态可致丢更新或
        # dict changed size。单锁足够（临界区均为内存操作，无网络）。
        self._cache_lock = threading.Lock()
        self._search_last = 0.0
        self._search_block_until = 0.0
        self._host_locked = False
        self._probed = False
        self._off_last = ""
        self.preview_api = PREVIEW_API
        self.resolve_api = "/api/rv/v1/resolve"

        # FANZA 有 Cloudflare：curl_cffi TLS 指纹优先；无指纹时用 okhttp 头，避免 Chrome UA 403
        self._plain_ua = False
        if creq is not None:
            try:
                self.s = creq.Session(impersonate="chrome")
                self.s.headers.update(LIST_HEADERS)
                self._apply_proxy()
            except Exception:
                self.s = None
        if self.s is None and requests:
            self.s = requests.Session()
            self.s.headers.update(LIST_HEADERS_PLAIN)
            self._plain_ua = True
            self._apply_proxy()

    def getDependence(self):
        return []

    # ---------- extend 解析 ----------
    @staticmethod
    def _parse_extend(extend):
        if isinstance(extend, dict):
            return extend
        if isinstance(extend, str):
            s = extend.strip()
            if not s:
                return {}
            for cand in (s, unquote(s)):
                if cand.strip().startswith("{"):
                    try:
                        d = json.loads(cand)
                    except Exception:
                        d = None
                    if isinstance(d, dict):
                        return d
            if "=" in s and "{" not in s:
                out = {}
                for part in s.split("&"):
                    if "=" not in part:
                        continue
                    k, v = part.split("=", 1)
                    k = unquote(k).strip()
                    v = unquote(v).strip()
                    if not k:
                        continue
                    try:
                        out[k] = json.loads(v)
                    except Exception:
                        out[k] = v
                if out:
                    return out
        return {}

    def init(self, extend=""):
        extend = self._parse_extend(extend)
        try:
            _dev_probe()          # 首屏前定档，避免高并发先跑起来再降档
        except Exception:
            pass

        if extend.get("host"):
            self.host = str(extend["host"]).rstrip("/")
            self._host_locked = True
        if extend.get("api"):
            self.api = str(extend["api"]).rstrip("/")
            self._api_locked = True
        if extend.get("previewApi"):
            self.preview_api = str(extend["previewApi"]).strip()
        if extend.get("resolveApi"):
            self.resolve_api = str(extend["resolveApi"]).strip()
        if extend.get("img") or extend.get("imgProxy"):
            self.img_proxy = str(extend.get("img") or extend.get("imgProxy") or "").strip()
        if "imgProxyOff" in extend or "noImgProxy" in extend or "imgOff" in extend:
            self.img_proxy_off = bool(extend.get("imgProxyOff", extend.get("noImgProxy", extend.get("imgOff"))))
        if "picProxy" in extend:
            self.pic_proxy = _norm_proxy(extend.get("picProxy"))
        if "calendarSpan" in extend:
            try:
                self.calendar_span = max(1, min(90, int(extend["calendarSpan"])))
            except Exception:
                pass
        if extend.get("key") or extend.get("siteKey"):
            self._ext_site_key = str(
                extend.get("key") or extend.get("siteKey") or "").strip()
        if extend.get("cookie"):
            self.cookie = str(extend["cookie"])
        self.auth_username = _to_text(
            extend.get("username") or extend.get("user")
            or DEFAULT_FANZA_USERNAME)
        self.auth_password = str(
            extend.get("password") or DEFAULT_FANZA_PASSWORD)
        self._auth_block_until = 0.0
        if extend.get("lang"):
            self.lang = str(extend["lang"])
        if "enableMagnet" in extend:
            self.enable_magnet = bool(extend["enableMagnet"])
        if extend.get("playOrder"):
            # 用法："playOrder": "115,magnet,preview,online"（顺序即页签顺序）
            po = _to_text(extend.get("playOrder")).lower()
            keys = [k.strip() for k in re.split(r"[,>\s]+", po) if k.strip()]
            ok_keys = ("115", "magnet", "preview", "online")
            keys = [k for k in keys if k in ok_keys]
            if keys:
                for k in ok_keys:
                    if k not in keys:
                        keys.append(k)
                self.play_order = ",".join(keys)
        if "enableUncensored" in extend:
            self.enable_uncensored = bool(extend["enableUncensored"])
        if "verify" in extend:
            self.verify = bool(extend["verify"])

        if "proxy" in extend:
            self.set_proxy(extend.get("proxy"))
        elif "proxyPort" in extend or "proxy_port" in extend:
            self.set_proxy(extend.get("proxyPort") or extend.get("proxy_port"))
        self._apply_proxy()

        # 115 cookie（Atvp 内不认 ext.cookie115）
        if self._in_atvp():
            self.cookie_115 = (
                _env("Y115_COOKIE")
                or _env("MY115_COOKIE")
                or DEFAULT_COOKIE_115
                or _to_text(extend.get("cookie115"))
            )
        else:
            self.cookie_115 = (
                _to_text(extend.get("cookie115"))
                or _env("Y115_COOKIE")
                or _env("MY115_COOKIE")
                or DEFAULT_COOKIE_115
            )
        if "enableOffline115" in extend:
            self.enable_offline_115 = bool(extend["enableOffline115"])
        if extend.get("offlineSavePath"):
            self.offline_save_path = str(extend["offlineSavePath"])
        if extend.get("offlineAppVer"):
            self.offline_app_ver = str(extend["offlineAppVer"])
        if extend.get("offlinePollTimeout"):
            try:
                self.offline_poll_timeout = max(
                    5, int(extend["offlinePollTimeout"]))
            except Exception:
                pass
        if "offlineProxy" in extend:
            self.offline_proxy = _to_text(extend.get("offlineProxy"))
        if self.s115 is not None:
            try:
                self.s115.close()
            except Exception:
                pass
        self.s115 = None
        self._off_last = ""
        if "offlineDebug" in extend:
            self.offline_debug = str(extend.get("offlineDebug")).lower() not in (
                "0", "false", "off", "no")
        self.offline_test_mp4 = _to_text(extend.get("offlineTestMp4")).strip().lower()
        self.offline_local_proxy_cfg = extend.get("local_proxy_config") or ""
        self._off_pp_base = None
        self._off_verified = {}

        try:
            self._reap_pending_trash()
        except Exception:
            pass
        # POW 会话缺失/将过期时立刻后台开解：等用户点分类时令牌已就绪，
        # 不再「第一次进分类空白、第二次才出」。
        self._pow_prewarm()

    def set_proxy(self, value):
        p = _norm_proxy(value)
        if p != self.proxy:
            self.proxy = p
            self._probed = False
        self._apply_proxy()
        return self.proxy

    def _apply_proxy(self):
        if not self.s:
            return
        if self.proxy:
            self.s.trust_env = False
            self.s.proxies = {"http": self.proxy, "https": self.proxy}
        else:
            self.s.trust_env = True
            self.s.proxies = {}

    # ---------- FANZA API ----------
    def _android_request(self, method, url, params=None, headers=None,
                         timeout=None, json_body=None, allow_webview=True):
        if self._android_okhttp is None:
            return None
        response = None
        try:
            http_url = jclass("okhttp3.HttpUrl").parse(url)
            if http_url is None:
                raise ValueError("invalid url")
            url_builder = http_url.newBuilder()
            for key, value in (params or {}).items():
                values = value if isinstance(value, (list, tuple)) else [value]
                for item in values:
                    if item is not None:
                        url_builder.addQueryParameter(str(key), str(item))
            request_builder = jclass("okhttp3.Request$Builder")().url(
                url_builder.build())
            for key, value in (headers or {}).items():
                request_builder.header(str(key), str(value))
            method = (_to_text(method) or "GET").upper()
            if method == "GET":
                request_builder.get()
            elif method == "POST":
                media_type = jclass("okhttp3.MediaType").parse(
                    "application/json; charset=utf-8")
                text = (json.dumps(json_body, ensure_ascii=False,
                                   separators=(",", ":"))
                        if json_body is not None else "")
                body = jclass("okhttp3.RequestBody").create(media_type, text)
                request_builder.post(body)
            else:
                raise ValueError("unsupported method: " + method)

            timeout_ms = max(1, int(float(timeout or self.timeout) * 1000))
            time_unit = jclass("java.util.concurrent.TimeUnit").MILLISECONDS
            client_builder = self._android_okhttp.newBuilder()
            client_builder.connectTimeout(timeout_ms, time_unit)
            client_builder.readTimeout(timeout_ms, time_unit)
            client_builder.writeTimeout(timeout_ms, time_unit)
            proxy = urlsplit(_norm_proxy(self.proxy)) if self.proxy else None
            if proxy is not None and proxy.hostname:
                proxy_type = jclass("java.net.Proxy$Type").HTTP
                address = jclass("java.net.InetSocketAddress")(
                    proxy.hostname, proxy.port or (
                        443 if proxy.scheme == "https" else 80))
                client_builder.proxy(jclass("java.net.Proxy")(
                    proxy_type, address))
            client = client_builder.build()
            response = client.newCall(request_builder.build()).execute()
            result = _AndroidResponse(response)
            if not allow_webview:
                return result
            return self._webview_if_challenge(
                method, url, result, params=params, headers=headers,
                timeout=timeout, json_body=json_body)
        finally:
            if response is not None:
                response.close()

    def _webview_request(self, method, url, params=None, headers=None,
                         timeout=None, json_body=None):
        if jclass is None or dynamic_proxy is None:
            raise RuntimeError("WebView unavailable")
        parts = urlsplit(url)
        if parts.scheme not in ("http", "https") or not parts.netloc:
            raise ValueError("invalid WebView url")
        query = parse_qsl(parts.query, keep_blank_values=True)
        for key, value in (params or {}).items():
            values = value if isinstance(value, (list, tuple)) else [value]
            for item in values:
                if item is not None:
                    query.append((str(key), str(item)))
        full_url = urlunsplit((parts.scheme, parts.netloc, parts.path,
                               urlencode(query), parts.fragment))
        origin = urlunsplit((parts.scheme, parts.netloc, "", "", ""))
        try:
            app = jclass("android.app.ActivityThread").currentApplication()
        except Exception:
            app = None
        if app is None:
            try:
                app = jclass("android.app.AppGlobals").getInitialApplication()
            except Exception:
                app = None
        if app is None:
            raise RuntimeError("WebView no application context")
        # 必须挂 MainLooper（与 1.8.1 一致）：非主线程建 WebView 在部分
        # 电视 WebView 上会原生闪退；若本调用恰在主线程，post 后 done.wait
        # 会死锁 → 下方先做主线程检测 fail-fast，不进阻塞等待。
        try:
            _cur_looper = jclass("android.os.Looper").myLooper()
            _main_looper = jclass("android.os.Looper").getMainLooper()
            if _cur_looper is not None and _main_looper is not None and \
                    _cur_looper.equals(_main_looper):
                raise RuntimeError("WebView on main thread")
        except RuntimeError:
            raise
        except Exception:
            pass
        handler = jclass("android.os.Handler")(
            jclass("android.os.Looper").getMainLooper())
        runnable_interface = jclass("java.lang.Runnable")
        callback_interface = jclass("android.webkit.ValueCallback")
        webview_class = jclass("android.webkit.WebView")
        cookie_manager_class = jclass("android.webkit.CookieManager")
        forbidden = {"user-agent", "cookie", "origin", "referer", "host",
                     "connection", "content-length", "accept-encoding"}
        js_headers = {str(key): str(value) for key, value in (headers or {}).items()
                      if str(key).lower() not in forbidden}
        options = {"method": method, "headers": js_headers,
                   "credentials": "include", "cache": "no-store",
                   "redirect": "follow"}
        if method == "POST":
            options["body"] = (json.dumps(json_body, ensure_ascii=False,
                                          separators=(",", ":"))
                               if json_body is not None else "")
        # v1.9.12：32 位电视盒子的原厂 WebView 常停在 Chrome 39–44
        #（Android 5.1/6.0），既没有 fetch 也没有 Promise，老实现直接抛
        # ReferenceError → CF 挑战永远失败（首页/分类转圈后空）。
        # 这里按内核能力分流：有 fetch/Promise 走原路径，否则用
        # XMLHttpRequest（纯 ES5，Chrome 39 也认），超时/错误都回传诊断。
        fetch_script = (
            "(function(){window.msdaResult=null;"
            "function put(o){try{window.msdaResult=JSON.stringify(o);}"
            "catch(e){window.msdaResult=JSON.stringify({error:'json:'+String(e)});}}"
            "function done(s,ct,t){put({status:s,contentType:ct||'',"
            "text:(t===undefined||t===null)?'':String(t)});}"
            "var url=" + json.dumps(full_url, ensure_ascii=False) + ";"
            "var opt=" + json.dumps(options, ensure_ascii=False) + ";"
            "try{"
            "if(typeof fetch==='function'&&typeof Promise!=='undefined'){"
            "fetch(url,opt).then(function(r){return r.text().then(function(t){"
            "var ct='';try{ct=r.headers.get('content-type')||'';}catch(e){}"
            "done(r.status,ct,t);});})['catch'](function(e){put({error:String(e)});});"
            "}else{"
            "var x=new XMLHttpRequest();x.open((opt.method||'GET'),url,true);"
            "try{x.withCredentials=true;}catch(e){}"
            "try{x.timeout=20000;}catch(e){}"
            "var hs=opt.headers||{},k;"
            "for(k in hs){if(hs.hasOwnProperty(k)){"
            "try{x.setRequestHeader(k,hs[k]);}catch(e){}}}"
            "x.onreadystatechange=function(){if(x.readyState!==4){return;}"
            "var ct='';try{ct=x.getResponseHeader('content-type')||'';}catch(e){}"
            "done(x.status,ct,x.responseText);};"
            "x.onerror=function(){put({error:'xhr network error'});};"
            "x.ontimeout=function(){put({error:'xhr timeout'});};"
            "try{x.send((opt.body===undefined||opt.body===null)?null:opt.body);}"
            "catch(e){put({error:String(e)});}"
            "}"
            "}catch(e){put({error:String(e)});}"
            "return 'started';})()"
        )

        with self._webview_lock:
            done = threading.Event()
            deadline = time.time() + max(15.0, float(timeout or self.timeout) + 8.0)
            state = {"view": None, "cookie_manager": None, "result": None,
                     "error": "", "cookies": "", "tasks": [],
                     "result_offset": 0, "result_chunks": [],
                     "target_challenge_loaded": False}

            def finish(error=""):
                if done.is_set():
                    return
                state["error"] = _to_text(error)
                view = state.get("view")
                state["view"] = None
                if view is not None:
                    try:
                        view.stopLoading()
                        view.destroy()
                    except Exception:
                        pass
                done.set()

            class UiTask(dynamic_proxy(runnable_interface)):
                def __init__(self, fn):
                    super().__init__()
                    self.fn = fn

                def run(self):
                    try:
                        self.fn()
                    except Exception as e:
                        finish(_to_text(e) or type(e).__name__)

            class JsCallback(dynamic_proxy(callback_interface)):
                def __init__(self, fn):
                    super().__init__()
                    self.fn = fn

                def onReceiveValue(self, value):
                    try:
                        self.fn(value)
                    except Exception as e:
                        finish(_to_text(e) or type(e).__name__)

            def post(fn, delay=0):
                task = UiTask(fn)
                state["tasks"].append(task)
                if delay:
                    handler.postDelayed(task, int(delay))
                else:
                    handler.post(task)

            def capture_cookies():
                try:
                    manager = state.get("cookie_manager")
                    return _to_text(manager.getCookie(origin)) if manager else ""
                except Exception:
                    return ""

            def start_fetch():
                if done.is_set():
                    return
                if time.time() >= deadline:
                    finish("WebView challenge timeout")
                    return
                view = state.get("view")
                if view is None:
                    finish("WebView was destroyed")
                    return
                state["result_offset"] = 0
                state["result_chunks"] = []
                view.evaluateJavascript(fetch_script, None)
                post(poll_result, 400)

            def poll_result():
                if done.is_set():
                    return
                if time.time() >= deadline:
                    finish("WebView challenge timeout")
                    return
                view = state.get("view")
                if view is None:
                    finish("WebView was destroyed")
                    return
                # evaluateJavascript 经 JNI/Binder 回调；整段回传新人/日历的
                # 大 JSON 存在原生回调崩溃风险。每块最多 8192 个 JS UTF-16
                # 单元且不拆 emoji 代理对，全部转义时也保持在小回调范围内。
                offset = state["result_offset"]
                script = (
                    "(function(){var r=window.msdaResult;"
                    "if(r===null||r===undefined)return null;"
                    "var e=Math.min(r.length,%d);"
                    "if(e<r.length&&e>%d&&r.charCodeAt(e-1)>=0xD800"
                    "&&r.charCodeAt(e-1)<=0xDBFF)e--;"
                    "return {text:r.slice(%d,e),next:e,done:e>=r.length};})()"
                    % (offset + 8192, offset, offset)
                )
                callback = JsCallback(on_result)
                state["tasks"].append(callback)
                view.evaluateJavascript(script, callback)

            def on_result(raw):
                if done.is_set():
                    return
                if raw is None or _to_text(raw) in ("", "null"):
                    if state["result_offset"]:
                        state["result_offset"] = 0
                        state["result_chunks"] = []
                    post(poll_result, 350)
                    return
                part = json.loads(str(raw))
                if part is None:
                    post(poll_result, 350)
                    return
                if not isinstance(part, dict) or not isinstance(
                        part.get("text"), str):
                    raise ValueError("bad WebView response chunk")
                state["result_chunks"].append(part["text"])
                state["result_offset"] = int(part.get("next"))
                if not part.get("done"):
                    post(poll_result)
                    return
                payload = json.loads("".join(state["result_chunks"]))
                if not isinstance(payload, dict):
                    raise ValueError("bad WebView response")
                if payload.get("error"):
                    finish("WebView JS: " + _to_text(payload.get("error")))
                    return
                status = int(payload.get("status") or 0)
                ctype = _to_text(payload.get("contentType")).lower()
                if status == 403 or ctype.startswith("text/html"):
                    if time.time() < deadline:
                        # 根页未能解除挑战时再加载目标 URL；避免每次请求都先把
                        # 新人/日历的大 JSON 渲染一遍，随后又 fetch 一遍。
                        view = state.get("view")
                        if view is not None and not state["target_challenge_loaded"]:
                            state["target_challenge_loaded"] = True
                            view.loadUrl(full_url)
                        post(start_fetch, 1800)
                    else:
                        finish("WebView still receives 403/HTML")
                    return
                state["result"] = payload
                state["cookies"] = capture_cookies()
                finish()

            def start():
                view = webview_class(app)
                state["view"] = view
                settings = view.getSettings()
                settings.setJavaScriptEnabled(True)
                settings.setDomStorageEnabled(True)
                settings.setLoadsImagesAutomatically(False)
                settings.setBlockNetworkImage(True)
                self._webview_ua = _to_text(settings.getUserAgentString())
                try:
                    _DEV["webview"] = self._webview_ua
                except Exception:
                    pass
                manager = cookie_manager_class.getInstance()
                state["cookie_manager"] = manager
                manager.setAcceptCookie(True)
                cookie_text = self._merge_auth_cookie(
                    self.cookie, self._pow_cookie_full)
                for pair in cookie_text.split(";"):
                    if "=" in pair:
                        manager.setCookie(origin, pair.strip() + "; path=/")
                # 先在同源轻量根页建立挑战/Cookie 上下文，再 fetch 目标 API；
                # 不再默认把目标大 JSON 作为 WebView 文档完整渲染一次。
                view.loadUrl(origin + "/")
                post(start_fetch, 1500)

            post(start)
            if not done.wait(max(1.0, deadline - time.time() + 2.0)):
                post(lambda: finish("WebView callback timeout"))
                done.wait(2.0)
            if state.get("error"):
                raise RuntimeError(state["error"])
            payload = state.get("result")
            if not isinstance(payload, dict):
                raise RuntimeError("WebView no result")
            if state.get("cookies"):
                self.cookie = self._merge_auth_cookie(
                    self.cookie, state["cookies"])
                self._save_wv_session()
            return _WebViewResponse(payload, state.get("cookies") or "")

    def _webview_if_challenge(self, method, url, response, params=None,
                              headers=None, timeout=None, json_body=None):
        if response is None or getattr(response, "_webview_attempted", False):
            return response
        status = _safe_int(getattr(response, "status_code", 0), 0)
        ctype = _to_text((getattr(response, "headers", None) or {}).get(
            "Content-Type")).lower()
        if status != 403 and not ctype.startswith("text/html"):
            return response
        if jclass is None:
            return response
        # v1.9.13：现场建 WebView 挑战要 3–15s（32 位盒子更慢）。详情/分类
        # 只剩十几秒预算时，硬等只会转圈到超时——本次快速失败（走预热/磁盘
        # 兜底），把挑战丢到后台线程做，成功后 cf_clearance 落盘，下次直接命中。
        try:
            if not getattr(self._diag_local, "unbounded", False) \
                    and self._call_left() < 12.0:
                self._diag_local.webview_error = "skip_low_budget"
                self._start_cf_bg()
                return response
        except Exception:
            pass
        response._webview_attempted = True
        try:
            result = self._webview_request(
                method, url, params=params, headers=headers,
                timeout=timeout, json_body=json_body)
            if result is not None:
                result._webview_attempted = True
                return result
        except Exception as e:
            self._diag_local.webview_error = _to_text(e) or type(e).__name__
        return response

    def _has_impersonate(self):
        try:
            return (self._android_okhttp is None
                    and creq is not None
                    and getattr(self.s, "impersonate", None) is not None)
        except Exception:
            return False

    def _api_headers(self):
        """有 TLS 指纹用 Chrome 头；无指纹用 okhttp 头（Chrome UA 会 403）。"""
        if self._has_impersonate():
            return dict(LIST_HEADERS)
        headers = dict(LIST_HEADERS_PLAIN)
        # cf_clearance 与 UA 绑定；挑战成功后用同一 UA 走原生 OkHttp，
        # 避免首页之后每个分类都重新创建 WebView、固定等待并回传大 JSON。
        if "cf_clearance=" in _to_text(self.cookie) and self._webview_ua:
            headers["User-Agent"] = self._webview_ua
        return headers

    @staticmethod
    def _pow_solve_v2(salt, spec, bits, max_nonce=200000, deadline=None):
        """POW v2 memory-hard 求解（对齐 pow.worker）；成功回 nonce，失败回 None。
        deadline：Unix 时间戳，超过则中止返回 None（防解题超过挑战 exp）。"""
        def _rotl(x, n):
            x &= 0xFFFFFFFF
            return ((x << n) | (x >> (32 - n))) & 0xFFFFFFFF

        def _bswap(x):
            x &= 0xFFFFFFFF
            return (((x & 0xFF) << 24) | ((x & 0xFF00) << 8)
                    | ((x >> 8) & 0xFF00) | ((x >> 24) & 0xFF)) & 0xFFFFFFFF

        def _imul(a, b):
            return (a * b) & 0xFFFFFFFF

        def _sha_u32(data):
            d = hashlib.sha256(data).digest()
            return [int.from_bytes(d[i:i + 4], "big") for i in range(0, 32, 4)]

        parts = _to_text(spec or "").split(".")
        if len(parts) != 4 or parts[0] != "v2":
            return None
        try:
            mem = int(parts[1])
            rounds = int(parts[2])
            hx = parts[3]
        except (TypeError, ValueError):
            return None
        if (mem < 1024 or (mem & (mem - 1)) != 0
                or rounds < 256 or len(hx) != 8):
            return None
        prog = []
        for i in range(4):
            try:
                v = int(hx[i * 2:i * 2 + 2], 16)
            except ValueError:
                return None
            prog.append((v >> 4) & 3)
            prog.append(v & 3)
        salt = _to_text(salt or "")
        h0 = _sha_u32((salt + ":" + spec).encode("utf-8"))
        g = [_bswap(x) for x in h0]
        st = [_bswap(x) for x in h0]
        v = [0] * mem
        for i in range(mem):
            if deadline is not None and (i & 0xFFF) == 0 \
                    and time.time() >= deadline:
                return None
            t = st[i & 7]
            n = st[(i + 3) & 7]
            t = (_rotl((t + n + i) & 0xFFFFFFFF, 7) ^ 2654435769) & 0xFFFFFFFF
            t = _imul(t, 2246822507)
            t = (t ^ (t >> 13)) & 0xFFFFFFFF
            st[i & 7] = t
            v[i] = t
        y = mem - 1
        prefix = (salt + ":" + spec + ":").encode("utf-8")
        bits = int(bits)
        mask = ((-1 << (32 - bits)) & 0xFFFFFFFF) if 0 < bits < 32 else 0
        nonce = 0
        while nonce <= max_nonce:
            if deadline is not None and time.time() >= deadline:
                return None
            e = (g[0] ^ nonce) & 0xFFFFFFFF
            t = (g[1] ^ (nonce >> 32) ^ 2654435769) & 0xFFFFFFFF
            r = (g[2] ^ rounds) & 0xFFFFFFFF
            c = (g[3] ^ g[7]) & 0xFFFFFFFF
            for n in range(rounds):
                mw = v[(e ^ r) & y]
                a = prog[n & 7]
                if a == 0:
                    e = (_rotl((e + mw) & 0xFFFFFFFF, 5) ^ t) & 0xFFFFFFFF
                    t = (_rotl((t ^ mw) & 0xFFFFFFFF, 11) + r) & 0xFFFFFFFF
                elif a == 1:
                    t = (_imul((t ^ mw) & 0xFFFFFFFF, 2246822507) + c) & 0xFFFFFFFF
                    r = _rotl((r + t) & 0xFFFFFFFF, 13)
                elif a == 2:
                    r = (_rotl(r ^ ((mw + n) & 0xFFFFFFFF), 9) + e) & 0xFFFFFFFF
                    c = _rotl((c ^ r) & 0xFFFFFFFF, 7)
                else:
                    c = (_imul((c + mw) & 0xFFFFFFFF, 3266489909) ^ e) & 0xFFFFFFFF
                    e = _rotl((e + c) & 0xFFFFFFFF, 17)
                o = e
                e = t
                t = r
                r = c
                c = (o ^ mw) & 0xFFFFFFFF
            dg = hashlib.sha256(
                prefix + ("%d:%08x:%08x:%08x:%08x"
                          % (nonce, e, t, r, c)).encode("utf-8")).digest()
            word0 = int.from_bytes(dg[:4], "big")
            if bits <= 0 or bits >= 32:
                ok = word0 == 0 if bits >= 32 else True
            else:
                ok = (word0 & mask) == 0
            if ok:
                return nonce
            nonce += 1
        return None

    def _pow_refresh(self):
        """428 POW_REQUIRED：GET /v1/ui/tick/a → 解题 → POST /v1/ui/tick/b。
        alg=v2 走 memory-hard v2（对齐 pow.worker），否则 SHA256(salt:nonce)。
        解题带 exp 截止；失败重取挑战一次。成功把 fc_pow 写入
        self._pow_cookie_full 并返回 True，失败写 self._pow_last_err。"""
        lock = getattr(self, "_pow_lock", None)
        if lock is None:
            lock = threading.Lock()
            self._pow_lock = lock
        # 预算不足时不做 POW：解题实测 11–53s（32 位盒子更慢），
        # 超预算硬解只会让前端转圈后超时，改为快速失败并给出可读原因。
        if self._call_left() < 45:
            # 现场解会超过前端超时：转后台解，本次快速失败给出可读原因
            self._pow_last_err = "pow_in_progress"
            self._start_pow_bg()
            return False
        with lock:
            api = (self.api or API_BASE).rstrip("/")
            host = (self.host or HOST).rstrip("/")
            hdrs = self._api_headers()
            hdrs["Origin"] = host
            hdrs["Referer"] = host + "/"
            hdrs["Accept"] = "application/json, text/plain, */*"
            if _to_text(self.cookie):
                hdrs["Cookie"] = self.cookie

            def _req(method, url, **kw):
                if self._android_okhttp is not None:
                    return self._android_request(
                        method, url, headers=hdrs, timeout=15,
                        json_body=kw.get("json"))
                if creq is not None and getattr(
                        self.s, "impersonate", None) is not None:
                    fn = self.s.get if method == "GET" else self.s.post
                    return fn(url, headers=hdrs, timeout=15,
                              verify=self.verify, **kw)
                if self.s is not None:
                    fn = self.s.get if method == "GET" else self.s.post
                    return fn(url, headers=hdrs, timeout=15,
                              verify=self.verify, **kw)
                if creq is not None:
                    fn = creq.get if method == "GET" else creq.post
                    return fn(url, headers=hdrs, timeout=15,
                              verify=self.verify, impersonate="chrome", **kw)
                if requests:
                    fn = requests.get if method == "GET" else requests.post
                    return fn(url, headers=hdrs, timeout=15,
                              verify=self.verify, **kw)
                return None

            self._pow_last_err = ""
            last_err = ""
            try:
                # 失败重取挑战一次：解题撞 exp / tick 暂态 400 时换新 challenge 再试
                for _attempt in range(2):
                    r = _req("GET", api + "/v1/ui/tick/a")
                    r = self._webview_if_challenge(
                        "GET", api + "/v1/ui/tick/a", r,
                        headers=hdrs, timeout=15)
                    if r is None or getattr(r, "status_code", 0) != 200:
                        last_err = "tick_a_%s" % getattr(r, "status_code", 0)
                        continue
                    ch = r.json()
                    if not isinstance(ch, dict) or "bits" not in ch:
                        last_err = "tick_a_bad_json"
                        continue
                    bits = int(ch["bits"])
                    salt = str(ch.get("salt") or "")
                    alg = _to_text(ch.get("alg") or "")
                    spec = _to_text(ch.get("spec") or "")
                    # 解题截止：exp 前 5s 停，防解完即过期（TTL 实测 120s）
                    deadline = None
                    try:
                        exp_i = int(ch.get("exp") or 0)
                        if exp_i > 0:
                            deadline = exp_i - 5
                            if time.time() >= deadline:
                                last_err = "exp_expired"
                                continue
                    except Exception:
                        pass
                    nonce = None
                    if alg == "v2" and spec:
                        nonce = self._pow_solve_v2(
                            salt, spec, bits, deadline=deadline)
                        if nonce is None:
                            last_err = "solve_v2_fail"
                            continue
                    else:
                        prefix = (salt + ":").encode("utf-8")
                        for cand in range(30000000):
                            if deadline is not None \
                                    and time.time() >= deadline:
                                break
                            h = hashlib.sha256(
                                prefix + str(cand).encode("utf-8")).digest()
                            full, rem = divmod(bits, 8)
                            if ((not full or h[:full] == b"\x00" * full)
                                    and (not rem
                                         or (h[full] >> (8 - rem)) == 0)):
                                nonce = cand
                                break
                        if nonce is None:
                            last_err = "solve_sha_fail"
                            continue
                    payload = {
                        "challenge": ch.get("challenge"),
                        "salt": salt,
                        "bits": bits,
                        "exp": ch.get("exp"),
                        "sig": ch.get("sig"),
                        "nonce": nonce,
                    }
                    if ch.get("alg") is not None:
                        payload["alg"] = ch.get("alg")
                    if ch.get("spec") is not None:
                        payload["spec"] = ch.get("spec")
                    r2 = _req("POST", api + "/v1/ui/tick/b", json=payload)
                    r2 = self._webview_if_challenge(
                        "POST", api + "/v1/ui/tick/b", r2,
                        headers=hdrs, timeout=15, json_body=payload)
                    if r2 is None or getattr(r2, "status_code", 0) \
                            not in (200, 204):
                        last_err = "tick_b_%s" % getattr(r2, "status_code", 0)
                        continue
                    token = None
                    try:
                        token = r2.cookies.get("fc_pow")
                    except Exception:
                        token = None
                    if not token:
                        sc = _to_text(
                            (getattr(r2, "headers", None) or {}).get(
                                "Set-Cookie") or "")
                        m = re.search(r"fc_pow=([^;,\s]+)", sc)
                        if m:
                            token = m.group(1)
                    if not token:
                        try:
                            if self.s is not None:
                                token = self.s.cookies.get("fc_pow")
                        except Exception:
                            token = None
                    if not token:
                        last_err = "no_fc_pow"
                        continue
                    self._pow_cookie_full = "fc_pow=" + token
                    self._pow_last_err = ""
                    # 按服务端 Max-Age 落盘（实测 1800s）：本次解题 5–50s，
                    # 盒子重建实例/重启后不再重复解题
                    ttl = 1500
                    try:
                        sc = _to_text(
                            (getattr(r2, "headers", None) or {}).get(
                                "Set-Cookie") or "")
                        m = re.search(r"Max-Age=(\d+)", sc, re.I)
                        if m:
                            ttl = int(m.group(1))
                    except Exception:
                        pass
                    self._save_pow_session(self._pow_cookie_full, ttl)
                    return True
                self._pow_last_err = last_err or "unknown"
                return False
            except Exception as e:
                self._pow_last_err = "exc_%s" % type(e).__name__
                return False

    def _merge_pow_cookie(self, hdrs):
        """把已求解的 fc_pow 并入请求 Cookie 头（显式 Cookie 会盖掉会话 jar）。"""
        full = _to_text(getattr(self, "_pow_cookie_full", "") or "")
        if not full:
            return hdrs
        out = dict(hdrs or {})
        ck = _to_text(out.get("Cookie") or "")
        if "fc_pow=" in ck:
            out["Cookie"] = re.sub(r"fc_pow=[^;]*", full, ck)
        else:
            out["Cookie"] = (ck + "; " if ck else "") + full
        return out

    @staticmethod
    def _captcha_data_bytes(s):
        """data URI / 裸 base64 → bytes；失败回 b\"\"。"""
        t = _to_text(s or "")
        if "," in t:
            t = t.split(",", 1)[1]
        t = re.sub(r"\s+", "", t)
        if not t:
            return b""
        try:
            return base64.b64decode(t)
        except Exception:
            return b""

    @staticmethod
    def _captcha_luma(master_bytes, tile_bytes):
        """解码拼图两图 → (W,H,master_lum,tw,th,tile_lum,tile_alpha)。
        PIL 优先；OK/Chaquopy 常无 Pillow，用 Android Bitmap 兜底，
        否则 428 CAPTCHA_REQUIRED 在盒子上永远解不开。"""
        try:
            from PIL import Image
            import io as _io
            master = Image.open(_io.BytesIO(master_bytes)).convert("RGB")
            tile = Image.open(_io.BytesIO(tile_bytes)).convert("RGBA")
            W, H = master.size
            tw, th = tile.size
            if W <= 0 or H <= 0 or tw <= 0 or th <= 0:
                return None
            mp = master.load()
            tp = tile.load()
            ml = [0.0] * (W * H)
            for y in range(H):
                row = y * W
                for x in range(W):
                    p = mp[x, y]
                    ml[row + x] = (p[0] + p[1] + p[2]) / 3.0
            tl = [0.0] * (tw * th)
            ta = [0] * (tw * th)
            for y in range(th):
                row = y * tw
                for x in range(tw):
                    p = tp[x, y]
                    tl[row + x] = (p[0] + p[1] + p[2]) / 3.0
                    ta[row + x] = p[3]
            return W, H, ml, tw, th, tl, ta
        except Exception:
            pass
        try:
            from android.graphics import BitmapFactory
            mb = BitmapFactory.decodeByteArray(
                master_bytes, 0, len(master_bytes))
            tb = BitmapFactory.decodeByteArray(
                tile_bytes, 0, len(tile_bytes))
            if mb is None or tb is None:
                return None
            W = int(mb.getWidth())
            H = int(mb.getHeight())
            tw = int(tb.getWidth())
            th = int(tb.getHeight())
            if W <= 0 or H <= 0 or tw <= 0 or th <= 0:
                return None
            mpx = [0] * (W * H)
            tpx = [0] * (tw * th)
            mb.getPixels(mpx, 0, W, 0, 0, W, H)
            tb.getPixels(tpx, 0, tw, 0, 0, tw, th)
            ml = [(((v >> 16) & 255) + ((v >> 8) & 255)
                   + (v & 255)) / 3.0 for v in mpx]
            tl = [(((v >> 16) & 255) + ((v >> 8) & 255)
                   + (v & 255)) / 3.0 for v in tpx]
            ta = [((v >> 24) & 255) for v in tpx]
            return W, H, ml, tw, th, tl, ta
        except Exception:
            return None

    @staticmethod
    def _captcha_solve_x(master_bytes, tile_bytes, tile_y):
        """拼图缺口左缘 x：tile alpha 不透明区在 master 上的边缘不连续打分。

        实测 cap/b 的 x=前端拖拽后的 tile 左边缘、y=tile_y；challenge.tile_x
        不是答案。score = -窗口暗度 + 2*内外缘亮度差 - 0.5*|窗口-tile均值|。"""
        if not master_bytes or not tile_bytes:
            return None
        try:
            data = Spider._captcha_luma(master_bytes, tile_bytes)
        except Exception:
            return None
        if not data:
            return None
        try:
            W, H, ml, tw, th, tl, ta = data
            opaque = [(x, y) for y in range(th) for x in range(tw)
                      if ta[y * tw + x] > 128]
            if not opaque:
                opaque = [(x, y) for y in range(0, th, 2)
                          for x in range(0, tw, 2)]
            if not opaque:
                return None
            ty = int(tile_y or 0)
            t_mean = sum(tl[y * tw + x] for x, y in opaque) / len(opaque)
            oset = set(opaque)
            best = None
            for x0 in range(0, max(1, W - tw + 1)):
                inner = []
                outer = []
                for x, y in opaque:
                    mx, my = x0 + x, ty + y
                    if 0 <= mx < W and 0 <= my < H:
                        inner.append(ml[my * W + mx])
                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        nx, ny = x + dx, y + dy
                        if (nx, ny) in oset:
                            continue
                        ox, oy = x0 + nx, ty + ny
                        if 0 <= ox < W and 0 <= oy < H:
                            outer.append(ml[oy * W + ox])
                if not inner or not outer:
                    continue
                m = sum(inner) / len(inner)
                e = abs(m - sum(outer) / len(outer))
                score = -m + e * 2.0 - abs(m - t_mean) * 0.5
                if best is None or score > best[0]:
                    best = (score, x0)
            if best is None:
                return None
            return int(best[1])
        except Exception:
            return None

    def _captcha_refresh(self):
        """428 CAPTCHA_REQUIRED：GET /v1/ui/cap/a → 图解缺口 → POST /v1/ui/cap/b。
        成功把 fc_hpass 并入 self.cookie 并返回 True；失败写 _captcha_last_err。"""
        lock = getattr(self, "_captcha_lock", None)
        if lock is None:
            lock = threading.Lock()
            self._captcha_lock = lock
        with lock:
            api = (self.api or API_BASE).rstrip("/")
            host = (self.host or HOST).rstrip("/")
            hdrs = self._api_headers()
            hdrs["Origin"] = host
            hdrs["Referer"] = host + "/"
            hdrs["Accept"] = "application/json, text/plain, */*"
            hdrs["Content-Type"] = "application/json"
            if _to_text(self.cookie):
                hdrs["Cookie"] = self.cookie

            def _req(method, url, **kw):
                if self._android_okhttp is not None:
                    return self._android_request(
                        method, url, headers=hdrs, timeout=15,
                        json_body=kw.get("json"))
                if creq is not None and getattr(
                        self.s, "impersonate", None) is not None:
                    fn = self.s.get if method == "GET" else self.s.post
                    return fn(url, headers=hdrs, timeout=15,
                              verify=self.verify, **kw)
                if self.s is not None:
                    fn = self.s.get if method == "GET" else self.s.post
                    return fn(url, headers=hdrs, timeout=15,
                              verify=self.verify, **kw)
                if creq is not None:
                    fn = creq.get if method == "GET" else creq.post
                    return fn(url, headers=hdrs, timeout=15,
                              verify=self.verify, impersonate="chrome", **kw)
                if requests:
                    fn = requests.get if method == "GET" else requests.post
                    return fn(url, headers=hdrs, timeout=15,
                              verify=self.verify, **kw)
                return None

            self._captcha_last_err = ""
            last_err = ""
            try:
                # 失败重取挑战一次（id 一次性 / CAPTCHA_FAILED 后作废）
                for _attempt in range(2):
                    r = _req("GET", api + "/v1/ui/cap/a")
                    r = self._webview_if_challenge(
                        "GET", api + "/v1/ui/cap/a", r,
                        headers=hdrs, timeout=15)
                    if r is None or getattr(r, "status_code", 0) != 200:
                        st = getattr(r, "status_code", 0)
                        if st == 429:
                            last_err = "cap_a_cooldown"
                        else:
                            last_err = "cap_a_%s" % st
                        continue
                    try:
                        ch = r.json()
                    except Exception:
                        last_err = "cap_a_bad_json"
                        continue
                    if not isinstance(ch, dict) or not ch.get("id"):
                        last_err = "cap_a_no_id"
                        continue
                    master_b = self._captcha_data_bytes(ch.get("master_image"))
                    tile_b = self._captcha_data_bytes(ch.get("tile_image"))
                    try:
                        tile_y = int(ch.get("tile_y") or 0)
                    except Exception:
                        tile_y = 0
                    x = self._captcha_solve_x(master_b, tile_b, tile_y)
                    if x is None:
                        last_err = "solve_fail"
                        continue
                    payload = {
                        "id": _to_text(ch.get("id") or ""),
                        "x": int(x),
                        "y": int(tile_y),
                        # 前端为 pointerdown→up 真实时长；2500ms 沙箱实测 200
                        "duration_ms": 2500,
                    }
                    r2 = _req("POST", api + "/v1/ui/cap/b", json=payload)
                    r2 = self._webview_if_challenge(
                        "POST", api + "/v1/ui/cap/b", r2,
                        headers=hdrs, timeout=15, json_body=payload)
                    if r2 is None or getattr(r2, "status_code", 0) \
                            not in (200, 204):
                        st = getattr(r2, "status_code", 0)
                        if st == 429:
                            last_err = "cap_b_cooldown"
                        elif st == 400:
                            last_err = "cap_b_fail"
                        else:
                            last_err = "cap_b_%s" % st
                        continue
                    token = None
                    try:
                        token = r2.cookies.get("fc_hpass")
                    except Exception:
                        token = None
                    if not token:
                        sc = _to_text(
                            (getattr(r2, "headers", None) or {}).get(
                                "Set-Cookie") or "")
                        m = re.search(r"fc_hpass=([^;,\s]+)", sc)
                        if m:
                            token = m.group(1)
                    if not token:
                        try:
                            if self.s is not None:
                                token = self.s.cookies.get("fc_hpass")
                        except Exception:
                            token = None
                    if not token:
                        last_err = "no_fc_hpass"
                        continue
                    self.cookie = self._merge_auth_cookie(
                        self.cookie, "fc_hpass=" + token)
                    self._captcha_last_err = ""
                    return True
                self._captcha_last_err = last_err or "unknown"
                return False
            except Exception as e:
                self._captcha_last_err = "exc_%s" % type(e).__name__
                return False

    @staticmethod
    def _merge_auth_cookie(old, new):
        """按 Cookie 名合并登录后的会话，替换同名过期值。"""
        pairs = {}
        for text in (old, new):
            for part in _to_text(text).split(";"):
                if "=" not in part:
                    continue
                key, value = part.split("=", 1)
                key = key.strip()
                if key:
                    pairs[key] = value.strip()
        return "; ".join("%s=%s" % (k, v) for k, v in pairs.items())

    def _load_wv_session(self):
        """跨重启恢复 CF 会话（cf_clearance + 挑战 UA）；失败静默，走正常挑战。"""
        try:
            with open(WV_SESSION_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            cookie = _to_text((data or {}).get("cookie") or "")
            ua = _to_text((data or {}).get("ua") or "")
            if "cf_clearance=" in cookie and ua:
                self.cookie = cookie
                self._webview_ua = ua
        except Exception:
            pass

    def _save_wv_session(self):
        """挑战成功后原子落盘 CF 会话；缺 cf_clearance 或 UA 不写。"""
        try:
            cookie = _to_text(self.cookie or "")
            ua = _to_text(self._webview_ua or "")
            if "cf_clearance=" not in cookie or not ua:
                return
            tmp = WV_SESSION_FILE + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump({"cookie": cookie, "ua": ua,
                           "ts": int(time.time())}, f, ensure_ascii=False)
            os.replace(tmp, WV_SESSION_FILE)
        except Exception:
            pass

    def _load_pow_session(self):
        """跨实例/跨重启恢复 fc_pow：单次解题实测 5–50s，盒子更慢。"""
        now = time.time()
        with _MOD_PROBE_LOCK:
            cookie = _to_text(_MOD_POW.get("cookie") or "")
            exp = float(_MOD_POW.get("exp") or 0)
        if cookie and exp > now + 5:
            self._pow_cookie_full = cookie
            return
        try:
            with open(POW_SESSION_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            cookie = _to_text((data or {}).get("cookie") or "")
            exp = float((data or {}).get("exp") or 0)
            if cookie and exp > now + 5:
                self._pow_cookie_full = cookie
                with _MOD_PROBE_LOCK:
                    _MOD_POW["cookie"] = cookie
                    _MOD_POW["exp"] = exp
        except Exception:
            pass

    def _save_pow_session(self, cookie, ttl=1500):
        """落盘 fc_pow（带服务端 Max-Age）：30 分钟内免重复解题。"""
        cookie = _to_text(cookie or "")
        if not cookie:
            return
        exp = time.time() + max(60, _safe_int(ttl, 1500))
        with _MOD_PROBE_LOCK:
            _MOD_POW["cookie"] = cookie
            _MOD_POW["exp"] = exp
        try:
            tmp = POW_SESSION_FILE + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump({"cookie": cookie, "exp": exp}, f,
                          ensure_ascii=False)
            os.replace(tmp, POW_SESSION_FILE)
        except Exception:
            pass

    def _auth_refresh(self):
        """401 登录要求：POST /v1/auth/login，会话 Cookie 写入 Session 与显式 Cookie。"""
        if not self.auth_username or not self.auth_password:
            return False
        if time.time() < self._auth_block_until:
            return False
        with self._auth_lock:
            if time.time() < self._auth_block_until:
                return False
            host = (self.host or HOST).rstrip("/")
            hdrs = self._api_headers()
            hdrs["Accept"] = "application/json"
            hdrs.update({"Content-Type": "application/json",
                         "Origin": host, "Referer": host + "/"})
            if _to_text(self.cookie):
                hdrs["Cookie"] = self.cookie
            kwargs = {"headers": hdrs, "timeout": 15, "verify": self.verify,
                      "json": {"username": self.auth_username,
                               "password": self.auth_password}}
            try:
                if self._android_okhttp is not None:
                    r = self._android_request(
                        "POST", (self.api or API_BASE).rstrip("/")
                        + "/v1/auth/login", headers=hdrs, timeout=15,
                        json_body=kwargs["json"])
                elif self.s is not None:
                    r = self.s.post((self.api or API_BASE).rstrip("/")
                                    + "/v1/auth/login", **kwargs)
                elif creq is not None:
                    r = creq.post((self.api or API_BASE).rstrip("/")
                                  + "/v1/auth/login", impersonate="chrome",
                                  **kwargs)
                elif requests:
                    r = requests.post((self.api or API_BASE).rstrip("/")
                                      + "/v1/auth/login", **kwargs)
                else:
                    return False
                login_url = (self.api or API_BASE).rstrip("/") + "/v1/auth/login"
                r = self._webview_if_challenge(
                    "POST", login_url, r, headers=hdrs, timeout=15,
                    json_body=kwargs["json"])
                # 登录撞 428 CAPTCHA_REQUIRED：过拼图后带新 Cookie 重登一次
                if getattr(r, "status_code", 0) == 428:
                    code428 = ""
                    try:
                        jd = r.json()
                        if isinstance(jd, dict):
                            code428 = _to_text(jd.get("code") or "")
                    except Exception:
                        pass
                    if code428 == "CAPTCHA_REQUIRED" and self._captcha_refresh():
                        if _to_text(self.cookie):
                            hdrs["Cookie"] = self.cookie
                            kwargs["headers"] = hdrs
                        if self._android_okhttp is not None:
                            r = self._android_request(
                                "POST", login_url, headers=hdrs, timeout=15,
                                json_body=kwargs["json"])
                        elif self.s is not None:
                            r = self.s.post(login_url, **kwargs)
                        elif creq is not None:
                            r = creq.post(login_url, impersonate="chrome",
                                          **kwargs)
                        elif requests:
                            r = requests.post(login_url, **kwargs)
                        r = self._webview_if_challenge(
                            "POST", login_url, r, headers=hdrs, timeout=15,
                            json_body=kwargs["json"])
                st = getattr(r, "status_code", 0)
                if st not in (200, 204):
                    err = ""
                    try:
                        jd = r.json()
                        if isinstance(jd, dict):
                            err = _to_text(
                                jd.get("code") or jd.get("error") or "")
                    except Exception:
                        pass
                    self._auth_last_err = err or ("http_%s" % st)
                    # 封号重试无意义：冷却 600s；其余仍 60s
                    low = self._auth_last_err.lower()
                    if "account_blocked" in low or "suspend" in low \
                            or "banned" in low:
                        self._auth_block_until = time.time() + 600
                    else:
                        self._auth_block_until = time.time() + 60
                    return False
                if r.status_code == 200:
                    data = r.json()
                    if isinstance(data, dict) and data.get("error"):
                        self._auth_last_err = _to_text(
                            data.get("code") or data.get("error")
                            or "login_error")
                        self._auth_block_until = time.time() + 60
                        return False
                jars = [getattr(r, "cookies", None)]
                if self._android_okhttp is None and self.s is not None:
                    jars.append(getattr(self.s, "cookies", None))
                pairs = {}
                for jar in jars:
                    try:
                        pairs.update(jar.get_dict())
                    except Exception:
                        pass
                if pairs:
                    cookie = "; ".join("%s=%s" % (k, v)
                                       for k, v in pairs.items())
                    self.cookie = self._merge_auth_cookie(self.cookie, cookie)
                    self._save_wv_session()
                self._auth_block_until = 0.0
                self._auth_last_err = ""
                return True
            except Exception:
                if not _to_text(getattr(self, "_auth_last_err", "") or ""):
                    self._auth_last_err = "auth_exc"
                self._auth_block_until = time.time() + 60
                return False

    def _begin_call(self, budget):
        """设置本次前端调用的总时间预算（秒）；0 表示不限制。"""
        self._call_until = (time.time() + float(budget)) if budget else 0.0

    def _call_left(self):
        """剩余预算（秒）；未设置预算或后台线程返回大值。"""
        if getattr(self._diag_local, "unbounded", False):
            return 1e9
        if not self._call_until:
            return 1e9
        return self._call_until - time.time()

    def _start_pow_bg(self):
        """后台解 POW：盒子现场解需 11–53s（更慢），会拖垮首点，
        改为后台完成后落盘，用户下次进入直接复用 fc_pow。"""
        try:
            t = getattr(self, "_pow_bg", None)
            if t is not None and t.is_alive():
                return
            def _run():
                try:
                    self._diag_local.unbounded = True
                    self._pow_refresh()
                except Exception:
                    pass
                finally:
                    self._diag_local.unbounded = False
            th = threading.Thread(target=_run)
            th.daemon = True
            self._pow_bg = th
            th.start()
        except Exception:
            pass

    def _pow_exp(self):
        try:
            with _MOD_PROBE_LOCK:
                return float(_MOD_POW.get("exp") or 0)
        except Exception:
            return 0.0

    def _start_cf_bg(self):
        """后台做一次 CF 挑战（纯为了拿 cf_clearance），不占前端预算。"""
        try:
            t = getattr(self, "_cf_bg", None)
            if t is not None and t.is_alive():
                return
            def _run():
                try:
                    self._diag_local.unbounded = True
                    self._http_get(
                        self._api_base() + "/v1/ui/s/n",
                        {"class": "av", "limit": 1, "page": 1},
                        timeout=20)
                except Exception:
                    pass
                finally:
                    self._diag_local.unbounded = False
            th = threading.Thread(target=_run)
            th.daemon = True
            self._cf_bg = th
            th.start()
        except Exception:
            pass

    def _pow_prewarm(self):
        """POW 会话缺失/临近过期（<5min）时后台预解。
        原先只有撞到 428 才解，用户一进分类就空白；提前解好后，
        分类/详情首点直接带 fc_pow 命中，不再「有时能打开有时打不开」。
        注意：解题是纯 Python 计算（11–53s，32 位盒子更慢）且抢 GIL，
        必须**延后**几秒启动，否则会和首屏渲染抢 CPU，页面一卡一卡的。"""
        try:
            now = time.time()
            cookie = _to_text(getattr(self, "_pow_cookie_full", "") or "")
            if cookie and "fc_pow=" in cookie and self._pow_exp() > now + 300:
                return
            t = getattr(self, "_pow_bg", None)
            if t is not None and t.is_alive():
                return
            if now < float(getattr(self, "_pow_prewarm_at", 0) or 0):
                return       # 已经排过一次，别每次进首页都排
            delay = 6.0 if _dev_low() else 2.0
            self._pow_prewarm_at = now + delay

            def _later():
                self._pow_prewarm_at = 0.0
                try:
                    self._start_pow_bg()
                except Exception:
                    pass

            th = threading.Timer(delay, _later)
            th.daemon = True
            th.start()
        except Exception:
            pass

    def _wait_pow_bg(self, limit=6.0):
        """等后台 POW 解题，最多 limit 秒且保留 2.5s 收尾预算。
        完成且令牌已更新返回 True（调用方带新 Cookie 重试一次）。"""
        t = getattr(self, "_pow_bg", None)
        if t is None:
            return False
        try:
            if not t.is_alive():
                cookie = _to_text(getattr(self, "_pow_cookie_full", "") or "")
                return bool(cookie and "fc_pow=" in cookie)
        except Exception:
            return False
        wait = min(float(limit), max(0.0, self._call_left() - 2.5))
        if wait < 1.0:
            return False
        end = time.time() + wait
        while time.time() < end:
            try:
                t.join(min(0.5, max(0.05, end - time.time())))
            except Exception:
                break
            if not t.is_alive():
                break
        cookie = _to_text(getattr(self, "_pow_cookie_full", "") or "")
        return bool(cookie and "fc_pow=" in cookie)

    def _pow_maybe_renew(self):
        """成功请求后顺手续 POW：剩不到 5 分钟就后台换新，别等用户撞过期。"""
        try:
            cookie = _to_text(getattr(self, "_pow_cookie_full", "") or "")
            if not cookie or "fc_pow=" not in cookie:
                return
            if self._pow_exp() - time.time() > 300:
                return
            self._pow_prewarm()
        except Exception:
            pass

    def _http_get(self, url, params=None, headers=None, timeout=None,
                  as_json=True):
        """GET url → dict/list（失败返回 {} / []）。
        OK/Chaquopy 优先宿主原生 OkHttp；PC 优先 curl_cffi TLS 指纹，
        无指纹用 okhttp 头，403/HTML 再换头重试一次。
        428 CAPTCHA_REQUIRED：自动 cap/a+图解+cap/b 换 fc_hpass 后重试一次。
        428 POW_REQUIRED：自动 tick/a+tick/b 换 fc_pow 后重试一次。
        401 LOGIN_REQUIRED：有账号配置时自动登录并携带新会话重试一次。"""
        t = timeout or self.timeout
        left = self._call_left()
        if left <= 1.0:
            # 预算已耗尽：不再发起新请求，直接快速失败（盒子端避免转圈）
            self._diag_local.error = "budget_exhausted"
            return {}
        t = min(t, max(1.5, left))
        self._diag_local.error = ""
        self._diag_local.webview_error = ""
        self._diag_local.url = url
        base = self._api_headers()
        if _to_text(self.cookie):
            base["Cookie"] = self.cookie
        if headers:
            base.update(headers)
        base = self._merge_pow_cookie(base)
        attempts_plan = [base]
        if self._has_impersonate():
            alt = dict(LIST_HEADERS_PLAIN)
        else:
            alt = {"User-Agent": "Mozilla/5.0", "Accept": "application/json"}
        if _to_text(self.cookie):
            alt["Cookie"] = self.cookie
        if headers:
            alt.update(headers)
        alt = self._merge_pow_cookie(alt)
        # 预算紧（详情/分类后半程）不再换第二套头重打：两套头 = 两次往返，
        # 盒子上直接转圈到客户端超时；留给兜底更有用。
        if alt != base and self._call_left() > 12.0:
            attempts_plan.append(alt)

        auth_done = False

        def _do(hdrs):
            nonlocal auth_done
            hdrs = dict(hdrs)
            pow_done = False
            pow_waited = False
            captcha_done = False
            # range 多留 1 次：428 解题 continue 后仍要有一次真正重试
            #（HTTP_RETRY=1 时原 range(2) 若第 2 次才 428，解题后循环已尽）
            for i in range(HTTP_RETRY + 2):
                try:
                    if self._android_okhttp is not None:
                        r = self._android_request(
                            "GET", url, params=params or {}, headers=hdrs,
                            timeout=t)
                    elif creq is not None and getattr(
                            self.s, "impersonate", None) is not None:
                        r = self.s.get(url, params=params or {}, headers=hdrs,
                                       timeout=t, verify=self.verify)
                    elif self.s is not None:
                        r = self.s.get(url, params=params or {}, headers=hdrs,
                                       timeout=t, verify=self.verify)
                    elif creq is not None:
                        r = creq.get(url, params=params or {}, headers=hdrs,
                                     timeout=t, verify=self.verify,
                                     impersonate="chrome")
                    elif requests:
                        r = requests.get(url, params=params or {}, headers=hdrs,
                                         timeout=t, verify=self.verify)
                    else:
                        return None, "no http backend"
                    r = self._webview_if_challenge(
                        "GET", url, r, params=params or {},
                        headers=hdrs, timeout=t)
                    if r.status_code in HTTP_RETRY_STATUS and i < HTTP_RETRY:
                        time.sleep(HTTP_RETRY_DELAY)
                        continue
                    # 428：CAPTCHA_REQUIRED 拼图 / POW_REQUIRED 解题，各只解一次
                    if r.status_code == 428:
                        code = ""
                        try:
                            jd = r.json()
                            if isinstance(jd, dict):
                                code = _to_text(jd.get("code") or "")
                        except Exception:
                            pass
                        text428 = _to_text(
                            getattr(r, "text", "") or "")
                        if not code:
                            if "CAPTCHA_REQUIRED" in text428:
                                code = "CAPTCHA_REQUIRED"
                            elif "POW_REQUIRED" in text428:
                                code = "POW_REQUIRED"
                        if code == "CAPTCHA_REQUIRED":
                            if not captcha_done and self._captcha_refresh():
                                captcha_done = True
                                if _to_text(self.cookie):
                                    hdrs["Cookie"] = self.cookie
                                hdrs = self._merge_pow_cookie(hdrs)
                                continue
                            captcha_done = True
                            last_err = _to_text(
                                getattr(self, "_captcha_last_err", "") or "")
                            return None, (
                                "captcha_required:" + last_err
                                if last_err else "captcha_required")
                        if code == "POW_REQUIRED":
                            if not pow_done and self._pow_refresh():
                                pow_done = True
                                hdrs = self._merge_pow_cookie(hdrs)
                                continue
                            # 后台解题在跑（预解/上次触发）：本次有限等待，
                            # 拿到新令牌就地重试一次——分类/详情不再因 POW
                            # 过期整栏空白，也不需要用户退出去再进一次。
                            if not pow_done and not pow_waited:
                                pow_waited = True
                                if self._wait_pow_bg(6.0):
                                    pow_done = True
                                    hdrs = self._merge_pow_cookie(hdrs)
                                    continue
                            last_err = _to_text(
                                getattr(self, "_pow_last_err", "") or "")
                            return None, ("pow_required:" + last_err
                                          if last_err else "pow_required")
                        # 其它 428 code：带回 code 便于诊断
                        return None, ("captcha_428:" + code
                                      if code else "captcha_428")
                    # IP 触发限额后上游要求登录；登录成功更新 Cookie 后重试。
                    if r.status_code == 401:
                        code = ""
                        try:
                            jd = r.json()
                            if isinstance(jd, dict):
                                code = _to_text(jd.get("code") or "")
                        except Exception:
                            pass
                        if code in ("IP_LOGIN_REQUIRED", "LOGIN_REQUIRED") \
                                and not auth_done:
                            auth_done = True
                            if self._auth_refresh():
                                if _to_text(self.cookie):
                                    hdrs["Cookie"] = self.cookie
                                hdrs = self._merge_pow_cookie(hdrs)
                                continue
                        last_auth = _to_text(
                            getattr(self, "_auth_last_err", "") or "")
                        return None, ("login_required:" + last_auth
                                      if last_auth else "login_required")
                    # 429：不重试（对齐网页），按请求独立失败，不设全局冷却
                    #（全局冷却会级联打空首页全部分类，见 v1.7.8）
                    if r.status_code == 429:
                        return None, "rate_limited_429"
                    # 403 ACCOUNT_BLOCKED（封号）≠ CF 挑战页，单独标出
                    if r.status_code == 403:
                        code403 = ""
                        try:
                            jd = r.json()
                            if isinstance(jd, dict):
                                code403 = _to_text(jd.get("code") or "")
                        except Exception:
                            pass
                        if code403 == "ACCOUNT_BLOCKED":
                            return None, "account_blocked"
                    # Cloudflare 挑战页 / 非 JSON：换头重试信号
                    ctype = _to_text(
                        (getattr(r, "headers", None) or {}).get(
                            "Content-Type") or "").lower()
                    if r.status_code == 403 or ctype.startswith("text/html"):
                        return None, "cf_or_html_%s" % r.status_code
                    if not as_json:
                        return {"status_code": r.status_code,
                                "text": getattr(r, "text", "") or ""}, ""
                    try:
                        data = r.json()
                    except Exception as e:
                        return None, _to_text(e) or "bad_json"
                    if isinstance(data, dict):
                        if data:
                            return data, ""
                        # 200+{} 空对象：按失败写 error，防静默白屏
                        return None, "empty_json"
                    if isinstance(data, list):
                        return {"items": data}, ""
                    # JSON null/标量不是合法载荷
                    return None, "empty_json"
                except Exception as e:
                    if i < HTTP_RETRY:
                        time.sleep(HTTP_RETRY_DELAY)
                        continue
                    return None, _to_text(e) or type(e).__name__
            return None, "retries_exhausted"

        errors = []
        for hdrs in attempts_plan:
            data, _err = _do(hdrs)
            if data is not None:
                self._diag_local.error = ""
                self._pow_maybe_renew()
                return data if isinstance(data, dict) else {}
            if _err and _err not in errors:
                errors.append(_err)
            # 429 为 IP 级限流，换请求头无意义：停止后续 attempts，限流期请求量减半
            if _err == "rate_limited_429":
                break
        web_error = _to_text(getattr(self._diag_local, "webview_error", ""))
        if web_error:
            errors.insert(0, "W:" + web_error)
        self._diag_local.error = " / ".join(errors)[:500] or "empty_response"
        return {}

    def _home_diagnostic(self, result, label):
        if (result or {}).get("list"):
            return result
        error = _to_text(getattr(self._diag_local, "error", ""))
        if not error:
            return result
        out = dict(result or {})
        # v1.9.1 诊断卡补全 vod 字段：客户端详情渲染需要 vod_play_from/
        # vod_play_url 等键，缺键会白屏；空播放串表示无源，错误在 remarks。
        msg = ("MSDA " + error)[:240]
        # v1.9.12：电视版出问题时先看环境——位数/堆/封面档位/WebView 内核
        # 决定了是解析问题还是盒子跑不动。这里只放环境，不放账号与 Cookie。
        try:
            dev = _dev_text()
        except Exception:
            dev = ""
        detail = (msg + (" | " + dev if dev else ""))[:400]
        out.update({
            "list": [{
                "vod_id": "diag:http",
                "vod_name": msg,
                "vod_pic": "",
                "vod_remarks": ("%s · %s" % (label, dev or error))[:160],
                "vod_content": detail,
                "vod_desc": detail,
                "vod_blurb": detail,
                "vod_actor": "",
                "vod_director": "",
                "vod_genre": "",
                "vod_year": "",
                "vod_tag": "",
                "vod_play_from": "",
                "vod_play_url": "",
            }],
            "page": 1, "pagecount": 1, "limit": 1, "total": 1,
        })
        return out

    def _base_alive(self, base, timeout=4.0):
        """域名连通性探测：拿到任意 <500 的 HTTP 响应即视为可连。
        超时默认 4s：黑洞代理 8s/次 × 2 域名会吃穿客户端首点预算。
        电视盒子上收紧到 3s（首页/分类只有 20–25s 总预算）。"""
        if self._android_okhttp is None and self.s is None:
            return False
        t = max(1.0, min(float(timeout or 4.0), self.timeout))
        try:
            if self._android_okhttp is not None:
                r = self._android_request(
                    "GET", base + "/", timeout=t,
                    allow_webview=False)
            else:
                r = self.s.get(base + "/", timeout=t,
                               verify=self.verify, allow_redirects=True)
            # 探测只判断连通性：403/HTML 同样证明域名存活，无需执行挑战。
            code = _safe_int(getattr(r, "status_code", 0), 0)
            return 0 < code < 500
        except Exception:
            return False

    def _probe_pick(self, bases, cur_idx, timeout=3.0):
        """并发探测域名，返回最先可用的下标（全失败 -1）。
        串行探 2 个黑洞域名 = 2×4s，盒子首点预算直接少掉三分之一；
        并发后总等待≈单次探测耗时。"""
        n = len(bases or [])
        if n <= 0:
            return -1
        if n == 1:
            return 0 if self._base_alive(bases[0], timeout) else -1
        order = [(cur_idx + i) % n for i in range(n)][:2]
        if self._android_okhttp is None:
            # PC 调试：curl_cffi/requests 的共享会话不保证多线程安全，
            # 串行探测即可（本机网络快，2 次的代价可忽略）
            for idx in order:
                if self._base_alive(bases[idx], timeout):
                    return idx
            return -1
        res = {}
        lock = threading.Lock()

        def _one(idx):
            ok = self._base_alive(bases[idx], timeout)
            with lock:
                res[idx] = ok

        ths = []
        for idx in order:
            th = threading.Thread(target=_one, args=(idx,))
            th.daemon = True
            th.start()
            ths.append(th)
        end = time.time() + float(timeout) + 1.2
        for th in ths:
            try:
                th.join(max(0.05, end - time.time()))
            except Exception:
                pass
        for idx in order:
            if res.get(idx):
                return idx
        # 并发那两路都失败时，再看剩下的域名（一般只有 2 个，不会走这里）
        for i in range(n):
            idx = (cur_idx + i) % n
            if idx in res:
                continue
            if self._base_alive(bases[idx], timeout):
                return idx
        return -1

    def _api_base(self):
        """数据 API 域名：首次使用探测；进程内 120s 复用探测结果。
        落盘偏好（30 分钟）命中时跳过探测，冷启动首屏不再等一轮探测。"""
        if not self._api_locked and not self._api_probed:
            self._api_probed = True
            now = time.time()
            with _MOD_PROBE_LOCK:
                if (_MOD_PROBE.get("api_done")
                        and now - float(_MOD_PROBE.get("ts") or 0)
                        < _MOD_PROBE_TTL):
                    idx = int(_MOD_PROBE.get("api_idx") or 0)
                    if 0 <= idx < len(self.apis):
                        self._api_idx = idx
                        self.api = self.apis[idx]
                    return self.api
                pref = _base_pref_pick("api")
                if pref and pref in self.apis:
                    self._api_idx = self.apis.index(pref)
                    self.api = pref
                    _MOD_PROBE["api_idx"] = self._api_idx
                    _MOD_PROBE["api_done"] = True
                    _MOD_PROBE["ts"] = now
                    return self.api
                j = self._probe_pick(self.apis, self._api_idx)
                if j >= 0:
                    self._api_idx = j
                    self.api = self.apis[j]
                    _MOD_PROBE["api_idx"] = j
                    _MOD_PROBE["api_done"] = True
                    _MOD_PROBE["ts"] = now
                    _base_pref_save("api", self.api)
        return self.api

    def _host_base(self):
        """站点前端域名：首次使用探测；进程内 120s 复用探测结果。"""
        if not self._host_locked and not self._host_probed:
            self._host_probed = True
            now = time.time()
            with _MOD_PROBE_LOCK:
                if (_MOD_PROBE.get("host_done")
                        and now - float(_MOD_PROBE.get("ts") or 0)
                        < _MOD_PROBE_TTL):
                    idx = int(_MOD_PROBE.get("host_idx") or 0)
                    if 0 <= idx < len(self.hosts):
                        self._host_idx = idx
                        self.host = self.hosts[idx]
                    return self.host
                pref = _base_pref_pick("host")
                if pref and pref in self.hosts:
                    self._host_idx = self.hosts.index(pref)
                    self.host = pref
                    _MOD_PROBE["host_idx"] = self._host_idx
                    _MOD_PROBE["host_done"] = True
                    _MOD_PROBE["ts"] = now
                    return self.host
                j = self._probe_pick(self.hosts, self._host_idx)
                if j >= 0:
                    self._host_idx = j
                    self.host = self.hosts[j]
                    _MOD_PROBE["host_idx"] = j
                    _MOD_PROBE["host_done"] = True
                    _MOD_PROBE["ts"] = now
                    _base_pref_save("host", self.host)
        return self.host

    def _base_failover(self, kind):
        """当前域名请求失败：切到另一个可连域名；显式 ext 锁定或全失败返回 ""。"""
        if kind == "api":
            if self._api_locked:
                return ""
            bases, cur = self.apis, self.api
        else:
            if self._host_locked:
                return ""
            bases, cur = self.hosts, self.host
        if len(bases) < 2:
            return ""
        start = bases.index(cur) if cur in bases else 0
        for n in range(1, len(bases)):
            base = bases[(start + n) % len(bases)]
            # 2.5s：这里是在用户请求里同步等，等太久不如早点走兜底
            if base != cur and self._base_alive(base, 2.5):
                if kind == "api":
                    self._api_idx = bases.index(base)
                    self.api = base
                else:
                    self._host_idx = bases.index(base)
                    self.host = base
                _base_pref_save(kind, base)
                return base
        return ""

    def _default_timeout(self):
        """列表/元数据单请求默认上限：低配盒子 8s、标准 12s。
        原来一律 20s——一次黑洞就把分类 25s 预算吃穿，表现就是转圈后空白。"""
        return 8.0 if _dev_low() else 12.0

    def _api_get(self, path, params=None, timeout=None):
        """GET API_BASE + path → data dict（FANZA 直接返回 JSON 本体）。"""
        if timeout is None:
            timeout = self._default_timeout()
        data = self._http_get(self._api_base() + path, params=params,
                              timeout=timeout)
        if not data:
            # 换域名只对「域名/连接」类故障有意义：429（IP 级限流）、
            # POW/CAPTCHA 挑战、CF 拦截、登录要求都跟域名无关，重打只是翻倍耗时
            err = _to_text(getattr(self._diag_local, "error", ""))
            if any(k in err for k in ("rate_limited_429", "pow_required",
                                      "captcha_required", "cf_or_html",
                                      "login_required", "account_blocked")):
                return {}
            alt = self._base_failover("api")
            if alt:
                data = self._http_get(alt + path, params=params,
                                      timeout=timeout)
        if not data:
            return {}
        # 兼容 {data:...} 包装与裸对象两种形态
        if "data" in data and len(data) <= 3:
            inner = data.get("data")
            if isinstance(inner, dict) and inner:
                return inner
            if isinstance(inner, list):
                return {"items": inner}
            # data 包装为 null/{} /标量：按失败写 diag，不再静默白屏
            if not _to_text(getattr(self._diag_local, "error", "")):
                self._diag_local.error = "empty_data_wrapper"
            return {}
        return data

    def _site_get(self, path, params=None, timeout=None):
        """GET HOST + path（预览/resolve 等站点相对接口）。"""
        if timeout is None:
            timeout = self._default_timeout()
        data = self._http_get(self._host_base() + path, params=params,
                              timeout=timeout)
        if not data:
            err = _to_text(getattr(self._diag_local, "error", ""))
            if any(k in err for k in ("rate_limited_429", "pow_required",
                                      "captcha_required", "cf_or_html",
                                      "login_required", "account_blocked")):
                return {}
            alt = self._base_failover("host")
            if alt:
                data = self._http_get(alt + path, params=params,
                                      timeout=timeout)
        return data

    def _site_get_raw(self, path, params=None, timeout=None):
        """GET HOST + path → {status_code, text}（不解析 JSON）。
        供需要 HTTP 状态码判定的调用方（如 _dmm_candidates 负缓存）。"""
        data = self._http_get(self._host_base() + path, params=params,
                              timeout=timeout, as_json=False)
        if not data:
            if "rate_limited_429" in _to_text(
                    getattr(self._diag_local, "error", "")):
                return {}
            alt = self._base_failover("host")
            if alt:
                data = self._http_get(alt + path, params=params,
                                      timeout=timeout, as_json=False)
        return data

    # ---------- work 对象 → vod item ----------
    @staticmethod
    def _work_duration(work):
        """时长取值：FANZA 不在 work 顶层给 duration_sec，而在 versions[] 里
        （网页端取法：当前版本 → 首个有值的版本）。统一返回秒，无值 0。"""
        if not isinstance(work, dict):
            return 0
        d = _safe_int(work.get("duration_sec"), 0)
        if d > 0:
            return d
        for v in work.get("versions") or []:
            if isinstance(v, dict):
                d = _safe_int(v.get("duration_sec"), 0)
                if d > 0:
                    return d
        return 0

    def _vid_meta_put(self, vid, meta):
        """写 vid→meta：先删后写保证键序=访问序（dict 保序，首键即最旧）；
        超 128 条淘汰最旧 1/4，防长会话浏览时无界增长。"""
        with self._cache_lock:
            self._vid_meta.pop(vid, None)
            self._vid_meta[vid] = meta
            if len(self._vid_meta) > 128:
                for _ in range(max(1, len(self._vid_meta) // 4)):
                    if not self._vid_meta:
                        break
                    self._vid_meta.pop(next(iter(self._vid_meta)), None)

    def _lru_put(self, cache, key, val, cap=256):
        """通用 LRU 写：先删后写（dict 保序，首键即最旧）；超 cap 淘汰最旧 1/4。"""
        with self._cache_lock:
            cache.pop(key, None)
            cache[key] = val
            if len(cache) > cap:
                for _ in range(max(1, len(cache) // 4)):
                    if not cache:
                        break
                    cache.pop(next(iter(cache)), None)

    # ---------- 详情预热（v1.9.13） ----------
    def _prefetch_n(self):
        """每次列表预热几部：低配盒子 8 部，标准 16 部。
        32 位小堆上多抓只会挤占封面解码和前端请求的带宽。"""
        return 8 if _dev_low() else 16

    def _prefetch_kick(self, items, force=False):
        """列表返回后投递预热（只排队，立刻返回，不发任何网络请求）。
        去重 + 60s 冷却：翻页/返回列表不会把同一批作品反复重抓。"""
        try:
            if self._pre_stop:
                return
            n = self._prefetch_n()
            vids = []
            for it in (items or []):
                if not isinstance(it, dict):
                    continue
                vid = _to_text(it.get("vod_id") or "")
                # 磁力专区/实体/诊断卡不走 work 接口，不预热
                if not vid or vid.startswith(("mb:", "ent:", "diag:")):
                    continue
                vids.append(vid)
                if len(vids) >= n:
                    break
            if not vids:
                return
            now = time.time()
            with self._pre_lock:
                fresh = []
                for vid in vids:
                    if not force and now - float(self._pre_seen.get(vid) or 0) < 60:
                        continue
                    self._pre_seen[vid] = now
                    fresh.append(vid)
                if len(self._pre_seen) > 400:
                    for k in list(self._pre_seen.keys())[:200]:
                        self._pre_seen.pop(k, None)
                if fresh:
                    # 当前这一页插到队首：用户点的多半是眼前这些；
                    # 之前翻过的旧页排后面，队列上限 32 条防无界堆积。
                    self._pre_q = fresh + self._pre_q
                    if len(self._pre_q) > 32:
                        del self._pre_q[32:]
                start = bool(self._pre_q) and not self._pre_run
                if start:
                    self._pre_run = True
            if start:
                th = threading.Thread(target=self._prefetch_worker)
                th.daemon = True
                th.start()
        except Exception:
            pass

    def _prefetch_worker(self):
        """后台预热 worker：串行按列表顺序抓 work + 磁链，写进正常缓存。
        线程内 unbounded，不占前端 20s 详情预算；总时长封顶 90s，
        免得慢网下长时间在后台空转抢带宽。"""
        self._diag_local.unbounded = True
        # 90s → 180s：低配盒子一页 8 条，work+磁链各含一次往返，
        # 90s 常常只热完前 3 条就收工，用户点第 6 张海报照样现抓。
        deadline = time.time() + 180.0
        while True:
            with self._pre_lock:
                if self._pre_stop or not self._pre_q or time.time() > deadline:
                    if self._pre_stop or time.time() > deadline:
                        self._pre_q = []
                    self._pre_run = False
                    return
                vid = self._pre_q.pop(0)
                evt = self._pre_evt.get(vid)
                if evt is None:
                    evt = threading.Event()
                    self._pre_evt[vid] = evt
            work = {}
            try:
                work = self._prefetch_work(vid)
            except Exception:
                work = {}
            finally:
                # work 一落缓存就放开详情等待：别让用户干等磁链
                try:
                    evt.set()
                except Exception:
                    pass
            try:
                self._prefetch_links(vid, work)
            except Exception:
                pass
            with self._pre_lock:
                self._pre_evt.pop(vid, None)

    def _prefetch_work(self, vid):
        """预热一部作品的 work（写 _work_cache），返回 work dict。"""
        if self._pre_stop:
            return {}
        cached = self._work_cache.get(vid)
        if cached and time.time() - cached[0] < float(self._work_ttl or 1800):
            return cached[1] or {}
        return self._get_work(vid, timeout=8.0, retry=False) or {}

    def _prefetch_links(self, vid, work=None):
        """预热一部作品的磁链（写 _magnets_cache）；缓存已命中就跳过。"""
        if self._pre_stop:
            return
        if not self.enable_magnet and not self.enable_offline_115:
            return      # 磁力/115 都关了就不抓链接，只留 work 正文
        meta = self._vid_meta.get(vid) or {}
        code = _to_text((work or {}).get("code") or "")
        if not code:
            cached = self._work_cache.get(vid)
            if cached:
                code = _to_text((cached[1] or {}).get("code") or "")
        code = code or _to_text(meta.get("number") or "")
        if not code:
            return
        hit = self._magnets_cache.get(code)
        if hit:
            ttl = float(hit[2]) if len(hit) > 2 else float(
                self._magnet_ttl or 1800)
            if time.time() - hit[0] < ttl:
                return
        rt = _to_text((work or {}).get("res_token") or "") \
            or _to_text(meta.get("res_token") or "")
        if not rt:
            rec = self._get_work_by_code(code, timeout=5.0) or {}
            rt = _to_text((rec or {}).get("res_token") or "")
        self._work_links(code, res_token=rt, timeout=8.0)

    def _prefetch_wait(self, vid, timeout=4.0):
        """该 vid 正在后台抓时等它（最多 timeout 秒），避免另起一路重复请求。
        只是排队还没轮到的不等——直接现场取更快。"""
        try:
            with self._pre_lock:
                evt = self._pre_evt.get(vid)
            if evt is not None:
                evt.wait(max(0.0, float(timeout)))
        except Exception:
            pass

    def _movie_item(self, m):
        if not isinstance(m, dict):
            return None
        mid = _to_text(m.get("id") or m.get("work_id") or "")
        if not mid:
            return None
        title = _to_text(m.get("title") or m.get("code") or "")
        number = _to_text(m.get("code") or "")
        pic = self._proxy_pic(_to_text(m.get("cover_url") or ""))
        date = _to_text(m.get("release_date") or "")
        playable = bool(m.get("playable"))
        has_source = bool(m.get("has_source"))
        # playable_until 为毫秒时间戳（实测 1824694221058）；>1e11 判毫秒否则按秒
        pu_ms = _safe_int(m.get("playable_until"), 0)
        if pu_ms > 100000000000:
            pu_sec = pu_ms / 1000.0
        else:
            pu_sec = float(pu_ms)
        if playable and pu_ms > 0 and pu_ms <= int(time.time() * 1000):
            playable = False        # 已过期：对齐网页，摘掉可播徽章
        # 网页「● 可播」徽章 = (playable && 未过期) || has_source（磁力源也算可播）
        badge = playable or has_source
        remark_parts = []
        # 徽章置首（海报角标优先可见）；番号已在 type_name，不再塞入 remarks
        if badge:
            remark_parts.append("●可播")
        if playable and pu_ms > 0:
            remark_parts.append("限时 %s" % time.strftime(
                "%Y-%m-%d", time.localtime(pu_sec)))
        # 网页卡片附带字段：version_count → ×N；first_link_at 实测已是日期串
        vc = _safe_int(m.get("version_count"), 0)
        if vc > 1:
            remark_parts.append("×%d" % vc)
        fl = _to_text(m.get("first_link_at") or "")
        if fl:
            remark_parts.append("磁链 %s" % fl[:10])
        pc = _safe_int(m.get("play_count"), 0)
        if pc > 0:
            remark_parts.append("播放%d" % pc)
        # main_svc 为来源站代号（digital/mono/fc2/uc_*），去 uc_ 前缀直出
        svc = _to_text(m.get("main_svc") or "")
        if svc.startswith("uc_"):
            svc = svc[3:]
        if svc:
            remark_parts.append(svc)
        # 无徽章且无其他状态时保留日期兜底（有徽章时日期不再占首屏）
        if not remark_parts and date:
            remark_parts.append(date[:10])
        # v1.9.14：合并写，不用列表行覆盖掉详情阶段缓存的 res_token/封面原链。
        # 列表行几乎不带 res_token，直接覆盖会让详情页磁链接口 403（磁力/115 全空）。
        old = self._vid_meta.get(mid) or {}
        self._vid_meta_put(mid, {
            "number": number or _to_text(old.get("number") or ""),
            "title": title or _to_text(old.get("title") or ""),
            "pic": pic or _to_text(old.get("pic") or ""),
            "cover_raw": _to_text(m.get("cover_url") or "")
            or _to_text(old.get("cover_raw") or ""),
            "duration": self._work_duration(m) or _safe_int(old.get("duration"), 0),
            "release_date": date or _to_text(old.get("release_date") or ""),
            "content_class": _to_text(m.get("content_class") or "")
            or _to_text(old.get("content_class") or ""),
            "playable": playable,
            "has_source": has_source,
            "res_token": _to_text(m.get("res_token") or m.get("rt") or "")
            or _to_text(old.get("res_token") or ""),
            "playable_until": pu_ms,
        })
        return {
            "vod_id": mid,
            "vod_name": title,
            "vod_pic": pic,
            "vod_remarks": " ".join(remark_parts),
            "type_name": number,
        }

    def _works_to_list(self, works):
        out = []
        seen = set()
        for m in works or []:
            item = self._movie_item(m)
            if item and item["vod_id"] not in seen:
                seen.add(item["vod_id"])
                out.append(item)
        # v1.9.13：列表一出来就后台热身详情（只排队，不阻塞本次返回）
        if out:
            self._prefetch_kick(out)
        return out

    # 兼容旧名（部分路径仍调用）

    def _proxy_pic(self, url):
        """封面交付：img 反代（显式配置）→ 本机 /pic/ 短链 → 原图兜底。
        直连冷却只影响取图线路，不再清空 vod_pic。"""
        if not url:
            return ""
        url = _to_text(url)
        if not url.startswith(("http://", "https://")):
            return url
        # 已经是本机图片服务短链：原样返回。二次包装会让图片服务去请求
        # 旧实例的 127.0.0.1 端口，重启后整栏白图。
        if url.startswith(("http://127.0.0.1", "http://localhost",
                          "http://[::1]")):
            return url
        p = _to_text(self.img_proxy)
        if p:
            if "{url}" in p:
                return p.replace("{url}", quote(url, safe=""))
            return p + quote(url, safe="")
        # 注册取图实例（本机服务异步来取时用）；失败不挡出图
        try:
            _PIC_SRV["spider"] = self
        except Exception:
            pass
        local = _pic_local_url(url)
        if local:
            return local
        return url

    def _site_key(self):
        return _to_text(getattr(self, "_ext_site_key", "") or "")

    # ---------- 类别（对齐网页端导航） ----------
    @staticmethod
    def _classes():
        # 网页导航顺序与用名：AV 档案 → FC2 档案 → 无码档案 → 国产 → 欧美 → 女优 → 新人 → 厂商 → 发售日历
        #（navref 实测 av/fc2/uncensored/cn/western/actresses/…；国产=/cn 欧美=/western 磁力专区）
        return [
            {"type_id": "av",         "type_name": "AV 档案"},
            {"type_id": "fc2",        "type_name": "FC2 档案"},
            {"type_id": "uncensored", "type_name": "无码档案"},
            {"type_id": "cn",         "type_name": "国产"},
            {"type_id": "western",    "type_name": "欧美"},
            {"type_id": "actress",    "type_name": "女优"},
            {"type_id": "newface",    "type_name": "新人"},
            {"type_id": "maker",      "type_name": "厂商"},
            {"type_id": "calendar",   "type_name": "发售日历"},
        ]

    @staticmethod
    def _tab_group(init="links"):
        """列表页签：有磁链 / 可播 / 全部新作 / 排行榜（对齐网页 filter-chip
        顺序与 tabPlayRank 文案；play_rank 仅网页 URL 直达，保留为扩展页签）"""
        return {"key": "tab", "name": "页签", "init": init,
                "value": [
                    {"n": "有磁链", "v": "links"},
                    {"n": "可播", "v": "playable"},
                    {"n": "全部新作", "v": "new"},
                    {"n": "排行榜", "v": "play_rank"},
                ]}

    @staticmethod
    def _days_group():
        """新作时间窗（对齐网页 seg-tabs：仅 7/14/30，默认 7；仅 tab=new 生效）"""
        return {"key": "days", "name": "时间（仅新作）", "init": "7",
                "value": [
                    {"n": "7天", "v": "7"},
                    {"n": "14天", "v": "14"},
                    {"n": "30天", "v": "30"},
                ]}

    @staticmethod
    def _period_group():
        """排行周期（对齐网页 play_rank entity-pill：all/7d/30d，默认 all；
        仅 tab=play_rank 生效 → /v1/ui/s/r?period=）"""
        return {"key": "period", "name": "周期（仅播放排行）", "init": "all",
                "value": [
                    {"n": "总榜", "v": "all"},
                    {"n": "近 7 日", "v": "7d"},
                    {"n": "近 30 日", "v": "30d"},
                ]}

    @staticmethod
    def _tags_group():
        """磁力标签单选（value=标签键；网页为多选，TVBox 无多选先例 →
        单选子集，客户端若传逗号串 _list_params 也原样透传）。仅 tab=links 生效。"""
        return {"key": "tags", "name": "磁力标签（仅有磁链）", "init": "",
                "value": [
                    {"n": "全部", "v": ""},
                    {"n": "中字", "v": "zh_sub"},
                    {"n": "无码", "v": "uncensored"},
                    {"n": "破解", "v": "cracked"},
                    {"n": "LTX破解", "v": "ltx"},
                    {"n": "4K", "v": "4k"},
                    {"n": "FHD", "v": "fhd"},
                    {"n": "HD", "v": "hd"},
                    {"n": "VR", "v": "vr"},
                ]}

    @staticmethod
    def _ltx_group():
        """LTX 破解（对齐网页可播标签区 entity-pill 文案「LTX」）。仅 tab=playable 生效。"""
        return {"key": "ltx", "name": "LTX", "init": "0",
                "value": [
                    {"n": "全部", "v": "0"},
                    {"n": "仅LTX破解", "v": "1"},
                ]}

    def _calendar_days(self, today):
        """网页日期带：today-15 ~ today+15 连续 31 天升序（对齐 cal-strip te()）。
        不再请求 /v1/calendar/days（网页日历不用该接口，且返回的是有货日集合
        与网页连续窗口不一致）。标签：今日 / MM-DD / MM-DD 预定。"""
        try:
            y, m, d = map(int, today.split("-"))
            base = datetime.date(y, m, d)
        except Exception:
            base = datetime.date.today()
            today = base.isoformat()
        try:
            span = max(1, min(90, int(getattr(self, "calendar_span", 15) or 15)))
        except Exception:
            span = 15
        vals = []
        for off in range(-span, span + 1):
            day = base + datetime.timedelta(days=off)
            ds = day.isoformat()
            if ds == today:
                n = "今日"
            elif day > base:
                n = "%s-%s 预定" % (day.month, day.day)
            else:
                n = "%s-%s" % (day.month, day.day)
            vals.append({"n": n, "v": ds})
        return vals

    def homeContent(self, filter=None):
        self._begin_call(20)
        # 进源就先看 POW 会话：后台补解，别让第一次点分类撞 428
        self._pow_prewarm()
        # 每次进首页重新注册取图实例：destroy 不再清空旧实例，
        # 旧 127.0.0.1 海报短链在重建后仍可出图（对齐每次刷新重注册）。
        try:
            _PIC_SRV["spider"] = self
        except Exception:
            pass
        # Python 异常不得穿 Chaquopy/Java 边界（对齐 categoryContent v1.7.3）：
        # 失败回最小 class/filters，保证首页板块标签仍可渲染。
        try:
            classes = []
            for c in self._classes():
                if c["type_id"] == "uncensored" and not self.enable_uncensored:
                    continue
                classes.append(dict(c))
            tab_days = [self._tab_group("links"), self._days_group(),
                        self._tags_group(), self._ltx_group(),
                        self._period_group()]
            filters = {}
            for tid in ("av", "fc2", "uncensored"):
                if tid == "uncensored" and not self.enable_uncensored:
                    continue
                # 深拷贝组与 value：各板块 filters 完全独立，避免 TVBox 改一处牵连全部
                filters[tid] = [
                    dict(x, value=[dict(v) for v in (x.get("value") or [])])
                    for x in tab_days
                ]
            # 厂商目录：板块筛选对齐网页 seg-tabs（有码 av / 无码 uncensored / FC2 fc2，默认 av）
            # + 实体页「筛选」tab 组（网页 worksByEntity tab=links|playable|all，默认 links）
            filters["maker"] = [
                {"key": "class", "name": "板块", "init": "av",
                 "value": [
                     {"n": "有码", "v": "av"},
                     {"n": "无码", "v": "uncensored"},
                     {"n": "FC2", "v": "fc2"},
                 ]},
            ] + self._entity_filter_groups("maker")
            # 女优下拉不在首页预取 50 人；进入女优分类后用当页目录动态补齐，
            # 首页因此少一次完整 API/WebView 往返。实体页三组仍静态注册。
            filters["actress"] = self._entity_filter_groups("actress")
            # 发售日历：日期带 = 今日±15 连续 31 天（对齐网页 cal-strip）；
            # 筛选 = 全部/可播/有磁力/可播+有磁力（对齐网页 filter-chip 可叠加）
            today = _today()
            date_vals = self._calendar_days(today)
            filters["calendar"] = [
                {"key": "date", "name": "日期", "init": today,
                 "value": date_vals},
                {"key": "cal", "name": "筛选", "init": "all",
                 "value": [
                     {"n": "全部", "v": "all"},
                     {"n": "可播", "v": "playable"},
                     {"n": "有磁力", "v": "links"},
                     {"n": "可播+有磁力", "v": "both"},
                 ]},
            ]
            # 无筛选板块补空组：客户端 filters[type_id] 若取 undefined 会崩首页聚合
            #（newface 1.5.0 起亦无 chip；western/cn 磁力专区网页同样无筛选）
            filters["newface"] = []
            filters["cn"] = []
            filters["western"] = []
            return {"class": classes, "filters": filters}
        except Exception as e:
            self._diag_local.error = ("homeContent %s: %s" % (
                type(e).__name__, _to_text(e)))[:500]
            classes = [dict(c) for c in self._classes()]
            # 兜底 filters 必须覆盖全部板块 key：客户端 filters[type_id] 取 undefined 会崩首页聚合
            return {"class": classes,
                    "filters": {c["type_id"]: [] for c in classes}}

    def homeVideoContent(self):
        self._begin_call(18)
        # 首页推荐：AV 板块最新新作；异常不得穿 Chaquopy/Java 边界
        # 入口清 stale error：同线程上一请求残留的 error 不得污染本次诊断
        self._diag_local.error = ""
        # 成功缓存 120s：返回首页/连点不再打上游（冷启动还含域名探测）
        now = time.time()
        with self._cache_lock:
            hit = self._home_video_cache
        if hit and now - hit[0] < 120:
            return self._home_diagnostic({"list": list(hit[1])}, "首页推荐")
        # 模块级 120s：destroy→重建新实例免裸奔 API（实例缓存随 destroy 丢失）
        with _MOD_PROBE_LOCK:
            mod_list = list(_MOD_HOME_VIDEO["list"]) if (
                _MOD_HOME_VIDEO.get("list")
                and now - float(_MOD_HOME_VIDEO.get("ts") or 0) < 120
            ) else None
        if mod_list:
            return self._home_diagnostic({"list": mod_list}, "首页推荐")

        def _fetch():
            data = self._api_get("/v1/ui/s/n",
                                 {"class": "av", "limit": 50, "page": 1})
            works = data.get("items") or data.get("works") or []
            lst = self._works_to_list(works)
            if not lst:
                # 429 限流时兜底 q 也必然失败：不再叠加第二次请求
                if "rate_limited_429" in _to_text(
                        getattr(self._diag_local, "error", "")):
                    return []
                # 空 q 直接 400（"q must be at least 2 characters (or use
                # playable=1 to browse playable works)"）→ 兜底走 playable 浏览
                data = self._api_get("/v1/ui/q",
                                     {"q": "", "class": "av", "limit": 50,
                                      "playable": 1})
                works = data.get("items") or data.get("works") or []
                lst = self._works_to_list(works)
            return lst

        try:
            # 首点失败短延迟单次重试（仅本请求内，不设全局冷却防级联）；
            # 429 不重试，避免限流期请求量翻倍。
            lst = _fetch()
            if not lst and "rate_limited_429" not in _to_text(
                    getattr(self._diag_local, "error", "")):
                time.sleep(0.4)
                self._diag_local.error = ""
                lst = _fetch()
            if lst:
                out = lst[:50]
                with self._cache_lock:
                    self._home_video_cache = (time.time(), out)
                    self._home_video_last_good = (time.time(), out)
                with _MOD_PROBE_LOCK:
                    _MOD_HOME_VIDEO["ts"] = time.time()
                    _MOD_HOME_VIDEO["list"] = list(out)
                return self._home_diagnostic({"list": out}, "首页推荐")
            # 两次皆空：600s 内有 last-good 则回放，避免首页裸奔诊断卡
            with self._cache_lock:
                lg = self._home_video_last_good
            if lg and now - lg[0] < 600:
                self._diag_local.error = ""
                return self._home_diagnostic({"list": list(lg[1])},
                                             "首页推荐")
            with _MOD_PROBE_LOCK:
                mod_lg = list(_MOD_HOME_VIDEO["list"]) if (
                    _MOD_HOME_VIDEO.get("list")
                    and now - float(_MOD_HOME_VIDEO.get("ts") or 0) < 600
                ) else None
            if mod_lg:
                self._diag_local.error = ""
                return self._home_diagnostic({"list": mod_lg}, "首页推荐")
            return self._home_diagnostic({"list": []}, "首页推荐")
        except Exception as e:
            self._diag_local.error = ("homeVideo %s: %s" % (
                type(e).__name__, _to_text(e)))[:500]
            with self._cache_lock:
                lg = self._home_video_last_good
            if lg and now - lg[0] < 600:
                self._diag_local.error = ""
                return self._home_diagnostic({"list": list(lg[1])},
                                             "首页推荐")
            with _MOD_PROBE_LOCK:
                mod_lg = list(_MOD_HOME_VIDEO["list"]) if (
                    _MOD_HOME_VIDEO.get("list")
                    and now - float(_MOD_HOME_VIDEO.get("ts") or 0) < 600
                ) else None
            if mod_lg:
                self._diag_local.error = ""
                return self._home_diagnostic({"list": mod_lg}, "首页推荐")
            return self._home_diagnostic({"list": []}, "首页推荐")

    def _list_params(self, fs, page, limit=None):
        """筛选 → ui/s/n|s/m|s/p|s/r 查询参数"""
        limit = limit or self.page_size
        params = {"limit": limit, "page": page}
        tab = _to_text(fs.get("tab") or "links")
        days = _safe_int(fs.get("days"), 7)
        if days < 1:
            days = 7
        if tab == "links":
            path = "/v1/ui/s/m"
            # 单选 tags（UI 磁力标签组）；客户端若直传逗号串也原样透传
            tags = _to_text(fs.get("tags") or "").strip().lower()
            if tags:
                params["tags"] = tags
        elif tab == "playable":
            path = "/v1/ui/s/p"
            # 网页 playable 分区 ltx=1 仅 LTX 破解
            if _to_text(fs.get("ltx") or "") == "1":
                params["ltx"] = 1
        elif tab == "play_rank":
            # 网页 play_rank：/v1/ui/s/r?period=all|7d|30d
            path = "/v1/ui/s/r"
            period = _to_text(fs.get("period") or "all").strip().lower()
            if period not in ("all", "7d", "30d"):
                period = "all"
            params["period"] = period
        else:
            path = "/v1/ui/s/n"
            # av 板块网页对「今日」用 since/until；其余用 days
            # days==1：兼容旧 ext 直传 days=1（非 UI「今日」筛选也走 since/until）
            if days == 1:
                today = _today()
                params["since"] = today
                params["until"] = today
            else:
                params["days"] = days
        return path, params

    def _calendar_fetch(self, date, extra=None, fetch_limit=200):
        """按 since/until 拉全单日列表；接口单页上限 ~200，按 total 循环补齐。"""
        params = {"since": date, "until": date, "limit": fetch_limit,
                  "page": 1}
        params.update(extra or {})
        data = self._api_get("/v1/ui/s/n", params)
        works = list(data.get("items") or data.get("works") or [])
        total = _safe_int(data.get("total"), len(works))
        # 接口单页截断时按页补齐（上限 10 页 = 2000 条，防失控）
        pg = 1
        while len(works) < total and pg < 10:
            pg += 1
            params["page"] = pg
            data = self._api_get("/v1/ui/s/n", params)
            chunk = data.get("items") or data.get("works") or []
            if not chunk:
                break
            works.extend(chunk)
        return works, total

    def _calendar_list(self, fs, page):
        """发售日历：/v1/ui/s/n?since=&until=（对齐网页 listNew，非 /v1/calendar）。
        筛选 cal=all|playable|links|both；上游同时传 playable+links 会 500
        （no such index: idx_works_class_play），both 改为分别拉取后按 id 交集。
        单日作品量小：按页拉全缓存完整列表，本地按 36/页分页；
        缓存键 (date, cal) 不含 page。"""
        date = _to_text(fs.get("date") or "") or _today()
        cal = _to_text(fs.get("cal") or "all") or "all"
        limit = 36
        cache_key = "%s|%s" % (date, cal)
        now = time.time()
        with self._cache_lock:
            hit = self._cal_cache.get(cache_key)
        if hit and now - hit[0] < 300:
            works, total = hit[1], hit[2]
        else:
            if cal == "both":
                playable_works, _ = self._calendar_fetch(
                    date, {"playable": 1})
                links_works, _ = self._calendar_fetch(date, {"links": 1})
                link_ids = {_to_text(w.get("id")) for w in links_works
                            if isinstance(w, dict)}
                works = [w for w in playable_works
                         if isinstance(w, dict)
                         and _to_text(w.get("id")) in link_ids]
                total = len(works)
            else:
                extra = {}
                if cal == "playable":
                    extra["playable"] = 1
                elif cal == "links":
                    extra["links"] = 1
                works, total = self._calendar_fetch(date, extra)
            # 错误空结果不入缓存：限流/失败被钉 300s 会连累后续翻页与重进
            if works or not _to_text(
                    getattr(self._diag_local, "error", "")):
                with self._cache_lock:
                    self._cal_cache[cache_key] = (now, works, total)
                    if len(self._cal_cache) > 16:
                        self._cal_cache.pop(next(iter(self._cal_cache)), None)
        start = (page - 1) * limit
        chunk = works[start:start + limit]
        out = self._works_to_list(chunk)
        if not out and total > 0:
            page = max(1, min(page, (total + limit - 1) // limit or 1))
        return {"list": out, "page": page,
                "pagecount": max(1, (total + limit - 1) // limit),
                "limit": len(out), "total": total}

    # ---------- 女优 / 厂商目录 ----------
    def _build_actress_star_filters(self, items):
        """用已进入的女优目录首屏数据生成 star 下拉，不另发目录请求。
        下拉选项缓存 300s：翻页时不再每页下发一组不同的人名，客户端
        筛选栏保持稳定（每页重刷 50 项在电视上会明显拖慢翻页）。"""
        now = time.time()
        with self._cache_lock:
            hit = getattr(self, "_star_filter_cache", None)
        if hit and now - hit[0] < 300 and len(hit[1]) > 1:
            return [{"key": "star", "name": "女优", "init": "",
                     "value": list(hit[1])}]
        values = [{"n": "全部", "v": ""}]
        for it in items or []:
            if not isinstance(it, dict):
                continue
            eid = it.get("id")
            if eid in (None, ""):
                continue
            name = _to_text(it.get("name_ja") or it.get("name_en")
                            or it.get("name_kana") or "")
            if not name:
                name = "#%s" % eid
            values.append({"n": name, "v": _to_text(eid)})
            if len(values) > STAR_FILTER_LIMIT:
                break
        if len(values) <= 1:
            return []
        with self._cache_lock:
            self._star_filter_cache = (now, values)
        return [{"key": "star", "name": "女优", "init": "", "value": values}]

    def _entity_filter_groups(self, kind, meta=None):
        """网页实体页筛选组（entity-filters）：
        筛选 tab=有磁链/可播放/全部（默认 links，对齐网页 me=actress|maker→links）——两类实体都有；
        板块 class=全部/有码/无码/FC2（默认全部）——仅 actress（网页 Z=actress&&class_counts≥2）；
        名义 alias_id=全部名义+meta.aliases(works>0)——仅 actress（网页 Ce=actress&&aliases>1）。
        homeContent 静态注册用；categoryContent 海报墙可带 meta 下发完整名义组。"""
        groups = [{
            "key": "tab", "name": "筛选", "init": "links",
            "value": [
                {"n": "有磁链", "v": "links"},
                {"n": "可播放", "v": "playable"},
                {"n": "全部", "v": "all"},
            ],
        }]
        if kind == "actress":
            groups.append({
                "key": "class", "name": "板块", "init": "",
                "value": [
                    {"n": "全部", "v": ""},
                    {"n": "有码", "v": "av"},
                    {"n": "无码", "v": "uncensored"},
                    {"n": "FC2", "v": "fc2"},
                ],
            })
            # 网页：Q=aliases，仅 works>0 且 id 非空可点（is_primary 也可点）
            alias_values = [{"n": "全部名义", "v": ""}]
            if isinstance(meta, dict):
                for a in meta.get("aliases") or []:
                    if not isinstance(a, dict):
                        continue
                    if _safe_int(a.get("works"), 0) <= 0:
                        continue
                    aid = a.get("id")
                    if aid in (None, ""):
                        continue
                    an = _to_text(a.get("name_ja") or a.get("name_en") or "")
                    if not an:
                        continue
                    alias_values.append({"n": an, "v": _to_text(aid)})
            groups.append({
                "key": "alias_id", "name": "名义", "init": "",
                "value": alias_values,
            })
        return groups

    def _entity_dir(self, kind, page, fs):
        """GET /v1/ui/t/{actress|maker}?limit=48&offset=（对齐网页目录页 size=48）。
        actress：无 class 参数（网页仅 q 搜索框）；maker：class=av|uncensored|fc2
        默认 av（对齐网页 seg-tabs 有码/无码/FC2）。vod_id=ent:{kind}:{id}
        与作品数字 id 区分，详情走 _entity_detail。"""
        limit = 48
        offset = (page - 1) * limit
        params = {"limit": limit, "offset": offset}
        if kind == "maker":
            cls = _to_text(fs.get("class") or "av").strip().lower()
            if cls not in ("av", "uncensored", "fc2"):
                cls = "av"
            params["class"] = cls
        q = _to_text(fs.get("q") or "").strip()
        if q:
            params["q"] = q
        data = self._api_get("/v1/ui/t/" + kind, params)
        items = data.get("items") or []
        out = []
        for it in items:
            if not isinstance(it, dict):
                continue
            eid = it.get("id")
            if eid in (None, ""):
                continue
            # 网页 entityName：name_zh ?? name_ja ?? name_en ?? name_kana（目录项无 name_zh）
            name = _to_text(it.get("name_ja") or it.get("name_en")
                            or it.get("name_kana") or "")
            if not name:
                name = "#%s" % eid
            pic = self._proxy_pic(_to_text(it.get("image_url") or ""))
            wc = _safe_int(it.get("work_count"), 0)
            remarks = []
            if wc:
                remarks.append("%d部" % wc)
            out.append({
                "vod_id": "ent:%s:%s" % (kind, eid),
                "vod_name": name,
                "vod_pic": pic,
                "vod_remarks": " ".join(remarks),
                "type_name": _to_text(it.get("name_kana") or ""),
                # 点头像/厂商 → categoryContent(ent:kind:id) 出作品海报墙
                #（对齐网页实体页网格；框架不支持 folder 时回退 detailContent）
                "vod_tag": "folder",
            })
        total = _safe_int(data.get("total"), 0)
        pagecount = page + 1 if out else page
        if total:
            pc = (total + limit - 1) // limit
            if pc > pagecount:
                pagecount = pc
        result = {"list": out, "page": page, "pagecount": pagecount,
                  "limit": len(out), "total": total or len(out)}
        if kind == "actress":
            result["filters"] = {"actress": (
                self._build_actress_star_filters(items)
                + self._entity_filter_groups("actress"))}
        return result

    def _entity_works_posters(self, kind, eid, page, fs=None):
        """实体作品海报墙：GET /v1/ui/t/{kind}/{id}/s → 作品网格卡片。
        点海报 → vod_id=作品数字 id → detailContent 作品详情（含 115离线 源）。
        筛选对齐网页实体页：tab 默认 links（actress/maker），class 默认全部
        （网页 selectedClass 初值 null，非 primary），alias_id 可选；
        响应附带 filters（当前实体完整三组，含名义 options）供支持动态
        filters 的客户端刷新筛选栏。"""
        fs = fs if isinstance(fs, dict) else {}
        now = time.time()
        with self._cache_lock:
            cache = getattr(self, "_ent_cache", None)
            if cache is None:
                cache = {}
                self._ent_cache = cache
            ent_id = "ent:%s:%s" % (kind, eid)
            hit = cache.get(ent_id)
        meta = None
        if hit and now - hit[0] < 300:
            meta = hit[1]
        if meta is None:
            meta = self._api_get("/v1/ui/t/%s/%s" % (kind, eid))
            if not isinstance(meta, dict) or meta.get("error") or not meta.get("id"):
                # HTTP 失败时 _http_get 已写 diag；JSON error/缺 id 补写，
                # 避免静默空列表（对齐 _entity_detail v1.7.7 同款守卫）
                if not _to_text(getattr(self._diag_local, "error", "")):
                    self._diag_local.error = ("entity works %s:%s: %s" % (
                        kind, eid,
                        _to_text(meta.get("error")) if isinstance(meta, dict)
                        else "meta_failed"))[:500]
                return {"list": [], "page": page, "pagecount": 1,
                        "limit": 0, "total": 0}
            with self._cache_lock:
                cache[ent_id] = (now, meta)
                if len(cache) > 64:
                    cache.pop(next(iter(cache)), None)
        # tab：网页 me=actress|maker→links；未传/非法 → links
        tab = _to_text(fs.get("tab") or "").strip().lower()
        if tab not in ("links", "playable", "all"):
            tab = "links"
        # class：网页 maker 实体无板块行（Z 仅 actress）→ 忽略目录 class init；
        # actress 默认 null=全部，仅接受 av/uncensored/fc2
        if kind == "maker":
            cls = ""
        else:
            cls = _to_text(fs.get("class") or "").strip().lower()
            if cls not in CONTENT_CLASSES:
                cls = ""
        # alias_id：网页 selectedAliasId 初值 null
        alias_id = _to_text(fs.get("alias_id") or "").strip()
        limit = 48
        offset = max(0, (_safe_int(page, 1) or 1) - 1) * limit
        items, total = self._entity_works(kind, eid, tab, cls,
                                          limit=limit, offset=offset,
                                          alias_id=alias_id)
        out = self._works_to_list(items)
        pagecount = page + 1 if out else page
        if total:
            pc = (total + limit - 1) // limit
            if pc > pagecount:
                pagecount = pc
        result = {"list": out, "page": page, "pagecount": pagecount,
                  "limit": len(out), "total": total or len(out)}
        # 动态 filters：名义 options 按当前实体 meta 下发
        #（homeContent 静态组仅「全部名义」；category 响应可带完整组）
        groups = self._entity_filter_groups(kind, meta)
        flt = {ent_id: groups}
        if kind == "actress":
            flt["actress"] = groups
        elif kind == "maker":
            flt["maker"] = groups
        result["filters"] = flt
        return result

    def _newface_dir(self, page, fs=None):
        """新人目录：GET /v1/ui/t/newface（网页 newface-section 同源，登录态）。
        items 含 actress_id → vod_id=ent:actress:{id} folder → 作品海报墙；
        无 actress_id 但有 debut_work_id → 出道作品详情条目（网页 modal 同源）。
        limit/offset 实测不生效（全量 ~88 人一次返回）→ 本地 36 条分页。"""
        now = time.time()
        with self._cache_lock:
            hit = getattr(self, "_newface_cache", None)
        if hit and now - hit[0] < 300:
            items = hit[1]
        else:
            data = self._api_get("/v1/ui/t/newface")
            items = data.get("items") if isinstance(data, dict) else None
            if not isinstance(items, list):
                items = []
            if items:
                with self._cache_lock:
                    self._newface_cache = (now, items)
        out = []
        for it in items:
            if not isinstance(it, dict):
                continue
            name = _to_text(it.get("name") or it.get("name_kana") or "").strip()
            pic = self._proxy_pic(_to_text(it.get("image_url") or "").strip())
            remarks = []
            debut = _to_text(it.get("debut") or "").strip()
            # 形如 "2027/01/05 デビュー" → "2027/01/05出道"
            if debut:
                debut = debut.replace(" デビュー", "").replace("デビュー", "").strip()
                if debut:
                    remarks.append(debut + "出道")
            maker = _to_text(it.get("maker") or "").strip()
            if maker:
                remarks.append(maker)
            catch = _to_text(it.get("catch_zh") or it.get("catch") or "").strip()
            if catch:
                remarks.append(catch)
            aid = it.get("actress_id")
            if aid not in (None, ""):
                out.append({
                    "vod_id": "ent:actress:%s" % aid,
                    "vod_name": name or ("新人%s" % aid),
                    "vod_pic": pic,
                    "vod_remarks": " ".join(remarks),
                    # 点头像 → categoryContent(ent:actress:id) 海报墙
                    "vod_tag": "folder",
                })
                continue
            wid = it.get("debut_work_id")
            if wid not in (None, "") and name:
                out.append({
                    "vod_id": str(wid),
                    "vod_name": name,
                    "vod_pic": pic,
                    "vod_remarks": " ".join(remarks),
                })
        # 上游 limit/offset 无效，但客户端不能一次渲染 87 张高分辨率头像。
        # 本地 36 条分页，降低 32 位 OK 的首屏列表与图片解码峰值。
        total = len(out)
        limit = 36
        pagecount = max(1, (total + limit - 1) // limit)
        start = (page - 1) * limit
        chunk = out[start:start + limit]
        return {"list": chunk, "page": page, "pagecount": pagecount,
                "limit": len(chunk), "total": total}

    def _magnet_board_list(self, cat, page):
        """欧美/国产磁力专区目录：GET /v1/ui/m/{western|cn}?page=&limit=36
        （网页 magnet-board 同源：l=36 固定，无筛选 chip，登录态）。
        item：id/title/uri/hash/size_bytes/seeders/source[/tags/preview_images]。
        vod_id=mb:{cat}:{id} 与作品数字 id 隔离；封面取 preview_images[0]
        经 _proxy_pic 短链（无图则空串，与其他分类出图链路一致）。"""
        if cat not in ("western", "cn"):
            return {"list": [], "page": page, "pagecount": 1,
                    "limit": 0, "total": 0}
        limit = 36  # 网页 magnet-board l=36
        data = self._api_get("/v1/ui/m/%s" % cat,
                             {"page": page, "limit": limit})
        items = data.get("items") if isinstance(data, dict) else None
        if not isinstance(items, list):
            items = []
        out = []
        seen = set()
        tag_names = {"zh_sub": "中字", "cracked": "去码", "ltx": "LTX",
                     "uncensored": "无码", "4k": "4K", "fhd": "FHD",
                     "hd": "HD", "vr": "VR"}
        for m in items:
            if not isinstance(m, dict):
                continue
            mid = _to_text(m.get("id") or "")
            if not mid or mid in seen:
                continue
            seen.add(mid)
            title = _to_text(m.get("title") or "").strip()
            if not title:
                continue
            remarks = []
            size = _safe_int(m.get("size_bytes"), 0)
            if size > 0:
                if size >= 1024 ** 3:
                    remarks.append("%.1fG" % (size / float(1024 ** 3)))
                else:
                    remarks.append("%.0fM" % (size / float(1024 ** 2)))
            seeders = _safe_int(m.get("seeders"), 0)
            if seeders > 0:
                remarks.append("做种%d" % seeders)
            tags = m.get("tags")
            if isinstance(tags, (list, tuple)):
                for tg in tags:
                    key = _to_text(tg)
                    remarks.append(tag_names.get(key, key))
            source = _to_text(m.get("source") or "")
            if source:
                remarks.append(source)
            pics = m.get("preview_images")
            pic = self._proxy_pic(
                _to_text(pics[0]) if isinstance(pics, (list, tuple))
                and pics else "")
            out.append({
                "vod_id": "mb:%s:%s" % (cat, mid),
                "vod_name": title,
                "vod_pic": pic,
                "vod_remarks": " ".join(remarks),
                "type_name": title[:20],
            })
        total = _safe_int(data.get("total"), 0) if isinstance(data, dict) else 0
        total = total or len(out)
        pagecount = page + 1 if out else page
        if total and limit:
            pc = (total + limit - 1) // limit
            if pc > pagecount:
                pagecount = pc
        return {"list": out, "page": page, "pagecount": pagecount,
                "limit": len(out), "total": total}

    def categoryContent(self, tid, pg=1, filter=None, extend=None):
        # 分类 22s 预算（客户端约 25s）：慢盒子上翻页/多请求超过客户端超时会直接无数据
        self._begin_call(22)
        # 入口清 stale error：同线程上一请求残留的 error 不得污染本次诊断
        #（缓存命中路径不经 _http_get，不会清 error）
        self._diag_local.error = ""
        key = self._cat_page_key(tid, pg, filter, extend)
        hit = self._cat_page_get(key)
        if hit is not None:
            return self._home_diagnostic(hit, _to_text(tid) or "分类")
        try:
            result = self._category_content(tid, pg, filter, extend)
        except Exception as e:
            # 不再让 Python 异常穿过 Chaquopy/Java 边界直接带出 OK；
            # 以诊断卡显示真实异常，便于区分数据问题与原生渲染崩溃。
            self._diag_local.error = ("category=%s %s: %s" % (
                _to_text(tid), type(e).__name__, _to_text(e)))[:500]
            result = {"list": [], "page": 1, "pagecount": 1,
                      "limit": 0, "total": 0}
        # 空列表且有 error 时单次重试（429 不重试：IP 级限流重打只会放大；
        # 剩余预算不足以跑完一轮时也不重试——两次整轮必然超客户端超时）
        if not (result or {}).get("list"):
            err = _to_text(getattr(self._diag_local, "error", ""))
            if err and "rate_limited_429" not in err \
                    and self._call_left() > 8.0:
                time.sleep(0.4)
                self._diag_local.error = ""
                try:
                    result = self._category_content(tid, pg, filter, extend)
                except Exception as e:
                    self._diag_local.error = ("category=%s %s: %s" % (
                        _to_text(tid), type(e).__name__,
                        _to_text(e)))[:500]
        out = self._home_diagnostic(result, _to_text(tid) or "分类")
        # 只缓存真正拿到列表的结果：翻回上一页/返回列表可立即出图，
        # 失败或诊断卡不缓存，避免把错误钉住两分钟。
        fsig = {}
        for src in (filter, extend):
            if isinstance(src, dict):
                for k, v in src.items():
                    if isinstance(v, (str, int, float, bool)) or v is None:
                        fsig[_to_text(k)] = _to_text(v)
        # 有效条目 = 真数据（诊断卡 vod_id=diag:http 不算拿到列表）
        lst = out.get("list") or []
        valid = [x for x in lst
                 if not _to_text((x or {}).get("vod_id") or "").startswith("diag:")]
        if valid and not _to_text(getattr(self._diag_local, "error", "")):
            self._cat_page_put(key, out)
            self._cat_disk_put(tid, pg, fsig, out)
        elif not valid:
            # v1.9.13：上游抖动/CF/POW 过期时回放磁盘 last-good（24h）。
            # 分类「有时能打开有时打不开」不再表现成整栏空白/诊断卡。
            disk = self._cat_disk_get(tid, pg, fsig)
            if disk:
                self._diag_local.error = ""
                # 回填列表 meta：点进详情时 work 再失败也能用番号/标题兜底
                self._vid_meta_from_rows(disk.get("list"))
                return self._home_diagnostic(
                    self._cat_copy(disk), _to_text(tid) or "分类")
        return out

    def _cat_page_key(self, tid, pg, filter, extend):
        """分类页缓存键：板块 + 页码 + 生效筛选；筛选顺序不同不影响命中。"""
        fs = {}
        for src in (filter, extend):
            if isinstance(src, dict):
                for k, v in src.items():
                    if isinstance(v, (str, int, float, bool)) or v is None:
                        fs[_to_text(k)] = _to_text(v)
        try:
            sig = json.dumps(fs, ensure_ascii=False, sort_keys=True)
        except Exception:
            sig = ""
        return "%s|%s|%s" % (_to_text(tid), _safe_int(pg, 1), sig)

    def _cat_page_get(self, key):
        cache = getattr(self, "_cat_cache", None)
        if not isinstance(cache, dict) or not key:
            return None
        with self._cache_lock:
            hit = cache.get(key)
            if not hit:
                return None
            if time.time() - hit[0] > 600:
                cache.pop(key, None)
                return None
            cache.pop(key, None)     # 先删后写维持「首键最旧」
            cache[key] = hit
            return self._cat_copy(hit[1])

    @staticmethod
    def _cat_disk_key(tid, pg, fs):
        try:
            sig = json.dumps(fs or {}, ensure_ascii=False, sort_keys=True)
        except Exception:
            sig = ""
        raw = "%s|%s|%s" % (_to_text(tid), _safe_int(pg, 1), sig)
        return hashlib.md5(raw.encode("utf-8")).hexdigest()

    def _cat_disk_get(self, tid, pg, fs):
        """读分类磁盘 last-good（24h）：上游抖动时整栏不再空白。"""
        try:
            path = os.path.join(_CAT_DISK_DIR,
                                self._cat_disk_key(tid, pg, fs) + ".json")
            with open(path, "r", encoding="utf-8") as f:
                d = json.load(f)
            if time.time() - float((d or {}).get("ts") or 0) > _CAT_DISK_TTL:
                return None
            res = (d or {}).get("result")
            if isinstance(res, dict) and res.get("list"):
                return res
        except Exception:
            pass
        return None

    def _cat_disk_put(self, tid, pg, fs, result):
        """写分类磁盘 last-good：只留渲染必需字段，单页 ~20KB。"""
        if not isinstance(result, dict) or not result.get("list"):
            return
        try:
            os.makedirs(_CAT_DISK_DIR, exist_ok=True)
            keep = {"list": [], "page": result.get("page"),
                    "pagecount": result.get("pagecount"),
                    "limit": result.get("limit"), "total": result.get("total")}
            for it in result.get("list") or []:
                if not isinstance(it, dict):
                    continue
                row = {}
                for k in ("vod_id", "vod_name", "vod_pic", "vod_remarks",
                          "type_name"):
                    v = it.get(k)
                    if v not in (None, ""):
                        row[k] = v
                if row.get("vod_id"):
                    keep["list"].append(row)
            if not keep["list"]:
                return
            path = os.path.join(_CAT_DISK_DIR,
                                self._cat_disk_key(tid, pg, fs) + ".json")
            tmp = path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump({"ts": time.time(), "result": keep}, f,
                          ensure_ascii=False)
            os.replace(tmp, path)
            try:
                names = [os.path.join(_CAT_DISK_DIR, n)
                         for n in os.listdir(_CAT_DISK_DIR)]
                if len(names) > _CAT_DISK_MAX:
                    names.sort(key=os.path.getmtime)
                    for p in names[:len(names) - _CAT_DISK_MAX]:
                        os.remove(p)
            except Exception:
                pass
        except Exception:
            pass

    def _vid_meta_from_rows(self, rows):
        """磁盘兜底列表 → _vid_meta：让跨实例/从缓存点进来的详情也有素材。"""
        for it in (rows or []):
            if not isinstance(it, dict):
                continue
            vid = _to_text(it.get("vod_id") or "")
            if not vid or vid.startswith(("mb:", "ent:", "diag:")):
                continue
            if vid in self._vid_meta:
                continue
            self._vid_meta_put(vid, {
                "number": _to_text(it.get("type_name") or ""),
                "title": _to_text(it.get("vod_name") or ""),
                "pic": _to_text(it.get("vod_pic") or ""),
                "cover_raw": "",
                "duration": 0,
                "release_date": "",
                "content_class": "",
                "playable": False,
            })

    @staticmethod
    def _cat_copy(result):
        """浅拷贝 list/filters：客户端原地改动不污染分类页缓存。"""
        out = dict(result or {})
        out["list"] = list(out.get("list") or [])
        flt = out.get("filters")
        if isinstance(flt, dict):
            out["filters"] = dict(flt)
        return out

    def _cat_page_put(self, key, result, cap=32):
        if not key or not isinstance(result, dict):
            return
        copied = self._cat_copy(result)
        with self._cache_lock:
            cache = getattr(self, "_cat_cache", None)
            if not isinstance(cache, dict):
                cache = {}
                self._cat_cache = cache
            cache.pop(key, None)
            cache[key] = (time.time(), copied)
            while len(cache) > cap:
                cache.pop(next(iter(cache)), None)

    def _category_content(self, tid, pg=1, filter=None, extend=None):
        t = _to_text(tid)
        page = _safe_int(pg, 1)
        if page < 1:
            page = 1
        fs = {}
        for src in (filter, extend):
            if isinstance(src, dict):
                fs.update(src)

        # 欧美/国产磁力专区（网页 /western /cn magnet-board，无筛选 chip）
        if t in ("western", "cn"):
            return self._magnet_board_list(t, page)

        # 发售日历
        if t == "calendar":
            return self._calendar_list(fs, page)

        # 新人（女优后；网页 newface-section 同源）
        if t == "newface":
            return self._newface_dir(page, fs)

        # 实体海报墙：folder 点击 / star 筛选选中 → ent:kind:id → 该实体作品网格
        #（对齐网页实体页；点海报 → detailContent 作品详情含 115离线）
        if t.startswith("ent:"):
            parts = t.split(":", 2)
            if len(parts) == 3 and parts[1] in ("actress", "maker") and parts[2]:
                return self._entity_works_posters(parts[1], parts[2], page, fs)
            return {"list": [], "page": page, "pagecount": 1,
                    "limit": 0, "total": 0}

        # 女优 / 厂商目录（对齐网页 /actresses /makers）
        if t in ("actress", "maker"):
            # star 筛选选中具体女优 → 直接出她的海报墙（参考 javbus star_sel）
            star = _to_text(fs.get("star") or "")
            if t == "actress" and star:
                return self._entity_works_posters("actress", star, page, fs)
            return self._entity_dir(t, page, fs)

        # 三大板块：av / uncensored / fc2
        if t not in ("av", "uncensored", "fc2"):
            t = "av"
        if t == "uncensored" and not self.enable_uncensored:
            t = "av"

        path, params = self._list_params(fs, page)
        params["class"] = SECTION_CLASS.get(t, "av")
        data = self._api_get(path, params)
        works = data.get("items") or data.get("works") or []
        out = self._works_to_list(works)
        total = _safe_int(data.get("total"), 0)
        pagecount = page + 1 if out else page
        if total and self.page_size:
            pc = (total + self.page_size - 1) // self.page_size
            if pc > pagecount:
                pagecount = pc
        return {"list": out, "page": page, "pagecount": pagecount,
                "limit": len(out), "total": total or len(out)}

    # ---------- 磁力 / 预览 / 在线解析 ----------
    @staticmethod
    def _mag_code_key(code):
        return hashlib.md5(_to_text(code).lower().encode("utf-8")).hexdigest()

    def _mag_disk_get(self, code):
        """读磁链磁盘缓存（按番号，7 天）：返回 links 或 None。
        站点磁力接口受 CF/POW/异步队列影响时好时坏，落盘后进详情不必再赌网络。"""
        try:
            path = os.path.join(_MAG_DISK_DIR, self._mag_code_key(code) + ".json")
            with open(path, "r", encoding="utf-8") as f:
                d = json.load(f)
            if not isinstance(d, dict):
                return None
            if _to_text(d.get("code") or "").lower() != _to_text(code).lower():
                return None
            if time.time() - float(d.get("ts") or 0) > _MAG_DISK_TTL:
                return None
            links = d.get("links")
            if isinstance(links, list) and links:
                out = [x for x in links if isinstance(x, dict)
                       and _to_text(x.get("hash") or "")]
                return out or None
        except Exception:
            pass
        return None

    def _mag_disk_put(self, code, links):
        """写磁链磁盘缓存：只留重建磁力/115 必需的字段，单文件几 KB。"""
        try:
            rows = []
            for g in links or []:
                if not isinstance(g, dict):
                    continue
                h = _to_text(g.get("hash") or "")
                if not h:
                    continue
                rows.append({
                    "hash": h,
                    "name": _to_text(g.get("name") or g.get("file_name") or ""),
                    "uri": _to_text(g.get("uri") or ""),
                    "kind": _to_text(g.get("kind") or ""),
                    "size_bytes": _safe_int(g.get("size_bytes"), 0),
                    "seeders": _safe_int(g.get("seeders"), 0),
                    "health": _to_text(g.get("health") or ""),
                    "tags": g.get("tags") if isinstance(g.get("tags"), list) else [],
                })
            if not rows:
                return
            os.makedirs(_MAG_DISK_DIR, exist_ok=True)
            path = os.path.join(_MAG_DISK_DIR,
                                self._mag_code_key(code) + ".json")
            tmp = path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump({"ts": time.time(), "code": _to_text(code),
                           "links": rows}, f, ensure_ascii=False)
            os.replace(tmp, path)
            try:
                names = [os.path.join(_MAG_DISK_DIR, n)
                         for n in os.listdir(_MAG_DISK_DIR)]
                if len(names) > _MAG_DISK_MAX:
                    names.sort(key=os.path.getmtime)
                    for p0 in names[:len(names) - _MAG_DISK_MAX]:
                        os.remove(p0)
            except Exception:
                pass
        except Exception:
            pass

    def _mag_restore(self, rows):
        """磁盘/内存行 → 下游需要的链接结构（size 统一按 MB，与 _magnet_label 同源）。"""
        out = []
        for g in rows or []:
            if not isinstance(g, dict):
                continue
            h = _to_text(g.get("hash") or "")
            if not h:
                continue
            item = dict(g)
            item["hash"] = h.lower()
            item["name"] = _to_text(g.get("name") or "") or h
            raw = _safe_int(g.get("size_bytes"), 0)
            item["size"] = (raw / (1024.0 * 1024)) if raw > 0 else 0
            item["size_bytes"] = raw
            out.append(item)
        return out

    def _links_cached(self, code):
        """只查缓存（内存 → 磁盘），不发任何网络请求。"""
        code = _to_text(code)
        if not code:
            return []
        now = time.time()
        hit = self._magnets_cache.get(code)
        if hit:
            ttl = float(hit[2]) if len(hit) > 2 else float(
                self._magnet_ttl or 1800)
            if now - hit[0] < ttl:
                return hit[1]
        disk = self._mag_disk_get(code)
        if disk:
            self._lru_put(self._magnets_cache, code,
                          (now, disk, float(self._magnet_ttl or 1800)))
            return disk
        return []

    def _work_links(self, code, number="", res_token="", timeout=None,
                    force=False):
        """GET /v1/ui/res?code=&rt= → [{kind, uri, size_bytes, seeders, ...}]。
        FANZA 磁力挂在 code（番号）上，不是 work id。
        rt = work.res_token（网页 links(code, rt) 同源），缺则 403 RES_TOKEN_REQUIRED。

        v1.9.14 缓存策略（关键）：
        - 内存：成功**且有链接** 30min；成功但空 120s（原来一律 30min，一次撞上
          站点异步队列，半小时内详情里都只有预览/在线，磁力与115 两个源全消失）
        - 磁盘：有链接才落盘，7 天，跨进程/跨重启（电视盒子每次进源都重建实例）
        - 失败冷却 45s：同一个番号不再被详情页连打 3–4 次
        """
        code = _to_text(code or number).strip()
        if not code:
            return []
        now = time.time()
        if not force:
            cached = self._links_cached(code)
            if cached:
                return cached
            ft = float(self._links_fail.get(code) or 0)
            if ft and now - ft < _LINK_FAIL_COOL:
                return []      # 刚失败过：本次不再打，详情照常出其它源
        params = {"code": code}
        rt = _to_text(res_token or "").strip()
        if rt:
            params["rt"] = rt
        data = self._api_get("/v1/ui/res", params, timeout=timeout)
        # 接口失败 / {"error":...} / 非法响应：记失败冷却，避免本页内反复重打
        if not isinstance(data, dict) or "error" in data or "links" not in data:
            self._links_fail[code] = now
            if len(self._links_fail) > 400:
                for k in list(self._links_fail.keys())[:200]:
                    self._links_fail.pop(k, None)
            self._links_meta_set(code, "unavailable")
            return []
        # 网页端磁力是异步抓取队列：status ∈ hit/cooldown/disabled/queued/pending/
        # budget/queue_full/timeout/error。queued/pending 时 links 常为空但语义是
        # 「正在抓取」，不能当「暂无磁力」；在途态也不进长缓存。
        status = _to_text(data.get("status") or "hit")
        meta = getattr(self, "_links_meta", None)
        if meta is None:
            self._links_meta = {}
            meta = self._links_meta
        meta[code] = {
            "status": status,
            "other_works": _safe_int(data.get("other_works"), 0),
            "refreshing": bool(data.get("refreshing")),
        }
        links = data.get("links")
        out = []
        for g in links or []:
            if not isinstance(g, dict):
                continue
            uri = _to_text(g.get("uri") or "")
            if not uri:
                continue
            # 统一成 hash 字段，下游 _magnet_with_trackers/_magnet_label 可复用
            # v1.9.14：个别条目 uri 被 URL 编码（xt=urn%3Abtih%3A…），先解码再提
            probe = uri
            if "btih" not in probe.lower() or "%3a" in uri.lower():
                try:
                    probe = unquote(uri)
                except Exception:
                    probe = uri
            m = re.search(r"btih:([0-9a-fA-F]{40}|[0-9a-zA-Z]{32})", probe)
            item = dict(g)
            if m:
                item["hash"] = m.group(1).lower()
            item["name"] = _to_text(g.get("file_name") or "") or code
            # FANZA 给 size_bytes（字节）；_format_mb/JavDB 约定是 MB → 换算
            raw = _safe_int(g.get("size_bytes"), 0)
            item["size"] = (raw / (1024.0 * 1024)) if raw > 0 else 0
            item["size_bytes"] = raw
            out.append(item)
        if status in ("hit", "cooldown", "disabled"):
            # 有链接才长缓存；空的只留 120s（站点稍后抓到就能补上）
            ttl = float(self._magnet_ttl or 1800) if out else 120.0
            self._lru_put(self._magnets_cache, code, (now, out, ttl))
            if out:
                self._links_fail.pop(code, None)
                self._mag_disk_put(code, out)
        return out

    def _links_meta_set(self, code, status):
        meta = getattr(self, "_links_meta", None)
        if meta is None:
            self._links_meta = {}
            meta = self._links_meta
        cur = meta.get(code) or {}
        cur["status"] = status
        cur.setdefault("other_works", 0)
        cur.setdefault("refreshing", False)
        meta[code] = cur

    def _get_work(self, vid, force=False, timeout=None, retry=True):
        """GET /v1/ui/c/{id}，30min 缓存；失败返回 {}。
        timeout：单请求上限（详情 6s / 预热 8s），缺省走 self.timeout。
        retry：详情路径传 False——预算内重试一次就是双倍等待，盒子直接超时。"""
        vid = _to_text(vid)
        if not vid:
            return {}
        now = time.time()
        hit = self._work_cache.get(vid)
        if hit and not force and now - hit[0] < float(self._work_ttl or 1800):
            return hit[1]
        data = self._api_get("/v1/ui/c/" + quote(vid, safe=""), timeout=timeout)
        work = data if isinstance(data, dict) else {}
        # 首点失败单次重试（429 不重试）：error 载荷不入成功缓存；
        # 剩余预算不足 12s 时不再重试，避免详情整体超客户端超时
        if retry and (not work or work.get("error")) \
                and self._call_left() > 12 \
                and "rate_limited_429" not in _to_text(
                    getattr(self._diag_local, "error", "")):
            time.sleep(0.4)
            self._diag_local.error = ""
            data = self._api_get("/v1/ui/c/" + quote(vid, safe=""),
                                 timeout=timeout)
            work = data if isinstance(data, dict) else {}
        if work.get("error"):
            return {}          # error 载荷不当 work 用，也不写 30min 缓存
        if work:
            # 顺手缓存列表期 meta
            # v1.9.14：必须把 res_token 一起存下来——磁链接口 /v1/ui/res 只认 rt，
            # 之前这里没存，后续任何「work 缓存命中 + 列表 meta 覆盖」都会丢 rt，
            # 结果是详情页磁力与115 两个源直接消失（只剩预览/在线）。
            old = self._vid_meta.get(vid) or {}
            self._vid_meta_put(vid, {
                "number": _to_text(work.get("code") or ""),
                "title": _to_text(work.get("title") or ""),
                "pic": self._proxy_pic(_to_text(work.get("cover_url") or "")),
                "cover_raw": _to_text(work.get("cover_url") or "")
                or _to_text(old.get("cover_raw") or ""),
                "duration": self._work_duration(work),
                "release_date": _to_text(work.get("release_date") or ""),
                "content_class": _to_text(work.get("content_class") or ""),
                "playable": bool(work.get("playable")),
                "has_source": bool(work.get("has_source")),
                "res_token": _to_text(work.get("res_token") or "")
                or _to_text(old.get("res_token") or ""),
                "playable_until": _safe_int(old.get("playable_until"), 0),
            })
            self._lru_put(self._work_cache, vid, (now, work))
        return work

    def _get_work_by_code(self, code, timeout=None):
        """按番号反查 work（预览伪链播放时用），命中 _vid_meta 则直接取 id。"""
        code = _to_text(code or "").strip()
        if not code:
            return {}
        for vid, meta in list(self._vid_meta.items()):
            if _to_text(meta.get("number") or "").lower() == code.lower():
                return self._get_work(vid)
        # 兜底：search 拿 id 再取详情（带 60s 番号→work 缓存）
        now = time.time()
        hit = getattr(self, "_code_work_cache", None)
        if hit is None:
            self._code_work_cache = {}
            hit = self._code_work_cache
        ckey = code.lower()
        ch = hit.get(ckey)
        if ch and now - ch[0] < 60:
            return ch[1]
        # 优先网页同款 workByCode：GET /v1/ui/c?code= 单次精确命中
        # （服务端归一化番号：NOSKN106 → NOSKN-106，search 精确比对会漏）。
        # 响应是列表包装 {count, items, ...}；items[0] 只有 15 字段，缺
        # entities/sample_*/sources → 必须再 _get_work 拿全字段。
        work = {}
        try:
            data = self._api_get("/v1/ui/c", {"code": code}, timeout=timeout)
            items = data.get("items") if isinstance(data, dict) else None
            w0 = (items[0] if isinstance(items, list) and items
                  and isinstance(items[0], dict) else None)
            if w0:
                wid = _to_text(w0.get("id") or w0.get("work_id") or "")
                if wid:
                    work = self._get_work(wid, timeout=timeout,
                                          retry=False) or {}
                    if work.get("error"):
                        work = {}
                    if not work:
                        work = w0
        except Exception:
            work = {}
        if not work:
            # 兜底：search 拿 id 再取详情。按番号前缀定首选类
            # （FC2-* 在 fc2 类，硬编码 av 必空）→ 未命中再跨类兜底
            if ckey.startswith("fc2"):
                classes = ["fc2", "av", "uncensored"]
            else:
                classes = ["av", "uncensored", "fc2"]
            if not self.enable_uncensored:
                classes = [c for c in classes if c != "uncensored"]
            try:
                for cls in classes:
                    data = self._api_get("/v1/ui/q",
                                         {"q": code, "class": cls, "limit": 8},
                                         timeout=timeout)
                    for w in data.get("items") or []:
                        if not isinstance(w, dict):
                            continue
                        if _to_text(w.get("code") or "").lower() != ckey:
                            continue
                        wid = _to_text(w.get("id") or w.get("work_id") or "")
                        if wid:
                            work = self._get_work(wid, timeout=timeout,
                                                  retry=False)
                            break
                    if work:
                        break
            except Exception:
                pass
        if work:
            self._lru_put(hit, ckey, (now, work))
        return work

    def _dmm_candidates(self, number):
        """DMM 免费预告候选（存在性检查）。确定性结果缓存 3600s；
        404/200无urls=确定无预览；网络失败等非确定空结果负缓存 60s，
        二次进详情不再打 preview。"""
        number = _to_text(number).strip()
        if not number or self.s is None:
            return []
        now = time.time()
        hit = self._dmm_cache.get(number)
        if hit:
            ttl = hit[2] if len(hit) > 2 else 3600
            if now - hit[0] < ttl:
                return hit[1]
        out, definitive = [], False
        try:
            data = self._site_get_raw(self.preview_api, params={"code": number},
                                      timeout=12)
            status = _safe_int((data or {}).get("status_code"), 0)
            text = _to_text((data or {}).get("text") or "")
            body = {}
            if text:
                try:
                    body = json.loads(text)
                except Exception:
                    body = {}
            if status in (400, 404):
                definitive = True
            elif status == 200 and isinstance(body, dict):
                urls = body.get("urls")
                if isinstance(urls, list):
                    for c in urls:
                        if not isinstance(c, dict):
                            continue
                        u = _to_text(c.get("url") or "")
                        if not u.startswith(("https://", "http://")):
                            continue
                        typ = _to_text(c.get("type") or "")
                        if typ not in ("mp4", "hls"):
                            typ = "hls" if ".m3u8" in u.lower() else "mp4"
                        out.append({"url": u, "type": typ,
                                    "via": _to_text(c.get("via") or "")})
                definitive = True
        except Exception:
            definitive = False
        if definitive:
            self._lru_put(self._dmm_cache, number, (now, out, 3600))
        elif not out:
            self._lru_put(self._dmm_cache, number, (now, out, 60))
        return out

    def _probe_one(self, cand, headers, timeout=4.0):
        """探测单个预览候选是否可播；可播返回 url，否则 ""。"""
        try:
            if cand.get("type") == "hls":
                r = self.s.get(cand["url"], headers=headers, timeout=timeout,
                               verify=self.verify)
                ok = r.status_code in (200, 206) and \
                    r.content[:32].lstrip().startswith(b"#EXTM3U")
                return cand["url"] if ok else ""
            # 部分 CDN 拒 HEAD（405/403）→ 回退 GET+Range 取前 1KB 验活
            ok = False
            try:
                r = self.s.head(cand["url"], headers=headers, timeout=timeout,
                                verify=self.verify, allow_redirects=True)
                ok = r.status_code in (200, 206)
            except Exception:
                ok = False
            if not ok:
                h2 = dict(headers)
                h2["Range"] = "bytes=0-1023"
                r = self.s.get(cand["url"], headers=h2, timeout=timeout,
                               verify=self.verify, allow_redirects=True)
                ok = r.status_code in (200, 206)
            return cand["url"] if ok else ""
        except Exception:
            return ""

    def _probe_preview(self, number, work=None):
        """播放时探测预告：候选**并发**探测 + 300s 结果缓存。
        原先逐个串行、单候选 4s、总 deadline 10s——点预览先转十秒；
        并发后取最先可用的一条，可用结果缓存 5 分钟，点第二下即出。"""
        number = _to_text(number or "")
        now = time.time()
        hit = self._preview_cache.get(number) if number else None
        if hit and now - hit[0] < (300 if hit[1] else 120):
            return hit[1]
        cands = list(self._dmm_candidates(number) or [])
        if work and isinstance(work, dict):
            seen = set(_to_text(c.get("url") or "") for c in cands)
            for key, typ in (("sample_movie_url", "mp4"),
                             ("sample_hls_url", "hls")):
                u = _to_text(work.get(key) or "")
                if u.startswith(("https://", "http://")) and u not in seen:
                    if typ == "hls" and ".m3u8" not in u.lower():
                        typ = "mp4"
                    cands.append({"url": u, "type": typ, "via": "work"})
                    seen.add(u)
        if not cands or self.s is None:
            return ""
        headers = {"User-Agent": MEDIA_UA, "Referer": self.host + "/",
                   "Accept": "*/*"}
        # 最多并发 3 路：低配盒子也不至于一次开一堆 socket
        batch = cands[:3]
        found = {"url": ""}
        lock = threading.Lock()
        end = time.time() + 6.0

        def _run(c):
            u = self._probe_one(c, headers, timeout=4.0)
            if u:
                with lock:
                    if not found["url"]:
                        found["url"] = u

        if self._android_okhttp is None:
            # PC 调试：共享会话不保证多线程安全，串行探测（本机网速快）
            for c in cands:
                u = self._probe_one(c, headers, timeout=3.0)
                if u:
                    found["url"] = u
                    break
        else:
            ths = []
            for c in batch:
                th = threading.Thread(target=_run, args=(c,))
                th.daemon = True
                th.start()
                ths.append(th)
            for th in ths:
                try:
                    th.join(max(0.05, end - time.time()))
                except Exception:
                    pass
                if found["url"]:
                    break
        url = found["url"]
        try:
            if number:
                self._preview_cache[number] = (now, url)
                if len(self._preview_cache) > 300:
                    for k in list(self._preview_cache.keys())[:150]:
                        self._preview_cache.pop(k, None)
        except Exception:
            pass
        if url:
            return url
        # 并发批次都失败：剩余候选按原样再试一轮（总时长仍受 end 约束）
        for c in cands[3:]:
            if time.time() >= end:
                break
            u = self._probe_one(c, headers, timeout=min(4.0, max(1.0, end - time.time())))
            if u:
                try:
                    if number:
                        self._preview_cache[number] = (time.time(), u)
                except Exception:
                    pass
                return u
        return ""

    def _resolve_variants(self, code, content_class="av"):
        """GET /api/rv/v1/resolve?code=&type= → variants[]（可能超时/404）。
        type 映射：av→av / uncensored→uc / fc2→fc2。"""
        code = _to_text(code)
        if not code:
            return []
        rtype = RESOLVE_TYPE.get(_to_text(content_class) or "av", "av")
        try:
            data = self._site_get(self.resolve_api,
                                  params={"code": code, "type": rtype},
                                  timeout=20)
        except Exception:
            return []
        variants = data.get("variants") if isinstance(data, dict) else None
        out = []
        for v in variants or []:
            if not isinstance(v, dict):
                continue
            u = _to_text(v.get("sourceUrl") or v.get("url") or "")
            if not u:
                continue
            out.append({
                "url": u,
                "label": _to_text(v.get("label") or v.get("variant") or "在线"),
                "poster": _to_text(v.get("poster") or ""),
            })
        return out

    def _data_uri_to_text(self, u):
        """data:application/vnd.apple.mpegurl,... → 解码后的完整文本。
        非 data: 原样返回；失败返回 ""。"""
        u = _to_text(u)
        if not u.startswith("data:"):
            return u
        try:
            if "," not in u:
                return ""
            header, body = u.split(",", 1)
            if ";base64" in header:
                return base64.b64decode(body).decode("utf-8", "ignore")
            from urllib.parse import unquote as _un
            return _un(body)
        except Exception:
            return ""

    # ---------- 女优 / 厂商实体详情（作品选集） ----------
    def _entity_works(self, kind, eid, tab="all", cls="", limit=200, offset=0,
                      alias_id=""):
        """GET /v1/ui/t/{kind}/{id}/s?tab=all|links|playable&class=&alias_id=&limit=&offset=
        → (items, total)。limit 上限实测 200；offset 分页有效；
        alias_id=实体 aliases[].id（网页 worksByEntity alias_id）。"""
        params = {"limit": max(1, min(200, _safe_int(limit, 200) or 200)),
                  "offset": max(0, _safe_int(offset, 0)),
                  "tab": _to_text(tab) or "all"}
        c = _to_text(cls)
        if c in ("av", "uncensored", "fc2"):
            params["class"] = c
        aid = _to_text(alias_id or "").strip()
        if aid and aid not in ("0",):
            params["alias_id"] = aid
        data = self._api_get("/v1/ui/t/%s/%s/s" % (kind, eid), params)
        items = data.get("items") if isinstance(data, dict) else None
        total = _safe_int((data or {}).get("total"), 0)
        return (items if isinstance(items, list) else []), total

    def _entity_detail(self, ent_id):
        """ent:{actress|maker}:{id} → 实体元数据 + 作品选集（对齐网页实体页）。
        播放源映射网页 tab：全部 / 有磁链 / 可播；class 默认 primary_class
        （网页进入实体页自动把板块筛选设为 primary_class）。
        选集 id = 作品数字 id → playerContent 裸 id 分支四级回退
        （115 → 磁力 → 预览 → 在线）。别名 pills 暂不映射（TVBox 无对应 UI）。"""
        parts = _to_text(ent_id).split(":", 2)
        if len(parts) != 3:
            return {"list": []}
        _, kind, eid = parts
        if kind not in ("actress", "maker") or not eid:
            return {"list": []}
        now = time.time()
        with self._cache_lock:
            cache = getattr(self, "_ent_cache", None)
            if cache is None:
                cache = {}
                self._ent_cache = cache
            hit = cache.get(ent_id)
        meta = None
        if hit and now - hit[0] < 300:
            meta = hit[1]
        if meta is None:
            meta = self._api_get("/v1/ui/t/%s/%s" % (kind, eid))
            if not isinstance(meta, dict) or meta.get("error") or not meta.get("id"):
                # HTTP 失败时 _http_get 已写 diag；JSON error/缺 id 补写，避免静默空详情
                if not _to_text(getattr(self._diag_local, "error", "")):
                    self._diag_local.error = ("entity %s: %s" % (
                        ent_id,
                        _to_text(meta.get("error")) if isinstance(meta, dict)
                        else "meta_failed"))[:500]
                return {"list": []}
            with self._cache_lock:
                cache[ent_id] = (now, meta)
                if len(cache) > 64:
                    cache.pop(next(iter(cache)), None)
        # 网页 entityName：name_zh ?? name_ja ?? name_en ?? name_kana（实体项无 name_zh）
        name = _to_text(meta.get("name_ja") or meta.get("name_en")
                        or meta.get("name_kana") or "")
        if not name:
            name = "#%s" % eid
        pic = self._proxy_pic(_to_text(meta.get("image_url") or ""))
        primary = _to_text(meta.get("primary_class") or "av")
        if primary not in CONTENT_CLASSES:
            primary = "av"
        cc = meta.get("class_counts") if isinstance(meta.get("class_counts"), dict) else {}
        # maker 实体带 description / description_zh（对齐网页 p() 中文优先）
        desc = _to_text(meta.get("description_zh") or meta.get("description") or "")
        wraw = meta.get("works")
        if isinstance(wraw, int):
            works_n = wraw
        elif isinstance(wraw, list):
            works_n = len(wraw)
        else:
            works_n = 0
        if not works_n and cc:
            works_n = sum(_safe_int(v, 0) for v in cc.values())

        play_from = []
        play_url = []
        works_brief = []   # (wid, lab) 去重，供 115离线 源用
        seen_wid = set()
        for tab, label in (("all", "全部"), ("links", "有磁链"),
                           ("playable", "可播")):
            items, _total = self._entity_works(kind, eid, tab, primary)
            eps = []
            for w in items:
                if not isinstance(w, dict):
                    continue
                wid = w.get("id")
                if wid in (None, ""):
                    continue
                code = _to_text(w.get("code") or "")
                title = _to_text(w.get("title") or "")
                lab = ("%s %s" % (code, title)).strip() if code else title
                if not lab:
                    lab = str(wid)
                eps.append("%s$%s" % (_sanitize_play(lab), wid))
                if wid not in seen_wid:
                    seen_wid.add(wid)
                    works_brief.append((wid, lab))
            if eps:
                play_from.append(label)
                play_url.append("#".join(eps))

        # 115离线 源（框架不支持 folder 时 detailContent 兜底可见）：
        # ms115:{work_id} → playerContent 现场取该片磁力提交 115
        if self.enable_offline_115 and works_brief:
            eps115 = ["%s$ms115:%s?t=%d" % (_sanitize_play(lab), wid,
                                             int(time.time()))
                      for wid, lab in works_brief]
            play_from.append("115离线")
            play_url.append("#".join(eps115))

        class_name = {"av": "AV", "uncensored": "无码", "fc2": "FC2"}.get(
            primary, primary)
        info_lines = []
        info_lines.append("作品: %s" % name)
        if works_n:
            info_lines.append("收录: %d部（板块 %s）" % (works_n, class_name))
        if cc:
            cc_bits = []
            for k in ("av", "uncensored", "fc2"):
                n = _safe_int(cc.get(k), 0)
                if n:
                    cn = {"av": "AV", "uncensored": "无码", "fc2": "FC2"}.get(k, k)
                    cc_bits.append("%s %d" % (cn, n))
            if cc_bits:
                info_lines.append("分布: %s" % " / ".join(cc_bits))
        aliases = meta.get("aliases") if isinstance(meta.get("aliases"), list) else []
        alias_names = []
        for a in aliases:
            if not isinstance(a, dict):
                continue
            if _safe_int(a.get("works"), 0) <= 0:
                continue    # 网页：仅 works>0 的名义可点
            an = _to_text(a.get("name_ja") or a.get("name_en") or "")
            if an and not a.get("is_primary"):
                alias_names.append(an)
        if alias_names:
            info_lines.append("别名: %s" % "、".join(alias_names[:6]))
        if desc:
            info_lines.append(desc[:500])

        vod = {
            "vod_id": ent_id,
            "vod_name": name,
            "vod_pic": pic,
            "vod_content": "\n".join(info_lines),
            "vod_blurb": "%s | %d部" % (class_name, works_n) if works_n else class_name,
            "vod_desc": "\n".join(info_lines),
            "vod_year": "",
            "vod_director": name if kind == "maker" else "",
            "vod_actor": name if kind == "actress" else "",
            "vod_genre": "女优" if kind == "actress" else "厂商",
            "vod_remarks": ("%d部" % works_n) if works_n else "",
            "vod_tag": "",
            "vod_play_from": "$$$".join(play_from),
            "vod_play_url": "$$$".join(play_url) if play_url else "",
        }
        return {"list": [vod]}

    def _magnet_board_detail(self, vid):
        """磁力专区详情：mb:{western|cn}:{id} → GET /v1/ui/m/{cat}/{id}
        （网页 magnet-detail 同源）。播放源：磁力（hash 重建）+ 115离线（若开）。"""
        parts = vid.split(":", 2)
        if len(parts) != 3 or parts[1] not in ("western", "cn") or not parts[2]:
            # v1.9.1 空返回强制写 error：否则 _home_diagnostic 原样回空 list → 白屏
            if not _to_text(getattr(self._diag_local, "error", "")):
                self._diag_local.error = "bad_magnet_id"
            return {"list": []}
        cat, mid = parts[1], parts[2]
        now = time.time()
        with self._cache_lock:
            hit = self._mb_detail_cache.get(vid)
        # 磁力板详情字段基本不变：120s → 600s，反复进出不再每次打上游
        if hit and now - hit[0] < 600:
            return hit[1]
        path = "/v1/ui/m/%s/%s" % (cat, mid)
        data = self._api_get(path)
        # 首点失败单次重试：非 429 的超时/CF 抖动不再直接出诊断卡
        if (not isinstance(data, dict) or not data or data.get("error")) \
                and self._call_left() > 6.0 \
                and "rate_limited_429" not in _to_text(
                    getattr(self._diag_local, "error", "")):
            time.sleep(0.4)
            self._diag_local.error = ""
            data = self._api_get(path)
        if not isinstance(data, dict) or not data:
            if not _to_text(getattr(self._diag_local, "error", "")):
                self._diag_local.error = "empty_magnet_detail"
            return {"list": []}
        title = _to_text(data.get("title") or "").strip() or vid
        uri = _to_text(data.get("uri") or "")
        h = _to_text(data.get("hash") or "")
        # 磁力专区 hash 可能带 btih: 前缀或与 uri 不一致；两个来源统一提取
        # 40 位 hex / 32 位 base32，避免把整段 magnet 再拼进 xt=urn:btih:。
        if not re.fullmatch(r"(?:[0-9a-fA-F]{40}|[0-9a-zA-Z]{32})", h):
            m = (re.search(r"btih:([0-9a-fA-F]{40}|[0-9a-zA-Z]{32})", h)
                 or re.search(r"btih:([0-9a-fA-F]{40}|[0-9a-zA-Z]{32})", uri))
            h = m.group(1) if m else ""
        h = h.lower()
        size = _safe_int(data.get("size_bytes"), 0)
        seeders = _safe_int(data.get("seeders"), 0)
        leechers = _safe_int(data.get("leechers"), 0)
        source = _to_text(data.get("source") or "")
        source_url = _to_text(data.get("source_url") or "")
        last_seen = _safe_int(data.get("last_seen_at"), 0)
        files = data.get("files") if isinstance(data.get("files"), list) else []
        tags = data.get("tags") if isinstance(data.get("tags"), list) else []

        info_lines = []
        if size > 0:
            if size >= 1024 ** 3:
                info_lines.append("大小: %.1fGB" % (size / float(1024 ** 3)))
            else:
                info_lines.append("大小: %.0fMB" % (size / float(1024 ** 2)))
        info_lines.append("做种/下载: %d/%d" % (seeders, leechers))
        if source:
            info_lines.append("来源: %s" % source)
        if last_seen > 0:
            info_lines.append("收录: %s" % time.strftime(
                "%Y-%m-%d %H:%M", time.localtime(last_seen)))
        if tags:
            tag_names = {"zh_sub": "中字", "cracked": "去码", "ltx": "LTX",
                         "uncensored": "无码", "4k": "4K", "fhd": "FHD",
                         "hd": "HD", "vr": "VR"}
            info_lines.append("标签: %s" % "、".join(
                tag_names.get(_to_text(t), _to_text(t)) for t in tags))
        if files:
            names = []
            for f in files[:8]:
                if isinstance(f, dict):
                    names.append(_to_text(f.get("path") or f.get("name") or ""))
            names = [n for n in names if n]
            if names:
                info_lines.append("文件: %s" % "、".join(names))
            if len(files) > 8:
                info_lines.append("…共%d个文件" % len(files))
        if source_url:
            info_lines.append("源页: %s" % source_url)
        if self.enable_offline_115:
            info_lines.append("115离线：提交到115云端，完成后自动直连播放 (v%s)" % VERSION)

        play_from = []
        play_url = []
        mb_src = {}
        if h:
            # 对齐 AV 档案：size 以 MB 计（_format_size_mb 约定），size_bytes 保留
            # 原始字节给 115 标签；name 取种子文件名，与 AV 的 file_name 同源。
            fname = ""
            for f in files:
                if isinstance(f, dict):
                    fname = _to_text(f.get("path") or f.get("name") or "")
                    if fname:
                        break
            g = {"hash": h,
                 "size": (size / (1024.0 * 1024)) if size > 0 else 0,
                 "size_bytes": size,
                 "name": fname or title, "tags": tags}
            if self.enable_magnet:
                mb_src["magnet"] = ("磁力", "%s$%s" % (
                    _sanitize_play(_magnet_label(g, 0)),
                    _sanitize_play(_magnet_with_trackers(h))))
            if self.enable_offline_115:
                mag = "magnet:?xt=urn:btih:" + h
                # mb:（欧美/国产）无番号字段：严格从标题提 code 作 number，
                # 命名对齐 AV（番号_标题_标签）；提不出则仍为 ''。
                # 尺寸对齐展示 [3.42G]：off label 用 _size_tag 裸串
                # （3.42G），与 115 选集小标题同源；无尺寸回退 _magnet_label。
                size_plain = _size_tag(size, bracket=False)
                off_label = size_plain or _magnet_label(g, 0)
                b64 = _off_id_encode(mag, title, off_label,
                                     self._extract_strict_code(title))
                mb_src["115"] = ("115离线", "%s$%s%s?t=%d" % (
                    _sanitize_play(_offline_episode_label(
                        g, 0, size_text=size_plain)),
                    OFF_PREFIX_115, b64, int(time.time())))

        # v1.9.14：磁力专区同样按 play_order 出（默认 115离线 在前）
        for k in [x.strip() for x in _to_text(self.play_order).split(",")
                  if x.strip()] + ["115", "magnet"]:
            hit_src = mb_src.get(k)
            if hit_src and hit_src[0] not in play_from:
                play_from.append(hit_src[0])
                play_url.append(hit_src[1])

        pics = data.get("preview_images")
        dpic = self._proxy_pic(
            _to_text(pics[0]) if isinstance(pics, (list, tuple))
            and pics else "")

        vod = {
            "vod_id": vid,
            "vod_name": title,
            "vod_pic": dpic,
            "vod_content": "\n".join(info_lines),
            "vod_blurb": " | ".join([b for b in (
                source, ("%dB" % size) if size else "",
                "做种%d" % seeders if seeders else "") if b]),
            "vod_desc": "\n".join(info_lines),
            "vod_year": "",
            "vod_director": "",
            "vod_actor": "",
            "vod_genre": "磁力",
            "vod_remarks": source or ("做种%d" % seeders if seeders else ""),
            "vod_tag": "",
            "vod_play_from": "$$$".join(play_from),
            "vod_play_url": "$$$".join(play_url) if play_url else "",
        }
        result = {"list": [vod]}
        # 有播放源才落缓存：偶发缺 hash 的空详情不钉 120s
        if play_url:
            with self._cache_lock:
                self._mb_detail_cache[vid] = (time.time(), result)
                if len(self._mb_detail_cache) > 64:
                    self._mb_detail_cache.pop(
                        next(iter(self._mb_detail_cache)), None)
        return result

    # ---------- 详情 ----------
    def detailContent(self, ids):
        # 盒子上客户端详情超时约 20s：这里留 2s 收尾（渲染/回传），
        # 预算用满只会让客户端先放弃，用户看到的就是一直转圈。
        self._begin_call(18)
        # Python 异常不得穿 Chaquopy/Java 边界（对齐 categoryContent v1.7.3）
        # 入口清 stale error：同线程上一请求残留的 error 不得污染本次诊断
        self._diag_local.error = ""
        try:
            vid = str(ids[0]) if isinstance(ids, (list, tuple)) and ids else str(ids or "")
            if not vid:
                return {"list": []}
            # 女优/厂商实体（ent:kind:id）→ 作品选集详情
            if vid.startswith("ent:"):
                return self._home_diagnostic(self._entity_detail(vid), "实体详情")
            # 磁力专区条目（mb:western|cn:id）→ 网页 magnet-detail 同源
            if vid.startswith("mb:"):
                return self._home_diagnostic(
                    self._magnet_board_detail(vid), "磁力详情")
            return self._detail_work(vid)
        except Exception as e:
            self._diag_local.error = ("detail %s: %s" % (
                type(e).__name__, _to_text(e)))[:500]
            return self._home_diagnostic({"list": []}, "详情")

    def _detail_timeout(self):
        """详情单请求上限：低配盒子 6s、标准 8s。
        原来走 self.timeout=20s，一次黑洞就吃满整个详情预算，页面一直转圈。"""
        return 6.0 if _dev_low() else 8.0

    def _meta_as_work(self, vid, meta):
        """列表 meta 当 work 用：work 接口偶发失败时详情页仍能进、能播。
        pic 用原始封面地址（meta 里存的是处理后短链，不能再过一遍 _proxy_pic）。"""
        meta = meta or {}
        return {
            "id": vid,
            "_meta_only": True,
            "code": _to_text(meta.get("number") or ""),
            "title": _to_text(meta.get("title") or ""),
            "cover_url": _to_text(meta.get("cover_raw")
                                  or meta.get("pic") or ""),
            "release_date": _to_text(meta.get("release_date") or ""),
            "content_class": _to_text(meta.get("content_class") or ""),
            "playable": bool(meta.get("playable")),
        }

    def _grab_links(self, vid, number, work, cache=None):
        """详情页取磁链：缓存优先，最多两次网络；rt 疑似过期时刷 work 换新令牌。
        v1.9.14：磁力 + 115离线 两个源就是靠这份 links 生成的，必须尽量拿到；
        但也不能把详情预算耗光——整段硬上限 9s，失败即停，后台预热继续补。"""
        number = _to_text(number)
        if not number:
            return []
        cache = cache or {}
        # ① 内存/磁盘缓存命中：0 次网络，磁力+115 立刻有
        cached = self._links_cached(number)
        if cached:
            return cached
        if not self.enable_magnet and not self.enable_offline_115:
            return []
        end_t = time.time() + 9.0

        def _left_cap(want):
            """本段剩余可用时间 → 本次请求超时（不低于 2s，不超过 want）。"""
            room = end_t - time.time()
            return min(float(want), max(2.0, room - 0.5))

        rt = _to_text(work.get("res_token") or cache.get("res_token") or "")
        # ② 缺 rt 时按番号反查完整 work（meta 兜底路径也走这里，短超时）
        if not rt and self._call_left() > 7.0 and end_t - time.time() > 4.0:
            try:
                rec = self._get_work_by_code(number,
                                             timeout=_left_cap(3.5)) or {}
                rt = _to_text(rec.get("res_token") or "")
                if rt:
                    work["res_token"] = rt
                    if not _to_text(work.get("code") or ""):
                        work["code"] = _to_text(rec.get("code") or "") or number
            except Exception:
                pass
        # ③ 用当前 rt 取一次
        if self._call_left() > 2.0 and end_t - time.time() > 1.5:
            links = self._work_links(number, res_token=rt,
                                     timeout=_left_cap(self._detail_timeout()))
            if links:
                return links
        # ④ rt 可能已过期（work 缓存 30min）：force 刷一次 work 换新 rt 再取
        if self._call_left() > 8.0 and end_t - time.time() > 5.0:
            try:
                fresh = self._get_work(vid, force=True, timeout=_left_cap(4.0),
                                       retry=False) or {}
            except Exception:
                fresh = {}
            rt2 = _to_text(fresh.get("res_token") or "")
            if rt2 and rt2 != rt:
                work["res_token"] = rt2
                if self._call_left() > 2.5 and end_t - time.time() > 1.5:
                    links = self._work_links(
                        number, res_token=rt2, force=True,
                        timeout=_left_cap(self._detail_timeout()))
                    if links:
                        return links
        # ⑤ 源站异步队列：本页内等一会儿再取一次，不让用户退出去重进
        st = _to_text(((getattr(self, "_links_meta", None) or {})
                       .get(number) or {}).get("status") or "")
        if st in ("queued", "pending") and self._call_left() > 6.0 \
                and end_t - time.time() > 3.5:
            time.sleep(1.0)
            links = self._work_links(number, res_token=rt, timeout=_left_cap(3.5),
                                     force=True)
            if links:
                return links
        # ⑥ 后台预热补抓（不占本次预算）
        try:
            self._prefetch_kick([{"vod_id": vid}], force=True)
        except Exception:
            pass
        return []

    def _detail_work(self, vid):
        cache = self._vid_meta.get(vid) or {}
        # 列表阶段已在后台抓这部时先等它（最多 4s）：比另起一路重复请求快，
        # 也不会在盒子上叠两条同样的慢请求。
        self._prefetch_wait(vid, 4.0)
        # retry=False：详情只有 20s 总预算，一次失败再重试就是双倍等待，
        # 盒子上的表现就是转圈到超时（原来这里会 8s + 8s）
        work = self._get_work(vid, timeout=self._detail_timeout(),
                              retry=False)
        if work and work.get("error"):
            work = {}
        if not work and not cache and self._call_left() > 10:
            # 再给后台预热 2s：刚点进来的这一部可能已经发出去了
            self._prefetch_wait(vid, 2.0)
            work = self._get_work(vid, timeout=self._detail_timeout(),
                                  retry=False)
            if work and work.get("error"):
                work = {}
        if not work and cache:
            # v1.9.13：work 失败不再整页白屏/诊断卡——列表 meta 已够出详情，
            # 预览/在线源只认番号，磁力后面同页补
            work = self._meta_as_work(vid, cache)
        if not work and not cache:
            # API 失败时 _http_get 已写 _diag_local.error；空详情出诊断卡而非白页
            return self._home_diagnostic({"list": []}, "详情")

        number = _to_text(work.get("code") or cache.get("number") or "")
        title = _to_text(work.get("title") or cache.get("title") or number or vid)
        # res_token 缺失兜底：详情接口偶发失败时 work 为空/被裁字段，只靠列表
        # meta 拿不到 rt → /v1/ui/res 必 403，磁力与 115 源全空。
        # 这里按番号反查一次完整 work（走 /v1/ui/c?code= 精确命中）。
        # meta 里如果带了 res_token 就直接用（列表接口有的话，省一次往返）
        if not _to_text(work.get("res_token") or ""):
            rt_meta = _to_text(cache.get("res_token") or "")
            if rt_meta:
                work["res_token"] = rt_meta
        if number and not _to_text(work.get("res_token") or "") \
                and not work.get("_meta_only") \
                and self._call_left() > 12:
            try:
                rec = self._get_work_by_code(number, timeout=5.0) or {}
                if _to_text(rec.get("res_token") or ""):
                    work = rec
                    if not _to_text(rec.get("code") or ""):
                        number = _to_text(rec.get("code") or number)
                    title = _to_text(
                        rec.get("title") or title or number or vid)
            except Exception:
                pass
        pic = self._proxy_pic(_to_text(
            work.get("cover_url") or cache.get("pic") or ""))
        date = _to_text(work.get("release_date") or cache.get("release_date") or "")
        content_class = _to_text(work.get("content_class") or cache.get("content_class") or "av")
        playable = bool(work.get("playable") or cache.get("playable"))
        # playable_until 为毫秒时间戳（实测 1824694221058）；>1e11 判毫秒否则按秒。
        # 网页端只拿它做过期判定（playable_until > Date.now()），过期即摘可播徽章。
        # works/{id} 可能不带该字段而列表期 meta 有 → 回退读 cache，避免过期误报可播
        pu_ms = _safe_int(
            work.get("playable_until") or cache.get("playable_until"), 0)
        if pu_ms > 100000000000:
            pu_sec = pu_ms / 1000.0
        else:
            pu_sec = float(pu_ms)
        playable_until_txt = (
            time.strftime("%Y-%m-%d %H:%M", time.localtime(pu_sec))
            if pu_ms > 0 else "")
        if playable and pu_ms > 0 and pu_ms <= int(time.time() * 1000):
            playable = False        # 已过期：对齐网页，不再列「在线可播」源
        dur = self._work_duration(work) or _safe_int(cache.get("duration"), 0)
        desc = _to_text(work.get("description") or "")

        # 实体信息
        ents = work.get("entities") if isinstance(work.get("entities"), dict) else {}
        def _enames(kind):
            rows = ents.get(kind) or []
            out = []
            for a in rows:
                if isinstance(a, dict):
                    # FANZA 实体用 name_ja / name_en，不是 JavDB 的 name
                    n = _to_text(a.get("name_ja") or a.get("name")
                                 or a.get("name_en") or a.get("name_kana") or "")
                    if n:
                        out.append(n)
                elif isinstance(a, str) and a:
                    out.append(a)
            return out
        actors = _enames("actress")
        directors = _enames("director")
        genres = _enames("genre")
        labels = _enames("label")
        makers = _enames("maker")

        # 磁力（rt=work.res_token，缺则 403 RES_TOKEN_REQUIRED）
        # v1.9.14：详情页必须能出「磁力」「115离线」两个源。
        # 顺序：内存/磁盘缓存 → 用当前 rt 取一次 → rt 疑似过期就 force 刷 work 换新 rt
        # 再取一次（全局最多两次网络，失败即停，不再拿旧 rt 连打 4 次把预算耗光）。
        links = []
        if number:
            links = self._grab_links(vid, number, work, cache)
        magnets = [g for g in links
                   if _to_text(g.get("uri") or "").startswith("magnet:")]
        if not magnets:
            magnets = [g for g in links if _to_text(g.get("hash") or "")]
        # 这一刻没取到磁链（站点校验/异步队列/网络）≠ 源站没有。
        # 只要源站没明确关掉磁力服务，页签照样留一个「现取」入口：
        # 详情只有 18s 预算，播放阶段有 90s，点播放再取成功率完全不是一个量级。
        pending_mag = False
        if not magnets and number:
            st = _to_text(((getattr(self, "_links_meta", None) or {})
                           .get(number) or {}).get("status") or "")
            pending_mag = st != "disabled"


        info_lines = []
        if number:
            info_lines.append("番号: %s" % number)
        if date:
            info_lines.append("发行: %s" % date[:10])
        if dur:
            # duration_sec 恒为秒（网页端 Math.round(e/60) 分钟）→ 四舍五入转分，勿再按值域猜
            info_lines.append("时长: %d分钟" % max(1, int(dur / 60.0 + 0.5)))
        if makers:
            info_lines.append("片商: %s" % "、".join(makers))
        if labels:
            info_lines.append("厂牌: %s" % "、".join(labels))
        if directors:
            info_lines.append("导演: %s" % "、".join(directors))
        if actors:
            info_lines.append("演员: %s" % "、".join(actors))
        if genres:
            info_lines.append("类别: %s" % "、".join(genres))
        if playable:
            until = ("至 %s" % playable_until_txt) if playable_until_txt else ""
            info_lines.append("在线可播%s" % until)
        if magnets:
            # 标注死链（seeders=0 / health=unknown），与「有做种」区分
            def _dead(g):
                return (_to_text(g.get("health") or "") == "unknown"
                        or _safe_int(g.get("seeders"), 0) <= 0)
            dead_n = sum(1 for g in magnets if _dead(g))
            if dead_n >= len(magnets):
                info_lines.append(
                    "磁力 %d 条（均无做种，115可能下不动）" % len(magnets))
            elif dead_n:
                info_lines.append(
                    "磁力 %d 条（%d 条无做种）" % (len(magnets), dead_n))
            else:
                info_lines.append("磁力 %d 条" % len(magnets))
        elif number:
            # 网页端磁力是异步队列：排队/限流 ≠ 真的「暂无」，按 status 分支文案
            lm = (getattr(self, "_links_meta", None) or {}).get(number) or {}
            st = _to_text(lm.get("status") or "")
            if st in ("queued", "pending") or lm.get("refreshing"):
                info_lines.append("磁力抓取中（源站异步抓取，已在后台排队）")
            elif st in ("budget", "queue_full"):
                info_lines.append("磁力抓取受限（源站额度/队列满）")
            elif st == "timeout":
                info_lines.append("磁力抓取超时（源站未响应）")
            elif st == "cooldown":
                info_lines.append("磁力抓取冷却中（源站限流）")
            elif st == "disabled":
                info_lines.append("磁力服务未开放")
            elif st == "unavailable":
                # v1.9.14：接口/校验失败 ≠ 源站没磁链。别再显示「暂无磁力」误导，
                # 也别让用户退出去重进——后台预热会自动补抓。
                info_lines.append("磁力源暂时取不到（站点校验/网络），后台自动重试中")
            elif pending_mag:
                # 源站这一刻没回磁链，但页签留了「现取」入口：
                # 播放阶段预算宽松，点播放会自动再取一轮
                info_lines.append(
                    "磁力暂未返回（点「磁力」或「115离线」会自动现取）")
            else:
                msg = "暂无磁力（源站未提供磁链）"
                if _safe_int(lm.get("other_works"), 0) > 0:
                    msg += "；同番号其他作品有磁链"
                info_lines.append(msg)
        if desc:
            info_lines.append(desc[:500])
        if self.enable_offline_115:
            info_lines.append("115离线：提交到115云端，完成后自动直连播放 (v%s)" % VERSION)

        # 播放源（v1.9.14 顺序可配，默认 115离线 → 磁力 → 预览 → 在线）
        # 原来默认第一个页签是「预览」伪链，客户端一进去就播预览/在线，
        # 用户要的磁力与115离线排在后面根本没用上；现在按 self.play_order 出。
        # （在线不受 playable 门控：实测 resolve 对 playable=false 仍返回 HLS；
        #  playable 过期只影响 info 文案/徽章，不挡源。磁力/115 与 javdbui 同构）
        src = {}

        # 预览与在线一样先挂伪链：是否存在、候选是否失效延后到点击播放时
        # 探测。详情页不再为预览额外等待一次站点 API/WebView 往返。
        if number:
            src["preview"] = ("预览",
                              "预览$%s" % _sanitize_play(PREVIEW_PREFIX + number))
            # 在线解析（伪链，playerContent 取 variants）：只要番号在就挂，
            # 播放时 resolve 无源再报错回退——对齐网页「完整影片」页签始终可见
            src["online"] = ("在线", "在线$%s" % _sanitize_play(
                RESOLVE_PREFIX + "%s|%s" % (number, content_class)))

        # 磁力源（与 javdbui 一致：只用 hash 重建干净磁力，不带上游 dn=）
        if self.enable_magnet and not magnets and pending_mag:
            src["magnet"] = ("磁力", "磁力$%s" % _sanitize_play(
                MAGNET_LIVE_PREFIX + number))
        if self.enable_magnet and magnets:
            eps = []
            for i, g in enumerate(magnets):
                h = _to_text(g.get("hash") or "")
                if not h:
                    continue
                mag = _magnet_with_trackers(h)
                label = _magnet_label(g, i)
                eps.append("%s$%s" % (_sanitize_play(label), _sanitize_play(mag)))
            if eps:
                src["magnet"] = ("磁力", "#".join(eps))

        # 115离线源（与 javdbui 一致：裸 btih 磁力入 115，label/番号参与命名）
        if self.enable_offline_115 and not magnets and pending_mag:
            src["115"] = ("115离线", "115离线$%s" % _sanitize_play(
                OFFLINE_LIVE_PREFIX + number))
        if self.enable_offline_115 and magnets:
            eps = []
            for i, g in enumerate(magnets):
                h = _to_text(g.get("hash") or "")
                if not h:
                    continue
                mag = "magnet:?xt=urn:btih:" + h
                label = _magnet_label(g, i)
                b64 = _off_id_encode(mag, title, label, number)
                eps.append("%s$%s%s?t=%d" % (
                    _sanitize_play(_offline_episode_label(g, i)),
                    OFF_PREFIX_115, b64, int(time.time())))
            if eps:
                src["115"] = ("115离线", "#".join(eps))

        play_from = []
        play_url = []
        for k in [x.strip() for x in _to_text(
                self.play_order).split(",") if x.strip()]:
            hit = src.get(k)
            if not hit:
                continue
            play_from.append(hit[0])
            play_url.append(hit[1])
        # 万一 play_order 被配成无效值：按默认顺序兜底，绝不丢源
        for k in ("115", "magnet", "preview", "online"):
            hit = src.get(k)
            if hit and hit[0] not in play_from:
                play_from.append(hit[0])
                play_url.append(hit[1])

        # 一行摘要：对齐 javdbui（番号 | 日期 | 片商 | 导演 | 演员）
        _blurb = " | ".join([b for b in (
            number, (date or "")[:10],
            makers[0] if makers else "",
            directors[0] if directors else "",
            "、".join(actors[:4]),
        ) if b])

        class_name = {"av": "AV", "uncensored": "无码", "fc2": "FC2"}.get(
            content_class, content_class)
        vod = {
            "vod_id": vid,
            "vod_name": title,
            "vod_pic": pic,
            "vod_content": "\n".join(info_lines),
            "vod_blurb": _blurb,
            "vod_desc": "\n".join(info_lines),
            "vod_year": (date or "")[:4],
            "vod_director": "、".join(directors),
            "vod_actor": "、".join(actors),
            "vod_genre": "、".join(genres),
            "vod_remarks": number or class_name,
            "vod_tag": "",
            "vod_play_from": "$$$".join(play_from),
            "vod_play_url": "$$$".join(play_url) if play_url else "",
        }
        return {"list": [vod]}

    # ---------- 搜索（对齐网页：多 class 合并；上游无 offset → 客户端切片分页） ----------
    def searchContent(self, key, quick=False, pg="1"):
        # Python 异常不得穿 Chaquopy/Java 边界（对齐 categoryContent v1.7.3）
        try:
            return self._search_content(key, quick, pg)
        except Exception as e:
            self._diag_local.error = ("search %s: %s" % (
                type(e).__name__, _to_text(e)))[:500]
            page = max(1, _safe_int(pg, 1) or 1)
            return {"list": [], "page": page, "pagecount": 1,
                    "limit": self.search_limit, "total": 0}

    def _search_content(self, key, quick=False, pg="1"):
        page = _safe_int(pg, 1)
        if page < 1:
            page = 1
        keyword = _to_text(key)
        if not keyword:
            return {"list": [], "page": page, "pagecount": 1,
                    "limit": self.search_limit, "total": 0}

        ck = "%s|%d" % (keyword, page)
        now = time.time()
        with self._cache_lock:
            hit = self._search_cache.get(ck)
        if hit and now - hit[0] < 300:
            lst, total, pagecount = hit[1], hit[2], hit[3]
            return {"list": lst, "page": page, "pagecount": pagecount,
                    "limit": len(lst), "total": total}

        # /v1/ui/q 只认 limit，不支持 offset/page → 拉 page*limit 后切片；
        # 触顶 SEARCH_FETCH_MAX（500）防深页请求体积膨胀
        fetch_limit = min(self.search_limit * page, SEARCH_FETCH_MAX)
        classes = ["av"]
        if self.enable_uncensored:
            classes.append("uncensored")
        classes.append("fc2")

        merged = {}
        total_est = 0
        for cls in classes:
            data = self._api_get("/v1/ui/q", {
                "q": keyword, "class": cls, "limit": fetch_limit,
            })
            works = data.get("items") or data.get("works") or []
            total_est += _safe_int(data.get("total"), len(works))
            for w in works:
                if not isinstance(w, dict):
                    continue
                wid = _to_text(w.get("id") or "")
                if wid and wid not in merged:
                    merged[wid] = w

        # 按 release_date 倒序（对齐网页）
        def _sort_key(w):
            return _to_text(w.get("release_date") or "")
        rows = sorted(merged.values(), key=_sort_key, reverse=True)

        start = (page - 1) * self.search_limit
        chunk = rows[start:start + self.search_limit]
        lst = self._works_to_list(chunk)
        # 触顶 SEARCH_FETCH_MAX（500）时 total_est 含未抓取部分会虚高
        # → total 取实际已抓行数；未触顶才用接口 total 估计
        if self.search_limit * page >= SEARCH_FETCH_MAX:
            total = len(rows)
        else:
            total = total_est or len(rows)
        # 空 chunk = 没有下一页数据（fetch 触顶 500 或上游已空）→ 收口 pagecount，
        # 否则 total 仍是全量估计、深页会一直报 page+1
        pagecount = self._search_pagecount(total, page) if chunk else page
        with self._cache_lock:
            # 超 cap 淘汰最旧若干条，而非 clear 全清（避免整缓存抖动）
            while len(self._search_cache) > 64:
                self._search_cache.pop(next(iter(self._search_cache)), None)
            self._search_cache[ck] = (now, lst, total, pagecount)
        return {"list": lst, "page": page,
                "pagecount": pagecount,
                "limit": len(lst), "total": total}

    def _search_pagecount(self, total, page):
        # search 无可靠 page 上限：有下一页数据就多给 1 页（用 self.search_limit，勿硬编码 30）
        return page + 1 if total > page * self.search_limit else page

    # ==================== 115 离线 ====================

    def _offline_session(self):
        if self.s115 is not None:
            return self.s115
        if not requests:
            return None
        s = requests.Session()
        s.trust_env = False
        p = _norm_proxy(self.offline_proxy)
        if p:
            s.proxies = {"http": p, "https": p}
        self.s115 = s
        return s

    def _release_play_memory(self):
        if self.s115 is not None:
            try:
                self.s115.close()
            except Exception:
                pass
            self.s115 = None
        try:
            self._off_cache.clear()
            self._off_name.clear()
            self._off_syn.clear()
            self._off_verified.clear()
        except Exception:
            pass
        try:
            import gc
            gc.collect()
        except Exception:
            pass

    def _offline_headers(self):
        return {
            "Cookie": self.cookie_115,
            "User-Agent": OFFLINE_UA,
            "Content-Type": "application/x-www-form-urlencoded",
            "Referer": "https://115.com/",
            "Origin": "https://115.com",
        }

    @staticmethod
    def _magnet_hash(magnet):
        m = re.search(r"btih:([0-9a-fA-F]{40}|[0-9a-zA-Z]{32})", magnet or "")
        return m.group(1).lower() if m else ""

    @staticmethod
    def _magnet_dn(magnet):
        m = re.search(r"[?&]dn=([^&]+)", magnet or "")
        if not m:
            return ""
        try:
            return unquote(m.group(1)).replace("+", " ").strip()
        except Exception:
            return ""

    def _offline_add(self, magnet):
        sess = self._offline_session()
        if sess is None:
            return {}
        data = {
            "url[0]": magnet,
            "wp_save_path": self.offline_save_path,
            "appVer": self.offline_app_ver,
        }
        r = sess.post(OFFLINE_ADD_API, data=data, headers=self._offline_headers(),
                      timeout=self.offline_timeout, verify=self.verify)
        try:
            return r.json()
        except Exception:
            return {}

    def _offline_list(self, page=1):
        sess = self._offline_session()
        if sess is None:
            return {}
        data = {"page": page, "appVer": self.offline_app_ver}
        r = sess.post(OFFLINE_LIST_API, data=data, headers=self._offline_headers(),
                      timeout=self.offline_timeout, verify=self.verify)
        try:
            return r.json()
        except Exception:
            return {}

    def _offline_find_task(self, info_hash, max_page=2):
        """按 info_hash 找离线任务。
        max_page<=0：按响应 page_count 全页扫描（上限 OFFLINE_FIND_MAX_PAGES），
        用于删除确认 / 已存在定位——任务在第 3 页外时小页数扫描会漏检、误判。"""
        info_hash = _to_text(info_hash or "").strip().lower()
        if not info_hash:
            return None
        cap = max_page
        page = 1
        while True:
            if cap > 0 and page > cap:
                break
            if page > OFFLINE_FIND_MAX_PAGES:
                break
            try:
                res = self._offline_list(page)
            except Exception:
                return None
            if page == 1 and cap <= 0:
                pc = _safe_int(res.get("page_count"), 0)
                cap = min(pc, OFFLINE_FIND_MAX_PAGES) if pc > 0 else 1
            tasks = res.get("tasks") or res.get("list") or []
            if not tasks:
                break
            for t in tasks:
                h = (t.get("info_hash") or t.get("hash") or "").lower()
                if h and h == info_hash:
                    return t
            page += 1
        return None

    def _offline_task_del(self, info_hash):
        """删除 115 离线任务（失败任务卡死时删旧重提）。
        web 端参数为 hash[0]=info_hash；del_source_file=0 不动已下完的源文件。"""
        info_hash = _to_text(info_hash or "").strip().lower()
        if not info_hash:
            return False
        sess = self._offline_session()
        if sess is None:
            return False
        data = {"hash[0]": info_hash, "del_source_file": "0"}
        try:
            r = sess.post(OFFLINE_TASK_DEL_API, data=data,
                          headers=self._offline_headers(),
                          timeout=self.offline_timeout, verify=self.verify)
            out = _safe_json(r.text, {})
            if not isinstance(out, dict):
                return False
            if out.get("state") or _safe_int(out.get("errcode"), -1) == 0:
                # 删后确认已不在列表（task_del 对不存在 hash 也可能回 suc）；
                # max_page=0 → 按 page_count 全页扫，任务在深页时小页数会漏检误判
                try:
                    return self._offline_find_task(info_hash, max_page=0) is None
                except Exception:
                    return True
        except Exception:
            return False
        return False

    @staticmethod
    def _task_pickcode(task):
        if not task:
            return ""
        return _to_text(task.get("pick_code") or task.get("pickcode")
                        or task.get("pc") or "")

    def _offline_task_state(self, task):
        if not task:
            return False, False, "任务未找到"
        status = task.get("status")
        if status is None:
            status = task.get("stat")
        try:
            status = int(status)
        except Exception:
            status = -1
        percent = task.get("percent")
        if percent is None:
            percent = task.get("percentDone", task.get("display_percent"))
        try:
            percent = float(percent)
        except Exception:
            percent = 0.0
        name = task.get("name") or task.get("file_name") or ""
        if status == 2 or percent >= 100:
            return True, False, name
        if status in (3, 4, -1):
            return False, True, (task.get("error_msg") or task.get("error")
                                 or task.get("message") or "离线任务失败")
        return False, False, name

    def _offline_wait_done(self, info_hash, timeout=None):
        if timeout is None:
            timeout = getattr(self, "offline_poll_timeout",
                              OFFLINE_POLL_TIMEOUT)
        deadline = time.time() + timeout
        last_name = ""
        while time.time() < deadline:
            try:
                task = self._offline_find_task(info_hash, max_page=1)
            except Exception:
                task = None
            done, failed, msg = self._offline_task_state(task)
            if done:
                return True, msg or last_name
            if failed:
                return False, msg
            if msg:
                last_name = msg
            time.sleep(OFFLINE_POLL_INTERVAL)
        return False, last_name

    @staticmethod
    def _guess_keyword_from_name(name):
        if not name:
            return ""
        name = _to_text(name).strip()
        if "@" in name:
            name = name.rsplit("@", 1)[-1].strip() or name
        name = re.sub(r"^[A-Za-z0-9-]{2,20}\.[A-Za-z]{2,10}[\s_]+", "",
                      name) or name
        base = os.path.splitext(name)[0]
        ext = os.path.splitext(name)[1].lower()
        if ext and ext in OFFLINE_VIDEO_EXTS:
            return (base.replace("_", " ").strip() or name)[:60]
        base = base.replace("_", " ").replace(".", " ").strip()
        m = re.search(r"(FC2)[- ]?(PPV)?[- ]?(\d{5,8})", base, re.I)
        if m:
            return "FC2-PPV-%s" % m.group(3)
        m = re.search(r"([A-Za-z]{2,10})[-_ ](\d{2,5})\b", base)
        if m:
            return "%s-%s" % (m.group(1).upper(), m.group(2))
        m = re.search(r"([A-Za-z]{2,6})(\d{2,5})\b", base)
        if m:
            return "%s-%s" % (m.group(1).upper(), m.group(2))
        return base[:40]

    @staticmethod
    def _extract_strict_code(name):
        """严格提取番号/编码（命名用）；无匹配返回 ''，不做 base[:40] 弱回退。"""
        if not name:
            return ""
        name = _to_text(name).strip()
        if "@" in name:
            name = name.rsplit("@", 1)[-1].strip() or name
        name = re.sub(r"^[A-Za-z0-9-]{2,20}\.[A-Za-z]{2,10}[\s_]+", "",
                      name) or name
        base = os.path.splitext(name)[0]
        base = base.replace("_", " ").replace(".", " ").strip()
        m = re.search(r"(FC2)[- ]?(PPV)?[- ]?(\d{5,8})", base, re.I)
        if m:
            return "FC2-PPV-%s" % m.group(3)
        m = re.search(r"([A-Za-z]{2,10})[-_ ](\d{2,5})\b", base)
        if m:
            return "%s-%s" % (m.group(1).upper(), m.group(2))
        m = re.search(r"([A-Za-z]{2,6})(\d{2,5})\b", base)
        if m:
            return "%s-%s" % (m.group(1).upper(), m.group(2))
        return ""

    @staticmethod
    def _is_strong_work_code(number):
        """番号/编码是否够强（可先搜网盘/按名回退）；弱身份禁模糊匹配写缓存。"""
        n = _to_text(number or "").strip()
        if not n:
            return False
        return bool(re.match(
            r"^(?:FC2-PPV-\d{5,8}|[A-Za-z]{2,10}[-_ ]?\d{2,5})$",
            n, re.I))

    def _find_pickcode_by_name(self, name, retries=3, interval=1, exact=""):
        keyword = self._guess_keyword_from_name(name)
        if not keyword:
            return ""
        exact = _to_text(exact)
        for _ in range(max(1, retries)):
            fallback = ""
            for stype in (4, 0):
                for it in self._search_rows(keyword, stype):
                    if int(it.get("fc") or 0) != 1:
                        continue
                    pc = it.get("pc") or it.get("pick_code") or it.get("pickcode")
                    if not pc:
                        continue
                    if exact and _to_text(it.get("n") or it.get("name")) == exact:
                        return pc
                    if not fallback:
                        fallback = pc
            if fallback:
                return fallback
            if interval:
                time.sleep(interval)
        return ""

    def _resolve_pickcode(self, pickcode):
        if not self.cookie_115:
            return _play_err("未配置115 Cookie（文件 DEFAULT_COOKIE_115 / ext.cookie115 / Y115_COOKIE）")
        sess = self._offline_session()
        if not requests or sess is None:
            return _play_err("requests 模块不可用")

        body = _build_downurl_body({"pickcode": pickcode})
        url = "https://proapi.115.com/app/chrome/downurl?t=%d" % int(time.time())
        headers = {
            "Content-Type": "application/x-www-form-urlencoded",
            "Content-Length": str(len(body)),
            "Cookie": self.cookie_115,
            "User-Agent": OFFLINE_UA,
            "Referer": "https://115.com/",
            "Origin": "https://115.com",
        }
        try:
            r = sess.post(url, data=body, headers=headers, timeout=12, verify=self.verify)
        except Exception as e:
            return _play_err("115 取直链失败: %s" % e)

        try:
            decoded = _decode_downurl_response(r.text)
        except Exception as e:
            return _play_err("115 解密失败: %s" % e)

        real_url = _find_url_deep(decoded)
        if not real_url:
            msg = _find_msg_deep(decoded) or "未发现下载链接"
            return _play_err("115 限制: %s" % msg)

        new_cookie = _set_cookie_text(
            r.headers.get("Set-Cookie") if hasattr(r.headers, "get") else None
        )
        final_cookie = "; ".join(c for c in (self.cookie_115, new_cookie) if c)

        fmt = ""
        lower = real_url.lower().split("?")[0]
        if lower.endswith(".m3u8"):
            fmt = "application/x-mpegURL"
        elif lower.endswith(".mp4"):
            fmt = "video/mp4"
        elif lower.endswith(".flv"):
            fmt = "video/x-flv"

        result = {
            "parse": 0,
            "jx": 0,
            "playUrl": "",
            "url": real_url,
            "header": {
                "User-Agent": OFFLINE_UA,
                "Cookie": final_cookie,
                "Referer": "https://115.com/",
            },
        }
        if fmt:
            result["format"] = fmt
        result["type"] = self._offline_no_proxy_type()
        return result

    @staticmethod
    def _offline_note(prefix, name=""):
        name = _to_text(name).strip()
        return "%s：%s" % (prefix, name) if name else prefix

    def _set_off_last(self, text):
        self._off_last = _to_text(text)
        _trace_write(self._off_last)

    def _off_cache_put(self, info_hash, pc, name=""):
        self._off_cache[info_hash] = pc
        if name:
            self._off_name[info_hash] = name
        while len(self._off_cache) > 64:
            old = next(iter(self._off_cache))
            self._off_cache.pop(old, None)
            self._off_name.pop(old, None)
            self._off_syn.pop(old, None)

    def _off_trace(self, phase, t0):
        el = time.time() - t0
        text = "115离线：%s（%.0fs）" % (_to_text(phase), el)
        self._set_off_last(text)
        if not self.offline_debug:
            return
        try:
            try:
                from com.github.catvod.utils import Notify
            except Exception:
                from com.github.catvod import Notify
            Notify.show(text)
        except Exception:
            pass

    @staticmethod
    def _offline_proxy_base():
        try:
            from com.github.catvod import Proxy
            port = int(Proxy.getPort() or 0)
        except Exception:
            port = 0
        return "http://127.0.0.1:%d/proxy?" % port if port > 0 else "proxy://"

    @staticmethod
    def _offline_alt_types():
        return ("THUNDER", "PAN123", "PAN139", "BAIDU", "GUANGYA",
                "UC", "QUARK", "ALI", "PAN115", "CLOUD189")

    def _offline_no_proxy_type(self):
        enabled = set()
        cfg = getattr(self, "offline_local_proxy_cfg", "") or ""
        try:
            if isinstance(cfg, str):
                c = cfg.strip()
                cfg = json.loads(c) if c.startswith("{") else {}
            if isinstance(cfg, dict):
                for k, v in cfg.items():
                    on = False
                    if isinstance(v, dict):
                        e = v.get("enabled")
                        if e is True or (isinstance(e, str) and e.strip().lower() == "true"):
                            try:
                                on = int(v.get("concurrency") or 0) > 0 \
                                     and int(v.get("chunk_size") or 0) > 0
                            except Exception:
                                on = False
                    if on:
                        enabled.add(_to_text(k).upper())
        except Exception:
            pass
        for t in self._offline_alt_types():
            if t not in enabled:
                return t
        return "__off115__"

    @staticmethod
    def _offline_srt(text):
        text = _to_text(text).strip() or "115离线完成"
        return "1\n00:00:00,000 --> 00:00:08,000\n%s\n\n" % text

    def _offline_hint(self, res, note, info_hash=""):
        syn = _to_text(self._off_syn.get(info_hash, "")) if info_hash else ""
        res["desc"] = (note + "\n\n" + syn) if syn else note
        try:
            key = self._site_key()
            q = "do=py" + ("&siteKey=%s" % quote(key) if key else "")
            url = self._offline_proxy_base() + q + "&k=offnote&v=%s" % quote(note)
            res["subs"] = [{"name": "115离线", "url": url, "lang": "zh",
                            "format": "application/x-subrip", "flag": 0}]
        except Exception:
            pass
        return res

    # ---------- 115 网盘整理 ----------

    def _offline_webapi(self, path, params=None, data=None, timeout=8):
        sess = self._offline_session()
        if sess is None:
            return {}
        url = "https://webapi.115.com" + path
        headers = {
            "Cookie": self.cookie_115,
            "User-Agent": WEB_UA,
            "Referer": "https://115.com/",
            "Origin": "https://115.com",
            "Accept": "application/json, text/plain, */*",
        }
        try:
            if data is not None:
                headers["Content-Type"] = "application/x-www-form-urlencoded; charset=UTF-8"
                r = sess.post(url, data=data, headers=headers, timeout=timeout,
                              verify=self.verify)
            else:
                r = sess.get(url, params=params or {}, headers=headers,
                             timeout=timeout, verify=self.verify)
        except Exception:
            return {}
        out = _safe_json(r.text, {})
        return out if isinstance(out, dict) else {}

    def _offline_info(self, pickcode):
        if not pickcode:
            return {}
        data = self._offline_webapi("/files/get_info",
                                    params={"pick_code": pickcode, "format": "json"})
        row = data.get("data")
        if isinstance(row, list):
            row = row[0] if row else {}
        return row if isinstance(row, dict) else {}

    def _offline_dir(self, cid, limit=1000, deadline=0):
        rows, offset, step = [], 0, 200
        while offset < limit:
            if deadline and time.time() >= deadline:
                break
            data = self._offline_webapi("/files", params={
                "aid": 1, "cid": _to_text(cid or "0"), "offset": offset,
                "limit": step, "show_dir": 1, "format": "json"})
            chunk = data.get("data")
            if not isinstance(chunk, list) or not chunk:
                break
            rows.extend(chunk)
            total = _safe_int(data.get("count"), 0)
            offset += len(chunk)
            if total and offset >= total:
                break
            if len(chunk) < step:
                break
        return rows

    @staticmethod
    def _is_video_name(name):
        n = _to_text(name).lower()
        return any(n.endswith(ext) for ext in OFFLINE_VIDEO_EXTS)

    @classmethod
    def _pick_video(cls, rows):
        videos = [r for r in rows if _fc(r) == "1"
                  and cls._is_video_name(r.get("n") or r.get("name") or "")]
        return max(videos, key=lambda r: _safe_int(r.get("s") or r.get("size") or 0, 0),
                   default=None)

    def _offline_find_video(self, cid, depth=1, deadline=0):
        if not cid or (deadline and time.time() >= deadline):
            return None, ""
        rows = self._offline_dir(cid, deadline=deadline)
        best = self._pick_video(rows)
        if best:
            return best, _to_text(cid)
        if depth > 0:
            subs = [r for r in rows if _fc(r) == "0"]
            for sub in subs[:5]:
                found, src = self._offline_find_video(
                    sub.get("cid") or sub.get("fid"), depth - 1, deadline=deadline)
                if found:
                    return found, src
        return None, ""

    @staticmethod
    def _safe_name(name):
        n = re.sub(r"\s+", " ", _to_text(name))
        n = re.sub(r'[\\/:*?"<>|\r\n\t]', "", n)
        return n.strip()[:120].strip(" .")

    @classmethod
    def _offline_new_name(cls, title, orig, label="", number=""):
        title = cls._safe_name(title)
        orig = cls._safe_name(orig)
        label = cls._safe_name(label)
        number = cls._safe_name(number)
        if not title:
            name = orig
        elif label:
            ext = os.path.splitext(orig)[1]
            tail = label if (not ext or label.lower().endswith(ext.lower())) \
                else label + ext
            if tail == title:
                name = orig
            else:
                name = "%s_%s" % (title, tail)
                if len(name) > 140:
                    room = max(8, 140 - len(tail) - 1)
                    name = "%s_%s" % (title[:room], tail)
                if name == orig:
                    name = orig
        elif orig == title or orig.startswith(title + "_"):
            name = orig
        else:
            name = "%s_%s" % (title, orig)
        # 番号前置（ABF-390_xxx）；已带该番号则不重复加
        if number and name and not name.startswith(number):
            name = "%s_%s" % (number, name)
        return name

    def _offline_rename(self, fid, new_name):
        if not fid or not new_name:
            return False
        data = self._offline_webapi("/files/edit",
                                    data={"fid": fid, "file_name": new_name})
        return bool(data.get("state"))

    def _offline_move(self, pid, fid):
        if not fid:
            return False
        data = self._offline_webapi("/files/move", data={"pid": pid, "fid[0]": fid})
        return bool(data.get("state"))

    def _offline_trash(self, fid):
        if not fid:
            return False
        for i in range(2):
            data = self._offline_webapi("/rb/delete", data={"fid[0]": fid},
                                        timeout=4)
            if data.get("state"):
                return True
            if i == 0:
                time.sleep(0.3)
        return False

    def _pending_trash_save(self):
        try:
            with open(OFF_PENDING_FILE, "w", encoding="utf-8") as f:
                json.dump(self._off_pending_trash[:50], f)
        except Exception:
            pass

    def _pending_trash_add(self, fcid):
        fcid = _to_text(fcid)
        if not fcid or fcid in self._off_pending_trash:
            return
        self._off_pending_trash.append(fcid)
        self._off_pending_trash = self._off_pending_trash[:50]
        self._pending_trash_save()

    def _reap_pending_trash(self):
        if not self._off_pending_trash:
            return
        remaining = list(self._off_pending_trash)
        changed = False
        while remaining:
            fcid = remaining[0]
            ok = False
            try:
                ok = self._offline_trash(fcid)
            except Exception:
                ok = False
            if ok:
                remaining.pop(0)
                changed = True
            else:
                break
        if changed:
            self._off_pending_trash = remaining
            self._pending_trash_save()

    def _offline_parent(self, info, deadline=0):
        pid = _to_text(info.get("pid") or "")
        if pid:
            return pid
        cid = _to_text(info.get("cid") or "")
        if not cid:
            return ""
        for it in self._offline_dir("0", limit=500, deadline=deadline):
            if _to_text(it.get("cid") or it.get("fid") or "") == cid:
                return "0"
        return ""

    def _tidy_file(self, info, name, title="", label="", deadline=0,
                   number=""):
        pc = info.get("pc") or info.get("pick_code") or ""
        fid = _to_text(info.get("fid") or "")
        orig = _to_text(info.get("n") or info.get("name") or name)
        new = self._offline_new_name(title, orig, label, number)
        if new and new != orig and self._offline_rename(fid, new):
            orig = new
        try:
            self._pull_out_of_task_folder(info, name, title, deadline=deadline)
        except Exception:
            pass
        return pc, orig or _to_text(name)

    def _search_rows(self, keyword, stype=0, limit=50):
        sess = self._offline_session()
        if sess is None or not keyword:
            return []
        headers = {
            "User-Agent": WEB_UA,
            "Referer": "https://115.com/",
            "Origin": "https://115.com",
            "Accept": "application/json, text/plain, */*",
            "Cookie": self.cookie_115,
        }
        try:
            r = sess.get("https://webapi.115.com/files/search", params={
                "search_value": keyword, "type": stype, "offset": 0,
                "limit": limit, "aid": 1, "cid": 0, "format": "json",
            }, headers=headers, timeout=10, verify=self.verify)
            chunk = _safe_json(r.text, {}).get("data")
            return chunk if isinstance(chunk, list) else []
        except Exception:
            return []

    def _dir_row(self, fcid, code="", deadline=0):
        fcid = _to_text(fcid)
        if not fcid:
            return None, ""
        if code:
            for it in self._search_rows(code, 0):
                if _fc(it) == "0" and _to_text(it.get("cid") or "") == fcid:
                    return it, _to_text(it.get("pid") or "") or "0"
        for r in self._offline_dir("0", limit=200, deadline=deadline):
            if _fc(r) != "0":
                continue
            if _to_text(r.get("cid") or "") == fcid:
                return r, "0"
            for c in self._offline_dir(_to_text(r.get("cid") or ""),
                                       limit=200, deadline=deadline):
                if _fc(c) == "0" and _to_text(c.get("cid") or "") == fcid:
                    return c, _to_text(r.get("cid") or "") or "0"
        return None, ""

    def _pull_out_of_task_folder(self, info, name, title="", deadline=0):
        if deadline and time.time() >= deadline:
            return
        fid = _to_text(info.get("fid") or "")
        fcid = _to_text(info.get("cid") or "")
        if not fid or not fcid:
            return
        code = self._guess_keyword_from_name(_to_text(title) or _to_text(name))
        want = _to_text(name).strip()
        folder, parent = self._dir_row(fcid, code, deadline=deadline)
        if folder is None:
            return
        fname = _to_text(folder.get("n") or "")
        if not ((want and fname == want)
                or (code and code.lower() in fname.lower())):
            return
        kids = self._offline_dir(fcid, limit=200, deadline=deadline)
        if not any(_to_text(k.get("fid") or "") == fid for k in kids):
            return
        if self._offline_move(parent or "0", fid):
            cur = ""
            try:
                cur = _to_text((self._offline_info(
                    _to_text(info.get("pc") or info.get("pick_code") or ""))
                    or {}).get("cid") or "")
            except Exception:
                cur = ""
            if cur and cur != fcid:
                if not self._offline_trash(fcid):
                    self._pending_trash_add(fcid)
            elif not cur:
                self._pending_trash_add(fcid)

    def _tidy_folder(self, info, name, title, label="", deadline=0,
                     number=""):
        cid = _to_text(info.get("cid") or info.get("fid") or "")
        if deadline and time.time() >= deadline:
            return "", _to_text(name)
        video, _src = self._offline_find_video(cid, deadline=deadline) if cid else (None, "")
        if not video:
            return "", _to_text(name)
        fid = _to_text(video.get("fid") or "")
        vpc = _to_text(video.get("pc") or video.get("pick_code") or "")
        orig = _to_text(video.get("n") or video.get("name") or "")
        new = self._offline_new_name(title, orig, label, number)
        if new and new != orig and self._offline_rename(fid, new):
            orig = new
        pid = "" if (deadline and time.time() >= deadline) \
            else self._offline_parent(info, deadline)
        if pid and fid and self._offline_move(pid, fid):
            cur = ""
            if vpc:
                try:
                    cur = _to_text((self._offline_info(vpc) or {}).get("cid") or "")
                except Exception:
                    cur = ""
            if cur and cur != cid:
                if not self._offline_trash(cid):
                    self._pending_trash_add(cid)
            elif cur and cur == cid:
                time.sleep(0.3)
                cur2 = ""
                try:
                    cur2 = _to_text((self._offline_info(vpc) or {}).get("cid") or "")
                except Exception:
                    cur2 = ""
                if cur2 and cur2 != cid:
                    if not self._offline_trash(cid):
                        self._pending_trash_add(cid)
            else:
                time.sleep(0.3)
                cur2 = ""
                if vpc:
                    try:
                        cur2 = _to_text((self._offline_info(vpc) or {}).get("cid") or "")
                    except Exception:
                        cur2 = ""
                if cur2 and cur2 != cid:
                    if not self._offline_trash(cid):
                        self._pending_trash_add(cid)
                elif not cur2:
                    self._pending_trash_add(cid)
        return vpc or _to_text(info.get("pc") or ""), orig or _to_text(name)

    def _offline_tidy(self, pc, name, title="", label="", deadline=0,
                      number=""):
        try:
            info = self._offline_info(pc) or {}
        except Exception:
            info = {}
        if not info:
            return pc, _to_text(name)
        fc = _fc(info)
        is_dir = (fc == "0") if fc else (not bool(info.get("fid")))
        try:
            if is_dir:
                return self._tidy_folder(info, name, title, label,
                                         deadline=deadline, number=number)
            return self._tidy_file(info, name, title, label,
                                   deadline=deadline, number=number)
        except Exception:
            return pc, _to_text(name)

    def _offline_real_name(self, pickcode):
        try:
            info = self._offline_info(pickcode) or {}
        except Exception:
            return ""
        return _to_text(info.get("n") or info.get("name") or "")

    def _pickcode_children(self, pickcode, deadline=0):
        if not pickcode:
            return ""
        try:
            info = self._offline_info(pickcode) or {}
        except Exception:
            info = {}
        if not info:
            return ""
        fc = _fc(info)
        is_dir = (fc == "0") if fc else (not bool(info.get("fid")))
        if not is_dir:
            return pickcode
        cid = _to_text(info.get("cid") or info.get("fid") or "")
        if not cid:
            return ""
        try:
            video, _src = self._offline_find_video(cid, depth=2, deadline=deadline)
        except Exception:
            video = None
        if video:
            return _to_text(video.get("pc") or video.get("pick_code") or "") or pickcode
        return ""

    def _pickcode_in_root(self, title="", label="", deadline=0):
        keys = []
        for kw in (label, title):
            code = self._guess_keyword_from_name(_to_text(kw))
            if code and code.lower() not in [k.lower() for k in keys]:
                keys.append(code)
        if not keys or (deadline and time.time() >= deadline):
            return ""
        try:
            rows = self._offline_dir("0", limit=1000, deadline=deadline)
        except Exception:
            return ""
        best, best_size = None, -1
        for r in rows:
            if _fc(r) != "1":
                continue
            n = _to_text(r.get("n") or r.get("name") or "")
            if not self._is_video_name(n):
                continue
            low = n.lower()
            if not any(k.lower() in low for k in keys):
                continue
            size = _safe_int(r.get("s") or r.get("size") or 0, 0)
            if size > best_size:
                best, best_size = r, size
        if best:
            return _to_text(best.get("pc") or best.get("pick_code") or "")
        return ""

    def _offline_finish(self, info_hash, pc, name, title="", label="",
                        allow_search=True, t0=None, number=""):
        name = _to_text(name).strip()
        title = _to_text(title).strip()
        label = _to_text(label).strip()
        number = _to_text(number).strip()
        t0 = t0 or time.time()
        try:
            self._reap_pending_trash()
        except Exception:
            pass
        deadline = time.time() + OFFLINE_FINISH_BUDGET
        play_pc, display, tidied = pc, name, False
        if time.time() < deadline:
            self._off_trace("整理网盘", t0)
            try:
                got = self._offline_tidy(pc, name, title, label,
                                         deadline=deadline, number=number)
                if got and got[0]:
                    play_pc, display = got[0], got[1]
                    tidied = True
            except Exception:
                play_pc, display = pc, name
        if not play_pc:
            play_pc, display = pc, name

        res = None
        if play_pc:
            self._off_trace("取直链", t0)
            res = self._resolve_pickcode(play_pc)
            if not res.get("url") and time.time() < deadline:
                child = self._pickcode_children(play_pc, deadline=deadline)
                if child and child != play_pc:
                    self._off_trace("文件夹里找视频", t0)
                    res = self._resolve_pickcode(child)
                    if res.get("url"):
                        play_pc = child
                        display = self._offline_real_name(child) or display
                        tidied = True
            if res.get("url"):
                if not tidied:
                    display = self._offline_real_name(play_pc) or display
                self._off_cache_put(info_hash, play_pc, display)
                return self._offline_hint(res,
                                          self._offline_note("115离线完成", display),
                                          info_hash)
        # 名字回退：仅强身份（番号/编码式）生效；弱身份模糊命中会串片，禁。
        if allow_search and self._is_strong_work_code(number):
            seen = set()
            kws = [label, title, name]
            for kw in kws:
                kw = _to_text(kw).strip()
                if not kw or kw in seen:
                    continue
                if time.time() >= deadline:
                    break
                seen.add(kw)
                self._off_trace("按名字搜索", t0)
                alt = self._find_pickcode_by_name(kw, retries=1, interval=0)
                if not alt or alt in (pc, play_pc):
                    continue
                res2 = self._resolve_pickcode(alt)
                if res2.get("url"):
                    shown = self._offline_real_name(alt) or display or kw
                    self._off_cache_put(info_hash, alt, shown)
                    return self._offline_hint(res2,
                                              self._offline_note("115离线完成", shown),
                                              info_hash)
                res = res2
            if time.time() < deadline:
                self._off_trace("根目录扫描", t0)
                alt = self._pickcode_in_root(title, label or name,
                                             deadline=deadline)
                if alt and alt not in (pc, play_pc):
                    res2 = self._resolve_pickcode(alt)
                    if res2.get("url"):
                        shown = self._offline_real_name(alt) or display or title
                        self._off_cache_put(info_hash, alt, shown)
                        return self._offline_hint(
                            res2,
                            self._offline_note("115离线完成", shown),
                            info_hash)
                    res = res2
        return res or _play_err("取直链失败（%.0fs），可重试" % (time.time() - t0))

    def _play_offline_safe(self, magnet, title="", label="", number=""):
        t0 = time.time()
        try:
            res = self._submit_offline_115(magnet, title, label, number)
        except Exception as e:
            res = _play_err("115离线出错：%s" % e)
        if not isinstance(res, dict):
            res = _play_err("115离线返回异常")
        if res.get("url"):
            self._set_off_last("115离线：成功（%.0fs）" % (time.time() - t0))
            self._release_play_memory()
            return res
        if not res.get("msg"):
            res["msg"] = "115离线取直链失败，请重试"
        self._set_off_last("115离线：失败 %s" % res.get("msg"))
        return res

    def _links_for_play(self, number):
        """播放阶段取磁链（90s 预算）：缓存优先，不行就强制重取几轮。
        详情页只有 18s，取不到是常事；播放阶段条件好得多，这里值得多等。"""
        number = _to_text(number)
        if not number:
            return []
        links = self._links_cached(number)
        if links:
            return links
        work = {}
        try:
            work = self._get_work_by_code(number, timeout=8.0) or {}
        except Exception:
            work = {}
        rt = _to_text(work.get("res_token") or "")
        for i in range(3):
            links = self._work_links(number, res_token=rt, timeout=10.0,
                                     force=True)
            if links:
                return links
            st = _to_text(((getattr(self, "_links_meta", None) or {})
                           .get(number) or {}).get("status") or "")
            if st == "disabled":
                return []
            if st in ("queued", "pending") and i < 2 and self._call_left() > 25.0:
                time.sleep(2.0)
                rt = _to_text((self._get_work_by_code(number, timeout=6.0) or {})
                              .get("res_token") or rt)
                continue
            if i < 2 and self._call_left() > 25.0:
                time.sleep(1.0)
                rt = _to_text((self._get_work_by_code(number, timeout=6.0) or {})
                              .get("res_token") or rt)
                continue
            break
        return []

    def _fallback_play(self, number):
        """115 离线播不动时的回落链：站点在线解析 → 预览预告。
        只走站点自己的接口，不依赖 115 账号，保证详情页第一个页签不会是死路。"""
        number = _to_text(number)
        if not number:
            return None
        cc = "fc2" if number.lower().startswith("fc2") else "av"
        for u in ("%s%s|%s" % (RESOLVE_PREFIX, number, cc),
                  "%s%s" % (PREVIEW_PREFIX, number)):
            try:
                r = self.playerContent("", [u])
            except Exception:
                continue
            if isinstance(r, dict) and _to_text(r.get("url") or ""):
                self._set_off_last("115不可播，已自动改走其它在线源")
                return r
        return None

    def _search_video(self, title, label):
        title = _to_text(title).strip()
        label = _to_text(label).strip()
        if not (title or label):
            return "", ""
        terms, codes = [], []
        for kw in (label, title):
            kw = _to_text(kw).strip()
            if kw and kw.lower() not in [t.lower() for t in terms]:
                terms.append(kw)
            code = self._guess_keyword_from_name(kw)
            if not code:
                continue
            if code.lower() not in [c.lower() for c in codes]:
                codes.append(code)
            if code.lower() not in [t.lower() for t in terms]:
                terms.append(code)
        if not terms:
            return "", ""
        codes = [k for k in codes
                 if re.match(r"^[A-Za-z]{2,10}[-_ ]?\d{2,5}$", k)]
        rows = []
        for keyword in terms:
            for stype in (4, 0):
                for it in self._search_rows(keyword, stype):
                    if int(it.get("fc") or 0) != 1:
                        continue
                    pc = it.get("pc") or it.get("pick_code") or it.get("pickcode")
                    n = _to_text(it.get("n") or it.get("name") or "")
                    if pc and n:
                        rows.append((pc, n))
                if rows:
                    break
            if rows:
                break
        if label:
            low = label.lower()
            for pc, n in rows:
                if low in n.lower():
                    return pc, n
        size_tok = _extract_size_token(label)
        for pc, n in rows:
            low = n.lower()
            if codes and any(c.lower() in low for c in codes) \
                    and size_tok and size_tok in low:
                return pc, n
        return "", ""

    def _submit_offline_115(self, magnet, title="", label="", number=""):
        if not self.enable_offline_115:
            return _play_err("115离线已关闭（ext.enableOffline115）")
        dn_hint = self._magnet_dn(magnet)
        magnet = _normalize_magnet(magnet)
        if not self.cookie_115:
            return _play_err("未配置115 Cookie（文件 DEFAULT_COOKIE_115 / ext.cookie115 / Y115_COOKIE），无法离线")
        if not requests or self._offline_session() is None:
            return _play_err("requests 模块不可用")

        t0 = time.time()
        self._off_trace("开始处理", t0)

        info_hash = self._magnet_hash(magnet)
        if not info_hash:
            return _play_err("无法从磁力中解析 info_hash")

        cached = self._off_cache.get(info_hash)
        if cached:
            self._off_trace("命中缓存，取直链", t0)
            res = self._resolve_pickcode(cached)
            if res.get("url"):
                return self._offline_hint(
                    res, self._offline_note("115离线命中缓存",
                                            self._off_name.get(info_hash, "")),
                    info_hash)
            self._off_cache.pop(info_hash, None)
            self._off_name.pop(info_hash, None)

        early_fail = None
        task = None
        task_name = ""

        # 先搜网盘：仅强身份（番号/编码式）才搜；
        # 纯弱 label（磁力N/纯尺寸）会跨片子串碰撞 → 串片，禁。
        lab_early = _to_text(label) or dn_hint
        _le = lab_early.strip()
        if _le and (re.match(r"^磁力\d*$", _le, re.I) or re.match(
                r"^\d+(?:\.\d+)?\s*(?:TB|GB|MB|KB|B)$", _le, re.I)):
            lab_early = ""
        if self._is_strong_work_code(number) and (
                _to_text(title) or lab_early or dn_hint):
            self._off_trace("先搜网盘", t0)
            pc1, name1 = self._search_video(_to_text(title) or dn_hint,
                                            lab_early)
            if pc1:
                self._off_cache_put(info_hash, pc1, name1)
                res1 = self._offline_finish(info_hash, pc1, name1,
                                            title=title, label=label,
                                            allow_search=True, t0=t0,
                                            number=number)
                if res1.get("url"):
                    return res1
                if res1.get("msg"):
                    early_fail = res1

        try:
            task = self._offline_find_task(info_hash)
        except Exception:
            task = None
        task_name = _to_text(task.get("name") or task.get("file_name") or "") \
            if task else ""

        if task:
            done0, failed0, _msg0 = self._offline_task_state(task)
            pc0 = self._task_pickcode(task)
            if done0 and pc0:
                self._off_trace("任务已完成，整理并取直链", t0)
                res0 = self._offline_finish(info_hash, pc0, task_name,
                                            title=title, label=label,
                                            allow_search=True, t0=t0,
                                            number=number)
                if res0.get("url"):
                    return res0
                early_fail = res0
            elif failed0:
                # 失败任务卡死：删旧后走下面重新 add（不再直接放弃）
                self._off_trace("删除失败任务以便重提", t0)
                try:
                    self._offline_task_del(info_hash)
                except Exception:
                    pass
                task = None

        if not task:
            self._off_trace("提交离线任务", t0)
            try:
                add = self._offline_add(magnet)
            except Exception as e:
                return _play_err("提交离线失败：%s" % e)

            add_msg = _to_text(add.get("message") or add.get("error_msg")
                               or add.get("error"))
            existed = any(k in add_msg for k in ("已存在", "重复"))

            try:
                task = self._offline_find_task(info_hash)
            except Exception:
                task = None

            # 「已存在」但列表里其实是失败任务 → 删旧再提一次
            if task and not add.get("state"):
                _d, failed_x, _m = self._offline_task_state(task)
                if failed_x or existed:
                    self._off_trace("已存在且失败，删旧重提", t0)
                    try:
                        self._offline_task_del(info_hash)
                    except Exception:
                        pass
                    try:
                        add = self._offline_add(magnet)
                    except Exception as e:
                        return _play_err("提交离线失败：%s" % e)
                    add_msg = _to_text(
                        add.get("message") or add.get("error_msg")
                        or add.get("error"))
                    existed = any(k in add_msg for k in ("已存在", "重复"))
                    try:
                        task = self._offline_find_task(info_hash)
                    except Exception:
                        task = None

            if not task and not add.get("state") and not existed:
                return _play_err("115离线提交失败：%s" % (add_msg or "提交失败"))

            task_name = _to_text(task.get("name") or task.get("file_name") or "") \
                if task else ""

            if task:
                done0, failed0, msg0 = self._offline_task_state(task)
                if failed0:
                    return _play_err(
                        "115离线失败（可到115网盘删除该失败任务后重试）：%s"
                        % msg0)
                pc0 = self._task_pickcode(task)
                if done0 and pc0:
                    self._off_trace("任务已完成，整理并取直链", t0)
                    res0 = self._offline_finish(info_hash, pc0, task_name,
                                                title=title, label=label,
                                                allow_search=True, t0=t0,
                                                number=number)
                    if res0.get("url"):
                        return res0
                    early_fail = res0

        self._off_trace("等待离线完成", t0)
        done, name_or_msg = self._offline_wait_done(info_hash)
        if not done:
            # 超时≠失败：115 云端仍在下载，明确告知避免误判
            return _play_err(
                "115云端下载中（%s），非失败；请稍后重试或到115网盘查看"
                % (name_or_msg or "排队/下载中"))

        name = _to_text(name_or_msg) or task_name
        try:
            task = self._offline_find_task(info_hash)
        except Exception:
            task = None
        pickcode = self._task_pickcode(task)
        if pickcode:
            res = self._offline_finish(info_hash, pickcode, name,
                                       title=title, label=label, allow_search=True, t0=t0,
                                       number=number)
            if res.get("url"):
                return res
            if early_fail:
                return early_fail
            return res

        pickcode = self._find_pickcode_by_name(name, retries=3, interval=1, exact=name)
        if not pickcode:
            return early_fail or _play_err(
                "离线已完成，但115网盘里还没搜到文件，请稍后重试")

        res = self._offline_finish(info_hash, pickcode, name,
                                   title=title, label=label, allow_search=False, t0=t0,
                                   number=number)
        if res.get("url") or not early_fail:
            return res
        return early_fail

    # ==================== 播放 ====================

    def _offline_test_result(self):
        """二分实验：ext.offlineTestMp4 打开时，115 离线入口直接回公开测试片。

        noheader → url + format，不带 header（判断 result 结构本身能不能播）
        header   → 再带上 UA/Referer（判断 header 通道有没有被 App 吞掉）
        """
        mode = self.offline_test_mp4
        with_header = mode in ("header", "withheader", "1", "true", "yes")
        res = {"parse": 0, "jx": 0, "playUrl": "", "url": OFFLINE_TEST_MP4,
               "format": "video/mp4", "header": dict(OFFLINE_TEST_HEADER)
               if with_header else {}}
        res["desc"] = ("[实验] offlineTestMp4=%s（公开测试片，未走115）\n"
                       "能播 → result 结构没问题，锅在 115 直链/header；"
                       "不能播 → 结构/被 App 处理坏了" % mode)
        self._set_off_last("实验直链 offlineTestMp4=%s" % mode)
        return res

    def playerContent(self, flag, ids, vipFlags=None):
        # 播放 90s 预算：115 建任务/查询本身耗时，不能套用详情的短预算
        self._begin_call(90)
        vid = str(ids[0]) if isinstance(ids, (list, tuple)) and ids else str(ids or "")
        self._set_off_last("收到播放请求：%s" % _to_text(vid)[:50])

        # 二分实验：只劫持 115 离线入口（占位 id / 演员列表的裸番号），其它一律不碰
        if self.offline_test_mp4 and (vid.startswith(OFF_PREFIX_115)
                                      or vid.startswith("115off:")
                                      or (len(vid) <= 12
                                          and re.match(r"^[A-Za-z0-9]+$", vid))):
            return self._offline_test_result()

        if vid.startswith(OFF_PREFIX_115):
            magnet, title, label, number = _off_id_decode(vid[len(OFF_PREFIX_115):])
            if not magnet:
                return _play_err("磁力解码失败")
            res115 = self._play_offline_safe(magnet, title, label, number)
            if isinstance(res115, dict) and res115.get("url"):
                return res115
            # v1.9.14 回落：115 播不动（cookie 失效 / 云端无源 / 超时）时
            # 自动改走站点在线解析与预览，别让默认页签「115离线」直接变死路。
            fb = self._fallback_play(number)
            if fb:
                return fb
            return res115

        if vid.startswith("115off:"):
            return self._play_offline_safe(vid[len("115off:"):].strip())

        # 实体详情兜底 115离线 源：ms115:{work_id} → 现场取该片磁力提交 115
        if vid.startswith("ms115"):
            wid = vid[len("ms115:"):].split("?")[0].split("#")[0] \
                if vid.startswith("ms115:") else ""
            if not wid:
                return _play_err("ms115 id 无效")
            # v1.9.14：优先吃缓存（播放有 90s 预算，但盒子上还是越少往返越好）
            work = self._get_work(wid, timeout=8.0, retry=False) or {}
            number = _to_text(work.get("code") or "")
            title = _to_text(work.get("title") or number or wid)
            # 同 _detail_work：缺 res_token 时按番号反查，避免 /v1/ui/res 403
            if number and not _to_text(work.get("res_token") or ""):
                try:
                    rec = self._get_work_by_code(number, timeout=5.0) or {}
                    if _to_text(rec.get("res_token") or ""):
                        work = rec
                        title = _to_text(rec.get("title") or title)
                except Exception:
                    pass
            links = self._links_cached(number) if number else []
            if number and not links:
                links = self._work_links(
                    number, res_token=_to_text(work.get("res_token") or ""),
                    timeout=8.0)
            magnets = [g for g in links if _to_text(g.get("hash") or "")]
            if not magnets:
                magnets = [g for g in links
                           if _to_text(g.get("uri") or "").startswith("magnet:")]
            for i, g in enumerate(magnets):
                h = _to_text(g.get("hash") or "")
                if not h:
                    continue
                mag = "magnet:?xt=urn:btih:" + h
                label = _magnet_label(g, i)
                res = self._play_offline_safe(mag, title, label, number)
                if isinstance(res, dict) and res.get("url"):
                    return res
                fb = self._fallback_play(number)
                return fb or res
            fb = self._fallback_play(number)
            if fb:
                return fb
            return _play_err("该片没有可用磁力，无法115离线")

        # v1.9.14 现取磁链入口（详情那一刻取不到时留的两个页签，播放时再取）
        if vid.startswith(MAGNET_LIVE_PREFIX):
            number = vid[len(MAGNET_LIVE_PREFIX):].strip()
            for g in self._links_for_play(number):
                h = _to_text(g.get("hash") or "")
                if not h:
                    continue
                return {
                    "parse": 0, "jx": 0, "playUrl": "",
                    "url": _magnet_with_trackers(h),
                    "header": {"User-Agent": self.ua, "Accept": "*/*"},
                }
            fb = self._fallback_play(number)
            if fb:
                return fb
            return _play_err("源站此刻没给出磁链（站点校验/队列），稍后再点一次")

        if vid.startswith(OFFLINE_LIVE_PREFIX):
            number = vid[len(OFFLINE_LIVE_PREFIX):].strip()
            for i, g in enumerate(self._links_for_play(number)):
                h = _to_text(g.get("hash") or "")
                if not h:
                    continue
                mag = "magnet:?xt=urn:btih:" + h
                res = self._play_offline_safe(mag, number,
                                              _magnet_label(g, i), number)
                if isinstance(res, dict) and res.get("url"):
                    return res
                fb = self._fallback_play(number)
                return fb or res
            fb = self._fallback_play(number)
            if fb:
                return fb
            return _play_err("源站此刻没给出磁链，115离线暂时提交不了")

        # 预览伪链：详情页只存番号，真正地址在这里逐候选探测
        if vid.startswith(PREVIEW_PREFIX):
            code = vid[len(PREVIEW_PREFIX):].strip()
            work = self._get_work_by_code(code) if code else None
            url = self._probe_preview(code, work) if code else ""
            if url:
                return {
                    "parse": 0, "jx": 0, "playUrl": "", "url": url,
                    "header": {"User-Agent": MEDIA_UA,
                               "Referer": self.host + "/", "Accept": "*/*"},
                }
            return _play_err("预览暂不可用（候选全部失效），请稍后重试或改用磁力")

        # 在线解析伪链：msdars/{code}|{class} → resolve variants
        if vid.startswith(RESOLVE_PREFIX):
            payload = vid[len(RESOLVE_PREFIX):].strip()
            if "|" in payload:
                code, content_class = payload.split("|", 1)
            else:
                code, content_class = payload, "av"
            variants = self._resolve_variants(code, content_class)
            last_err = ""
            media_headers = {"User-Agent": MEDIA_UA,
                             "Referer": self.host + "/", "Accept": "*/*"}
            for v in variants:
                text = self._data_uri_to_text(v.get("url") or "")
                if not text:
                    last_err = "data URI 无法还原"
                    continue
                if text.lstrip().startswith("#EXTM3U"):
                    # 列表和分片都走本机服务，播放器无需向 CDN 透传特殊请求头
                    u = _hls_local_url(text, self)
                    if not u:
                        last_err = "本地 m3u8 服务不可用"
                        continue
                    return {
                        "parse": 0, "jx": 0, "playUrl": "", "url": u,
                        "format": "application/x-mpegURL",
                        "header": media_headers,
                    }
                # 非播放列表：取首条 http 直链（原行为）
                for line in text.splitlines():
                    line = line.strip()
                    if line.startswith(("http://", "https://")):
                        return {
                            "parse": 0, "jx": 0, "playUrl": "", "url": line,
                            "header": media_headers,
                        }
                if text.strip().startswith(("http://", "https://")):
                    return {
                        "parse": 0, "jx": 0, "playUrl": "", "url": text.strip(),
                        "header": media_headers,
                    }
                last_err = "无可用直链"
            return _play_err("在线解析暂不可用（%s），请改用磁力或115离线"
                             % (last_err or "无可用源"))

        if vid.startswith("magnet:"):
            m = _normalize_magnet(vid)
            return {
                "parse": 0, "jx": 0, "playUrl": "",
                "url": m or vid,
                "header": {"User-Agent": self.ua, "Accept": "*/*"},
            }

        # 预览片等直链（m3u8/mp4）：直接透传播放，不再落到空 url
        if vid.startswith(("http://", "https://")) \
                and re.search(r"\.(m3u8|mp4|flv|mkv|ts|avi)(\?|$)", vid, re.I):
            return {
                "parse": 0, "jx": 0, "playUrl": "",
                "url": vid,
                "header": {"User-Agent": self.ua, "Referer": self.host + "/",
                           "Accept": "*/*"},
            }

        # 演员/片商/系列详情里点作品 → 作品 id 走 detail 拿源再播。
        # 源顺序：115离线 → 磁力 → 预览 → 在线；全失败走终兜底（带 msg，不再空 url 黑屏）
        if not vid.startswith(OFF_PREFIX_115) and len(vid) <= 12 \
                and re.match(r"^[A-Za-z0-9]+$", vid):
            try:
                d = self.detailContent([vid])
                vod = (d.get("list") or [{}])[0]
                froms = _to_text(vod.get("vod_play_from") or "").split("$$$")
                plays = _to_text(vod.get("vod_play_url") or "").split("$$$")

                # ① 115 离线：decode 后直连提交/播放
                for i, seg in enumerate(plays):
                    src = froms[i] if i < len(froms) else ""
                    if "115" not in src:
                        continue
                    for ep in seg.split("#"):
                        if OFF_PREFIX_115 not in ep:
                            continue
                        _, ep_id = ep.split("$", 1)
                        magnet, title, label, number = _off_id_decode(
                            ep_id[len(OFF_PREFIX_115):].split("?")[0])
                        if magnet:
                            return self._play_offline_safe(
                                magnet, title, label, number)

                # ② 磁力：取第一个 magnet: 直接播
                for i, seg in enumerate(plays):
                    src = froms[i] if i < len(froms) else ""
                    if "磁力" not in src:
                        continue
                    for ep in seg.split("#"):
                        if "$" not in ep:
                            continue
                        u = unquote(ep.split("$", 1)[1])
                        if u.startswith("magnet:"):
                            m = _normalize_magnet(u)
                            return {
                                "parse": 0, "jx": 0, "playUrl": "",
                                "url": m or u,
                                "header": {"User-Agent": self.ua,
                                           "Accept": "*/*"},
                            }

                # ③ 预览 / ④ 在线：把伪链交回 playerContent 前缀分支探测
                #    （失败带 msg 返回，继续下一源；全失败落终兜底）
                last_err = ""
                for i, seg in enumerate(plays):
                    src = froms[i] if i < len(froms) else ""
                    if not (src in ("预览", "在线") or "预览" in src):
                        continue
                    for ep in seg.split("#"):
                        if "$" not in ep:
                            continue
                        u = unquote(ep.split("$", 1)[1])
                        if not u.startswith((PREVIEW_PREFIX, RESOLVE_PREFIX)):
                            continue
                        r = self.playerContent(flag, [u])
                        if isinstance(r, dict) and r.get("url"):
                            return r
                        if r.get("msg"):
                            last_err = _to_text(r.get("msg"))
                if last_err:
                    return _play_err("该作品暂无可播源（%s）" % last_err)
            except Exception as e:
                return _play_err("解析作品源失败（%s）" % _to_text(e))

        return _play_err("无可用播放源（115离线/磁力/预览/在线均无），"
                         "请到详情页确认源列表")

    @staticmethod
    def _parse_proxy_param(param):
        """localProxy 入参兼容：dict / JSON 字符串 / query string（值做 urldecode）"""
        if isinstance(param, dict):
            return param
        if isinstance(param, str):
            raw = param.strip()
            if raw.startswith("{"):
                try:
                    d = json.loads(raw)
                    if isinstance(d, dict):
                        return d
                except Exception:
                    pass
            d = {}
            for kv in raw.split("&"):
                if "=" in kv:
                    k, v = kv.split("=", 1)
                    try:
                        v = unquote(v)
                    except Exception:
                        pass
                    d[k] = v
            return d
        return {}

    @staticmethod
    def _unpack_pic_token(tok):
        """token → 原图 URL（urlsafe base64，无 padding；失败返回空）"""
        try:
            s = _to_text(tok or "").strip()
            if not s:
                return ""
            s = s.replace("-", "+").replace("_", "/")
            s += "=" * (-len(s) % 4)
            u = base64.b64decode(s).decode("utf-8", "ignore")
            return u if u.startswith(("http://", "https://")) else ""
        except Exception:
            return ""

    def localProxy(self, param):
        param = self._parse_proxy_param(param)
        kind = _to_text(param.get("kind") or param.get("k") or "").lower()
        if kind == "offnote":
            body = self._offline_srt(param.get("v") or "")
            return [200, "application/x-subrip", body.encode("utf-8"), {}]
        if kind in ("img", "image"):
            src = _to_text(param.get("token") or param.get("u") or "")
            if src and not src.startswith(("http://", "https://")):
                src = self._unpack_pic_token(src) or src
            body, mime = self._fetch_pic(src)
            if not body:
                return [404, "text/plain", b"Not Found", {}]
            return [200, mime, body, {
                "Cache-Control": "public, max-age=1800",
                "Access-Control-Allow-Origin": "*",
                "Content-Length": str(len(body)),
                "X-Content-Type-Options": "nosniff",
            }]
        return [404, "text/plain", b"Not Found", {}]

    def _android_fetch_pic(self, url, headers, img_t):
        """OK 影视无 Python HTTP 依赖时，用宿主 OkHttp 读取二进制封面。"""
        if self._android_okhttp is None or jclass is None:
            return b"", ""
        response = None
        try:
            request_builder = jclass("okhttp3.Request$Builder")().url(url).get()
            for key, value in (headers or {}).items():
                request_builder.header(str(key), str(value))
            unit = jclass("java.util.concurrent.TimeUnit").MILLISECONDS
            builder = self._android_okhttp.newBuilder()
            builder.connectTimeout(max(1, int(img_t[0] * 1000)), unit)
            builder.readTimeout(max(1, int(img_t[1] * 1000)), unit)
            builder.writeTimeout(max(1, int(img_t[0] * 1000)), unit)
            proxy = urlsplit(_norm_proxy(self.proxy)) if self.proxy else None
            if proxy is not None and proxy.hostname:
                proxy_type = jclass("java.net.Proxy$Type").HTTP
                address = jclass("java.net.InetSocketAddress")(
                    proxy.hostname, proxy.port or (
                        443 if proxy.scheme == "https" else 80))
                builder.proxy(jclass("java.net.Proxy")(proxy_type, address))
            response = builder.build().newCall(
                request_builder.build()).execute()
            if response.code() != 200:
                return b"", ""
            body = response.body()
            if body is None:
                return b"", ""
            data = body.bytes()
            try:
                raw = bytes(data)
            except Exception:
                raw = bytes(bytearray(data))
            return raw, _to_text(response.header("Content-Type") or "")
        except Exception:
            return b"", ""
        finally:
            if response is not None:
                try:
                    response.close()
                except Exception:
                    pass

    def _fetch_pic(self, url, max_raw=0):
        # 内存命中不排队，避免少量慢图床挡住已缓存封面的立即交付。
        ckey = url.split("?", 1)[0]
        cache = getattr(self, "_pic_cache", None)
        if isinstance(cache, dict):
            with self._cache_lock:
                hit = cache.get(ckey)
                if hit and time.time() - hit[0] <= 1800:
                    return hit[1], hit[2]
        with _pic_slots():
            return self._fetch_pic_download(url, max_raw=max_raw)

    def _fetch_pic_download(self, url, max_raw=0):
        """下载、解码并降采样封面；直连失败自动回退到可用 HTTP 代理。"""
        if not url.startswith(("http://", "https://")):
            return b"", ""
        ckey = url.split("?", 1)[0]
        now = time.time()
        with self._cache_lock:
            cache = getattr(self, "_pic_cache", None)
            if not isinstance(cache, dict):
                cache = {}
                self._pic_cache = cache
            hit = cache.get(ckey)
            if hit and now - hit[0] <= 1800:
                del cache[ckey]
                cache[ckey] = hit
                return hit[1], hit[2]
        dkey = hashlib.md5((ckey + "|v4").encode("utf-8")).hexdigest()
        dpath = os.path.join(PIC_DISK_DIR, dkey)
        try:
            if os.path.isfile(dpath):
                with open(dpath, "rb") as f:
                    blob = f.read()
                if len(blob) > 4:
                    mlen = blob[0]
                    mime = blob[1:1 + mlen].decode("ascii", "ignore")
                    body = blob[1 + mlen:]
                    if body:
                        with self._cache_lock:
                            cache[ckey] = (now, body, mime)
                        return body, mime
        except Exception:
            pass

        headers = {
            "User-Agent": WEB_UA,
            "Referer": self.host + "/",
            "Accept": "image/webp,image/*,*/*",
        }
        # 连接快速失败、读取给慢图床留时间；两条线路独立，不再重复整页等待。
        img_t = (4.0, 12.0)
        raw, ctype = b"", ""
        explicit_in_primary = False
        if self._android_okhttp is not None:
            raw, ctype = self._android_fetch_pic(url, headers, img_t)
        if not raw and not _pic_is_dead(url):
            r = None
            try:
                if self.s is not None:
                    explicit_in_primary = bool(
                        self.proxy and not self._has_impersonate())
                    r = self.s.get(url, headers=headers, timeout=img_t,
                                   verify=self.verify)
                elif requests is not None:
                    explicit_in_primary = bool(self.proxy)
                    proxies = ({"http": self.proxy, "https": self.proxy}
                               if self.proxy else None)
                    r = requests.get(url, headers=headers, timeout=img_t,
                                     verify=self.verify, proxies=proxies)
                else:
                    # 无 OkHttp/requests/curl_cffi 时仍可取图；显式代理由
                    # ProxyHandler 强制执行，不在失败后自动切换直连。
                    explicit_in_primary = bool(self.proxy)
                    import urllib.request
                    proxy_map = ({"http": self.proxy, "https": self.proxy}
                                 if self.proxy else {})
                    opener = urllib.request.build_opener(
                        urllib.request.ProxyHandler(proxy_map))
                    req = urllib.request.Request(url, headers=headers)
                    with opener.open(req, timeout=img_t[1]) as ur:
                        if ur.getcode() == 200:
                            raw = ur.read()
                            ctype = _to_text(ur.headers.get("Content-Type") or "")
            except Exception:
                # curl_cffi 与 requests 的 TLS/重定向实现不同，可换一次后端；
                # 显式代理必须延续到 fallback，不能在异常后偷偷变回直连。
                if self.s is not None and requests and self._has_impersonate():
                    try:
                        proxies = ({"http": self.proxy, "https": self.proxy}
                                   if self.proxy else None)
                        r = requests.get(url, headers=headers, timeout=img_t,
                                         verify=self.verify, proxies=proxies)
                    except Exception:
                        r = None
                if r is None:
                    # 只跳过该 host 的直连，代理、缓存和 vod_pic 均不受影响。
                    _pic_mark_dead(url)
            if r is not None and r.status_code == 200 and r.content:
                raw = r.content
                ctype = _to_text(r.headers.get("Content-Type") or "")

        # v1.8.1 根因：ixdifg（国产/欧美 preview_images）对 Chrome WEB_UA +
        # 无 TLS 指纹（requests/urllib/OkHttp）回 403 HTML；okhttp UA 实测
        # 无需指纹即可 200。主路径未拿到字节时换头直连再试一次（dmm 等
        # 图床两种 UA 均 200，不影响既有分类）。
        if not raw and not _pic_is_dead(url):
            headers = {
                "User-Agent": "okhttp/3.12.13",
                "Accept": "*/*",
            }
            if self._android_okhttp is not None:
                raw, ctype = self._android_fetch_pic(url, headers, img_t)
            if not raw:
                r = None
                try:
                    if self.s is not None:
                        r = self.s.get(url, headers=headers, timeout=img_t,
                                       verify=self.verify)
                    elif requests is not None:
                        proxies = ({"http": self.proxy, "https": self.proxy}
                                   if self.proxy else None)
                        r = requests.get(url, headers=headers, timeout=img_t,
                                         verify=self.verify, proxies=proxies)
                    else:
                        import urllib.request
                        proxy_map = ({"http": self.proxy, "https": self.proxy}
                                     if self.proxy else {})
                        opener = urllib.request.build_opener(
                            urllib.request.ProxyHandler(proxy_map))
                        req = urllib.request.Request(url, headers=headers)
                        with opener.open(req, timeout=img_t[1]) as ur:
                            if ur.getcode() == 200:
                                raw = ur.read()
                                ctype = _to_text(
                                    ur.headers.get("Content-Type") or "")
                except Exception:
                    r = None
                if r is not None and r.status_code == 200 and r.content:
                    raw = r.content
                    ctype = _to_text(r.headers.get("Content-Type") or "")

        if not raw and (requests or creq):
            candidates, auto_tried = _pic_proxy_candidates(
                self.proxy or self.pic_proxy)
            if explicit_in_primary:
                # requests/urllib 主请求已经走过显式代理，失败后不再用同一
                # 后端、同一代理立即重复等待一轮连接/读取超时。
                candidates = [p for p in candidates
                              if _norm_proxy(p) != _norm_proxy(self.proxy)]
            for proxy in candidates:
                r = None
                try:
                    if requests is not None:
                        r = requests.get(
                            url, headers=headers, timeout=img_t, verify=self.verify,
                            proxies={"http": proxy, "https": proxy})
                    elif creq is not None:
                        r = creq.get(
                            url, headers=headers, timeout=img_t, verify=self.verify,
                            proxies={"http": proxy, "https": proxy},
                            impersonate="chrome")
                except Exception:
                    _pic_proxy_mark(proxy)
                    continue
                if r is None or r.status_code != 200 or not r.content:
                    continue
                raw = r.content
                ctype = _to_text(r.headers.get("Content-Type") or "")
                _pic_proxy_mark(proxy, success=True)
                break
            if not raw and auto_tried:
                _pic_proxy_mark()
        if not raw:
            return b"", ""
        if max_raw and len(raw) > max_raw:
            return b"", ""

        body, mime = self._decode_pic(raw, ctype)
        if body:
            body, mime = _shrink_pic(body, mime, max_w=_pic_max_w())
            cap = _pic_cache_cap()
            with self._cache_lock:
                cache[ckey] = (now, body, mime)
                while len(cache) > cap:
                    cache.pop(next(iter(cache)), None)
            try:
                if not os.path.isdir(PIC_DISK_DIR):
                    os.makedirs(PIC_DISK_DIR, exist_ok=True)
                mb = (mime or "image/jpeg").encode("ascii", "ignore")[:200]
                with open(dpath, "wb") as f:
                    f.write(bytes([len(mb)]) + mb + body)
                self._pic_writes = getattr(self, "_pic_writes", 0) + 1
                if self._pic_writes % 64 == 0:
                    _prune_pic_cache()
            except Exception:
                pass
        return body, mime

    @staticmethod
    def _pic_mime(raw):
        if raw[:3] == b"\xff\xd8\xff":
            return "image/jpeg"
        if raw[:8] == b"\x89PNG\r\n\x1a\n":
            return "image/png"
        if raw[:6] in (b"GIF87a", b"GIF89a"):
            return "image/gif"
        if len(raw) > 12 and raw[:4] == b"RIFF" and raw[8:12] == b"WEBP":
            return "image/webp"
        if raw[:2] == b"BM":
            return "image/bmp"
        return ""

    @classmethod
    def _decode_pic(cls, raw, ctype=""):
        """网页端同款解码：① 首字节为 XOR 密钥 ② 0x7F 定值密钥（跳过 0..2）
        ③ AI 封面 AES-128-CBC（pic.drleao.cn，Content-Type: binary/octet-stream，
        密文长度必为 16 倍数）。
        解不出且 Content-Type 是图片则原样返回；否则返回空（404）。"""
        raw = bytes(raw or b"")
        if not raw:
            return b"", ""
        mime = cls._pic_mime(raw)
        if mime:
            return raw, mime
        if len(raw) > 16:
            key = raw[0]
            head = bytes(raw[i] ^ key for i in range(1, min(len(raw), 14)))
            if cls._pic_mime(head):
                dec = bytes(b ^ key for b in raw[1:])
                return dec, cls._pic_mime(dec)
            for skip in (0, 1, 2):
                head = bytes(raw[i] ^ 0x7F
                             for i in range(skip, min(len(raw), skip + 13)))
                if cls._pic_mime(head):
                    dec = bytes(raw[i] ^ 0x7F for i in range(skip, len(raw)))
                    return dec, cls._pic_mime(dec)
            if len(raw) % 16 == 0:
                # FANZA 封面一般为明文，AES 分支仅作旧缓存兼容（无密钥则跳过）
                pass
        ct = _to_text(ctype).split(";")[0].strip().lower()
        if ct.startswith("image/"):
            return raw, ct
        return b"", ""

    @staticmethod
    def _in_atvp():
        try:
            return __name__ == "atvp_inner_spider"
        except Exception:
            return False

    def manualVideoCheck(self):
        return False

    def isVideoFormat(self, url):
        u = _to_text(url).lower()
        if u.startswith("magnet:"):
            return True
        if u.startswith(OFF_PREFIX_115) or u.startswith("115off:"):
            return True
        if u.startswith(PREVIEW_PREFIX) or u.startswith(RESOLVE_PREFIX):
            return True
        u = u.split("?")[0]
        return u.endswith((".mp4", ".m3u8", ".flv", ".mkv", ".ts", ".avi"))

    def action(self, action):
        return {}

    def destroy(self):
        # 先停预热线程：它还在用共享 Session，close 之后继续跑只会刷异常
        self._pre_stop = True
        try:
            with self._pre_lock:
                self._pre_q = []
        except Exception:
            pass
        try:
            if self.s is not None:
                self.s.close()
        except Exception:
            pass
        try:
            if self.s115 is not None:
                self.s115.close()
        except Exception:
            pass
        # 注意：不清 _PIC_SRV["spider"]。destroy 后盒子已渲染的 /pic/ 短链
        # 仍需旧实例取图，清空会导致整屏白海报；下次 homeContent 会重注册。
        try:
            if _HLS_SRV.get("spider") is self:
                _HLS_SRV["spider"] = None
        except Exception:
            pass
        return None


# 命令行自检：python3 msda.py（不影响宿主加载）
if __name__ == "__main__":
    sp = Spider()
    sp.init("")
    print("VERSION", VERSION)
    hc = sp.homeContent()
    print("classes", [c.get("type_id") for c in (hc.get("class") or [])],
          "filters", list((hc.get("filters") or {}).keys()))
    for tid in ("av", "uncensored", "fc2", "actress", "newface", "maker",
                "calendar", "western", "cn"):
        try:
            r = sp.categoryContent(tid, "1", {}, {}) or {}
            lst = r.get("list") or []
            print(tid, "n=%d" % len(lst),
                  "pagecount=%s" % r.get("pagecount"),
                  "sample=%s" % ((lst[0] or {}).get("vod_name", "")[:40] if lst else ""),
                  "id0=%s" % ((lst[0] or {}).get("vod_id", "") if lst else ""))
            # 磁力专区：列表 → 详情 → 磁力播放结构
            if tid in ("western", "cn") and lst:
                vid = (lst[0] or {}).get("vod_id") or ""
                if vid.startswith("mb:"):
                    d = sp.detailContent([vid]) or {}
                    vod = (d.get("list") or [{}])[0]
                    froms = _to_text(vod.get("vod_play_from") or "").split("$$$")
                    plays = _to_text(vod.get("vod_play_url") or "").split("$$$")
                    print("  mb detail name=%s sources=%s" % (
                        (vod.get("vod_name") or "")[:30],
                        [f for f in froms if f]))
                    for i, f in enumerate(froms):
                        if f == "磁力" and i < len(plays) and plays[i]:
                            mag = plays[i].split("#")[0].split("$", 1)[-1]
                            pr = sp.playerContent("磁力", [mag])
                            print("  mb play url=%s err=%s" % (
                                (pr.get("url") or "")[:50], pr.get("msg") or ""))
                            break
                    # 分页第2页应仍有数据（total>>36）
                    r2 = sp.categoryContent(tid, "2", {}, {}) or {}
                    print("  %s page2 n=%d" % (tid, len(r2.get("list") or [])))
        except Exception as e:
            print(tid, "ERR", type(e).__name__, str(e)[:80])
    # maker 板块筛选（对齐网页 seg-tabs）
    for mcls in ("av", "uncensored", "fc2"):
        try:
            r = sp.categoryContent("maker", "1", {"class": mcls}, {}) or {}
            print("maker/%s" % mcls, "n=%d" % len(r.get("list") or []),
                  "total=%s" % r.get("total"))
        except Exception as e:
            print("maker/%s" % mcls, "ERR", type(e).__name__, str(e)[:80])
    # tabs
    for tab in ("links", "playable"):
        try:
            r = sp.categoryContent("av", "1", {"tab": tab, "days": "7"}, {}) or {}
            print("av/%s" % tab, "n=%d" % len(r.get("list") or []))
        except Exception as e:
            print("av/%s" % tab, "ERR", type(e).__name__, str(e)[:80])
    # search
    try:
        r = sp.searchContent("SSIS") or {}
        print("search n=%d total=%s" % (len(r.get("list") or []), r.get("total")))
    except Exception as e:
        print("search ERR", type(e).__name__, str(e)[:80])
    # detail + magnet play sources
    try:
        lst = (sp.categoryContent("av", "1", {"tab": "new"}, {}) or {}).get("list") or []
        if lst:
            vid = lst[0].get("vod_id")
            d = sp.detailContent([vid]) or {}
            vod = (d.get("list") or [{}])[0]
            froms = _to_text(vod.get("vod_play_from") or "").split("$$$")
            plays = _to_text(vod.get("vod_play_url") or "").split("$$$")
            print("detail", vid, "name=", (vod.get("vod_name") or "")[:40])
            for i, f in enumerate(froms):
                eps = plays[i].split("#") if i < len(plays) else []
                print("  source", f, "eps", len(eps),
                      "sample", (eps[0].split("$")[0] if eps else "")[:40])
            # magnet direct play structure
            for i, f in enumerate(froms):
                if f == "磁力" and i < len(plays) and plays[i]:
                    mag = plays[i].split("#")[0].split("$", 1)[-1]
                    pr = sp.playerContent("磁力", [mag])
                    print("  player magnet url=", (pr.get("url") or "")[:50],
                          "err=", pr.get("msg") or "")
                    break
            # 115 off prefix structure
            for i, f in enumerate(froms):
                if f == "115离线" and i < len(plays) and plays[i]:
                    eid = plays[i].split("#")[0].split("$", 1)[-1]
                    print("  115off id ok=", eid.startswith(OFF_PREFIX_115))
                    break
    except Exception as e:
        print("detail ERR", type(e).__name__, str(e)[:80])
    # 实体详情（女优/厂商）+ 首集播放（裸作品 id → 四级回退）
    for etid in ("actress", "maker"):
        try:
            r = sp.categoryContent(etid, "1", {}, {}) or {}
            lst = r.get("list") or []
            if not lst:
                print("ent/%s EMPTY" % etid)
                continue
            # folder 海报墙：目录项应带 vod_tag=folder
            print("ent/%s folder_tag=%s" % (etid, (lst[0] or {}).get("vod_tag")))
            evid = lst[0].get("vod_id") or ""
            # categoryContent(ent:...) → 作品海报墙
            r2 = sp.categoryContent(evid, "1", {}, {}) or {}
            posters = r2.get("list") or []
            print("ent/%s posters n=%d id0=%s diag=%s" % (
                etid, len(posters),
                (posters[0] or {}).get("vod_id", "") if posters else "",
                repr(getattr(sp._diag_local, "error", ""))[:80]))
            # detailContent(ent:) 兜底：应含 115离线 源
            d = sp.detailContent([evid]) or {}
            vod = (d.get("list") or [{}])[0]
            froms = _to_text(vod.get("vod_play_from") or "").split("$$$")
            plays = _to_text(vod.get("vod_play_url") or "").split("$$$")
            print("ent/%s" % etid, evid, "name=", (vod.get("vod_name") or "")[:30],
                  "sources=", [f for f in froms if f],
                  "eps=", [len(p.split("#")) for p in plays if p],
                  "diag=", repr(getattr(sp._diag_local, "error", ""))[:80])
            # 115离线 源存在且首集是 ms115: 前缀
            has_115 = False
            for i, f in enumerate(froms):
                if f == "115离线" and i < len(plays) and plays[i]:
                    ep0 = plays[i].split("#")[0]
                    eid115 = ep0.split("$", 1)[-1] if "$" in ep0 else ""
                    has_115 = eid115.startswith("ms115:")
                    print("  115off id ok=", has_115)
                    break
            print("  has_115_source=", has_115)
            # 海报墙首点 → 作品详情（应含 115离线）
            if posters:
                wvid = posters[0].get("vod_id")
                dw = sp.detailContent([wvid]) or {}
                wvod = (dw.get("list") or [{}])[0]
                wfroms = _to_text(wvod.get("vod_play_from") or "").split("$$$")
                print("  poster detail", wvid, "sources=",
                      [f for f in wfroms if f])
            # 取第一个源的第一集 → playerContent
            for i, seg in enumerate(plays):
                if not seg:
                    continue
                ep0 = seg.split("#")[0]
                if "$" not in ep0:
                    continue
                _, ep_id = ep0.split("$", 1)
                pr = sp.playerContent("", [ep_id])
                print("  play ep", ep_id[:20], "url=",
                      (pr.get("url") or "")[:50], "err=", pr.get("msg") or "")
                break
        except Exception as e:
            print("ent/%s ERR" % etid, type(e).__name__, str(e)[:80])
    # actress star 筛选（参考 javbus）
    try:
        # star 下拉按设计只在分类响应里（v1.7.3 起首页不预取），查 category 而非 home
        cat_r = sp.categoryContent("actress", "1", {}, {}) or {}
        af = (cat_r.get("filters") or {}).get("actress") or []
        keys = [g.get("key") for g in af]
        print("actress/cat filter keys=%s" % keys)
        for need, label in (("tab", "筛选"), ("class", "板块"),
                            ("alias_id", "名义")):
            g = next((x for x in af if x.get("key") == need), None)
            if not g:
                print("actress/%s MISSING" % need)
            else:
                print("actress/%s name=%s n=%d init=%s" % (
                    need, g.get("name"), len(g.get("value") or []),
                    g.get("init")))
                if g.get("name") != label:
                    print("actress/%s name mismatch want=%s" % (need, label))
        home_af = (sp.homeContent().get("filters") or {}).get("actress") or []
        home_keys = [g.get("key") for g in home_af]
        print("actress/home filter keys=%s" % home_keys)
        mf = (sp.homeContent().get("filters") or {}).get("maker") or []
        mkeys = [g.get("key") for g in mf]
        print("maker/filter keys=%s" % mkeys)
        if len(mkeys) != len(set(mkeys)):
            print("maker/filter DUP keys=%s" % mkeys)
        if "tab" not in mkeys:
            print("maker/tab MISSING")
        if "alias_id" in mkeys:
            print("maker/alias_id unexpected (网页 maker 实体无名义组)")
        if "class" not in mkeys:
            print("maker/class MISSING (目录板块组)")
        if len(keys) != len(set(keys)):
            print("actress/filter DUP keys=%s" % keys)
        star_group = None
        for g in af:
            if g.get("key") == "star":
                star_group = g
                break
        if not star_group:
            print("actress/star MISSING in category filters")
        else:
            vals = star_group.get("value") or []
            print("actress/star n=%d" % len(vals))
            # 选中第一个具体女优 → 海报墙（默认 tab=links 对齐网页）
            pick = next((v for v in vals if v.get("v")), None)
            if pick:
                r = sp.categoryContent("actress", "1", {"star": pick["v"]}, {}) or {}
                pl = r.get("list") or []
                print("actress/star pick=%s posters n=%d id0=%s total=%s" % (
                    pick.get("n", "")[:20], len(pl),
                    (pl[0] or {}).get("vod_id", "") if pl else "",
                    r.get("total")))
                # 动态 filters：应含当前实体名义 options（>1 时）
                dyn = (r.get("filters") or {}).get("actress") or []
                dag = next((x for x in dyn if x.get("key") == "alias_id"), None)
                if dag:
                    print("actress/dynamic alias_id n=%d" % len(dag.get("value") or []))
                # tab=links vs all：links total 应 ≤ all
                r2 = sp.categoryContent("actress", "1",
                                        {"star": pick["v"], "tab": "all"}, {}) or {}
                r3 = sp.categoryContent("actress", "1",
                                        {"star": pick["v"], "tab": "links"}, {}) or {}
                print("actress/tab all=%s links=%s" % (
                    r2.get("total"), r3.get("total")))
                # class 过滤：uncensored 应 ≤ all（若该女优有无码）
                r4 = sp.categoryContent("actress", "1",
                                        {"star": pick["v"], "class": "uncensored"},
                                        {}) or {}
                print("actress/class uncensored=%s" % r4.get("total"))
                # alias_id 过滤：取动态组里第一个非空名义
                if dag:
                    av = next((v for v in (dag.get("value") or [])
                               if v.get("v")), None)
                    if av:
                        r5 = sp.categoryContent(
                            "actress", "1",
                            {"star": pick["v"], "alias_id": av["v"]}, {}) or {}
                        print("actress/alias_id %s total=%s" % (
                            av.get("n", "")[:16], r5.get("total")))
    except Exception as e:
        print("actress/star ERR", type(e).__name__, str(e)[:80])
    print("SELFTEST DONE")
