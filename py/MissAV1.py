#!/usr/bin/env python3
# -*- coding: utf-8 -*-
#
# 版本: 1.0.43
# 更新简介:
#   v1.0.43
#     - 复查修复 (P1 三项): ① 慢域名快速失败——经 7144 403/超时的主站域名冷却 90s
#       (_HOST_COOLDOWN_SECS), 冷却期内 _fetch 跳过该域名, 全部候选都在冷却时自动
#       放开防止整站锁死, 消除筛选页首测 26s 级白等; ② 播放诊断同时落盘
#       ~/.missav_diag.log (行带日期, 上限 256KB 超出滚动为 .1, ext 传 {"diagLog": false}
#       关闭), 插件重启后诊断不丢; ③ 更新简介头部去重 (v1.0.30~41 版本标题各重复两遍)
#   v1.0.42
#     - 复检回退 v1.0.40 误改: 直连线(正片专线/备用线路)恢复 CDN 原始地址直连,
#       保留用户手动直连选项 (避免代理失效时连备用直连也没有); 代理线(代理正片/
#       代理备用)仍写反代地址走 7144 代理, v1.0.41 首击修复不受影响
#   v1.0.41 (用户已批准)
#     - 根治电视首击失败: 诊断证实电视 OK 影视「自动播放首源」不调用 playerContent,
#       直接用 vod_play_url 里的 CDN 原始地址直连 (电视直连不通故首击失败; 手动切源
#       才调 playerContent 转代理故备用能播, 再点正片也能播; 手机版自动播放会调
#       playerContent 故手机正常)。现把本机反代地址直接写进 vod_play_url, 调不调
#       playerContent 都走 7144 代理; 反代未起回退 CDN 由 playerContent 兜底
#     - playerContent 对本机反代地址原样返回不二次包装; 对 CDN 地址仍转代理(兼容旧缓存)
#   v1.0.40
#     - 依据电视端诊断定位真因: player 行只有「正片专线」「代理备用」而无「代理正片」,
#       说明首击失败的实为直连的「正片专线」(名字与「代理正片」相似易混淆)——它不走
#       代理直连 CDN, 电视直连不通所致, 与走代理的「代理正片」无关
#     -「正片专线」「备用线路」(直连线) 在代理可用时也改走 7144 反代, 不再裸连 CDN:
#       修复电视首击失败, 且不漏真实 IP; 代理不可用时返回空地址, 同样绝不直连
#     - playerContent 入口新增 pc入 诊断, 确认每个播放源是否被调用及传入的 id
#   v1.0.39
#     - 播放诊断改为详情页纯文本显示 (海报墙会截断且分片刷屏导致 /pl、player 行不可见):
#       ① 分片仅在异常(非 MP2T/502)时记录, 正常 MP2T 与封面不再刷屏;
#       ②「播放诊断」分类只一个条目, 点进详情后在简介区完整显示多行诊断文本,
#       可滚动查看 player//pl/分片异常, 便于在电视上读出首击失败的真实原因
#   v1.0.38
#     - 回退 v1.0.37 的无 Content-Length 流式响应 (电视老播放器很可能不兼容),
#       /pl 恢复一次性 Content-Length 下发, 与 v1.0.29 行为一致; 正片仍为 variant 单跳
#     - 新增界面内「播放诊断」分类: 电视端取不到日志, 把 playerContent//pl//seg 的
#       目标类型、耗时、状态码、字节数、是否卡片等记录内存, 在电视上进入该分类即可
#       直接查看, 用于定位 32 位电视 OK 影视首击失败的真实原因 (不改变播放行为)
#   v1.0.37
#     - 根治 32 位电视 OK 影视首击失败 (同文件 64 位手机版正常, 故非插件代码回归):
#       实测 /pl 首字节时间=整个 456KB 清单拉完才一次性下发, 电视版「无数据读超时」
#       更短, 首击等待期间收不到任何数据被判失败; 备用/再击因清单已缓存立即发数据
#       故成功。两处修复:
#       ① 详情页同步解析 master→variant (带映射缓存), 代理正片与备用在播放器看来
#         都是媒体清单 URL, 不再有 master 两跳差异;
#       ② /pl 媒体清单无缓存时改流式逐行转发 (无 Content-Length, 读到 EOF),
#         首行 #EXTM3U 即达、播放器持续有数据, 不再无数据超时; 同时写缓存供下次秒回;
#         master 保留两跳展开兜底, playerContent 仍零网络请求
#   v1.0.36
#     - 回归 v1.0.29 播放行为并消除 v1.0.35 引入的新阻塞: playerContent 不再做任何
#       同步网络请求 (v1.0.35 同步解析 master 在慢网络下 pc 达 3.6s, 会被 OK 影视
#       调用超时掐断致首击失败)。master→variant 解析仅放后台预热线程;
#       /pl 与 localProxy 改用非阻塞映射 _cached_variant (只读缓存不拉取):
#       预热完成则直接媒体清单秒回 (单跳), 未完成与 v1.0.29 两跳展开完全一致。
#       保留 v1.0.34 分片透传与 v1.0.33 详情缓存命中预热
#   v1.0.35
#     - 根治代理正片「首击播不出、备用能播、备用播后正片也能播」: 正片 playlist.m3u8
#       是 master, 原来 /pl 把 master 解析+variant 子清单两跳合并进一次播放器请求,
#       慢网络首击必超 8s 读超时; 备用仅单跳故能播, 备用播后连接/缓存热了正片也能播。
#       修复: 新增 _resolve_media_playlist, master→variant 解析前置到 playerContent
#       与预热 (小文件+映射缓存 1800s), /pl 从此只承担「媒体清单」单跳, 与备用同量级;
#       清晰度仍按 master 自动优选 (1080p 影片正片不受影响);
#       /pl 对 master 保留两跳展开作兼容兜底; localProxy 未改, 走同一 /pl 兼容路径
#   v1.0.34
#     - 修复代理正片首击播不出的真正根因: surrit 把 HLS 视频分片伪装成图片扩展名
#       (/<uuid>/720p/video0.jpeg, 内容实为 MP2T), /seg 按扩展名当图片处理,
#       文件头校验把 MP2T 误判为「非图片响应」并回退彩色首字母卡片 —— 播放器
#       首击 (无 Range) 收到 PNG 无法解码; 带 Range 的重试绕过校验故能播。
#       修复: /seg 按清晰度目录识别视频分片, 不做图片缓存/文件头校验/卡片兜底,
#       直接透传 video/MP2T, 失败回 502 供播放器重试; 分片失败不杀代理的保护不变。
#       实测: 修复前 /seg 分片返回 1559 字节 PNG 卡片, 修复后返回 601600 字节 MP2T
#     - 清单缓存 TTL 回退 90s (v1.0.33 的 300s 撤回); 详情缓存命中预热与
#       playerContent /pl 前预热保留, 覆盖历史记录直接播放的冷启动
#   v1.0.33
#     - 修复代理正片首击再次播不出: 根因是命中详情缓存 (300s) 时直接返回、
#       跳过播放清单预热, 而清单缓存 90s 更短 —— 再次进入详情/历史记录播放时
#       清单已过期, 首击冷启动 master→子清单两跳超播放器 8s 读超时 (备用单跳故能播)。
#       修复: 命中详情缓存也预热; playerContent 代理线返回 /pl 前同步预热
#       (在途单飞共享, 历史记录直接播放也覆盖); 清单缓存 TTL 90s→300s 与详情对齐
#   v1.0.32
#     - 修复简介不显示: vod_content 恢复为纯简介正文 (回到以往位置, 详情信息最后);
#       番号/发行商/系列/标签改到 vod_remarks, 发行日期/类型仍走 vod_year/vod_class
#     - 修复看过的影片再次打开历史记录不显示图片: vod_pic 不再返回 data:image URI
#       (Glide 不支持), 代理死亡/图床故障时也统一返回本机反代 /seg 的 http URL,
#       由 /seg 输出本地彩色首字母卡片字节兜底, 不直连、不漏 IP
#   v1.0.31
#     - 详情页与网页端对齐: 补齐发行日期、番号、类型、发行商、系列、标签;
#       按真实页面 info 区 <span>字段:</span> 行解析 (标签兼容繁体「标籤」),
#       填充 vod_year/vod_pubdate/vod_class/type_name 标准字段,
#       并将完整元信息拼到简介前部, 任何客户端均可见
#   v1.0.30
#     - 所有失败路径下的深蓝渐变兜底图全部替换为彩色首字母卡片: 本地纯 Python
#       (zlib/struct, 无 PIL、无网络) 渲染 5×7 点阵首字母彩色渐变卡片, 按 badge 缓存;
#       与网络版 dummyimage 卡片共用同一字母与配色。代理/图床故障时绝不直连、不漏 IP,
#       也不再出现深蓝渐变占位图。
#   v1.0.29
#     - 修复「详情页代理正片首击播不出、点代理备用后再点正片才播」: 根因是代理正片的
#       /pl 需 2 跳 (master 解析 + 1080p 子清单) 且 1080p 清单更大, 冷启动加载超过
#       播放器 ~8s 读超时; 代理备用仅 1 跳故能播, 连接预热后正片也能播。
#       修复: detailContent 后台提前解析并缓存播放清单 (单飞), /pl 与 localProxy
#       命中即秒回; fetch_abs_playlist 增加同代理瞬断重试 (不直连、不漏 IP);
#       首跳超时 6s→8s 以适配播放器读超时。代理线仍全程走 7144, 绝不静默直连。
#   v1.0.28
#     - 反代改用固定端口 47311, 避免每次启动换端口导致客户端缓存图片 URL 失效显示 NO COVER
#     - /seg 校验图片文件头, CDN 返回 HTML 错误页时改给彩色卡片
#     - 本地兜底图换成无色文字的渐变占位, 彻底移除 NO COVER 字样
#   v1.0.27
#     - 封面缺失或图床短路故障时统一显示彩色首字母卡片, 不再出现 NO_COVER
#   v1.0.26
#     - 详情页大封面改走 d-surrit 同源图 (fourhoi 对部分影片 403, 曾导致整页 NO_COVER)
#     - 女优一览/排行缺人像时改显示彩色首字母卡片, 不再出现 NO_COVER
#   v1.0.25
#     - 恢复「全部类型」和「全部发行商」的彩色首字母封面: 不再把 dummyimage 强制
#       换成 NO_COVER 本地占位, 改为经 7144 正常加载 (实测 200 image/png)
#   v1.0.24
#     - 修复冷启动进入详情页慢: 主站候选改为 fans/media 优先、missav.ws 置最后,
#       直连超时的域名 10 分钟内不再尝试; 实测 18.57 秒降至 2.54 秒
#     - 新增详情结果短时缓存 (300 秒), 再次进入同一影片 0 秒返回;
#       仍只在成功抓取页面时缓存, 主站直连授权与封面/播放代理规则不变
#   v1.0.23
#     - 封面提速: 本机 /seg 增加图片内存缓存 (上限 400 条/24MB/30 分钟, 可淘汰),
#       重复浏览同一分类不再每次重新握手下载; 实测 0.6 秒降至约 0.01 秒
#     - 仅缓存完整图片响应; Range 请求与视频/分片一律不缓存, 代理与隐私规则不变
#   v1.0.22
#     - 修复部分影片代理正片/正片专线加载失败: 详情页真实 CDN 为 c-surrit.mrstcdn.store,
#       不再错误重建为 surrit.mrstcdn.store
#     - 代理备用/备用线路弃用持续 403 的 surrit.com, 改用 c-surrit 通用 720p 播放列表;
#       代理线仍仅走 7144, 两条专线仍返回原始地址直连
#   v1.0.21
#     - 修复主站经 7144 返回 403 导致列表/详情不可用: 经用户明确授权, 仅主站 HTML
#       直连回退并在 5 分钟后重试 7144; 封面/播放列表/分片仍仅走 7144
#     - 主站及图片 CDN 的 403/超时不再误标整个代理死亡; 视频资源代理健康判定不变
#     - 旧图床永久占位改为失败缓存 5 分钟并自动重试, 恢复后清除状态并使用真实封面
#   v1.0.20
#     - 删除自动代理探测函数、代理选择缓存及 _opener_direct 残留,
#       生效配置仅保留 FIXED_PROXY = http://192.168.1.8:7144
#     - 主站候选与默认请求固定使用该代理; 手动正片专线/备用线路直连例外不变
#   v1.0.19
#     - 按用户确认: 主站/封面/默认播放固定经 192.168.1.8:7144,
#       移除自动代理选择和 ext 代理覆盖, 禁止自动直连回退
#     - 保留用户手动选择正片专线/备用线路时的直连例外; 代理或主站不可用时默认请求失败关闭
#   v1.0.18
#     - 修复 OK影视无法访问 127.0.0.1 /seg 时封面仍空白: 故障图床/占位图改为内嵌 PNG,
#       无代理或反代失败也返回本地图片, 不产生封面外网请求且不泄露真实 IP
#   v1.0.17
#     - 修复 d.surrit.mrstcdn.store TLS 握手失败导致封面 /seg 返回 502:
#       原图失败时经同一代理回退到带影片编号的 dummyimage 占位图, 禁止直连
#     - 反代内代理请求成功后同步恢复存活状态; 原图 CDN 恢复后自动使用真实封面
#   v1.0.16
#     - 修复代理备用站点抓取成功后未清除 _proxy_dead, 导致首页各分类封面被统一留空;
#       代理请求成功即恢复存活状态, 手动直连与失败关闭规则不变
#   v1.0.15
#     - 隐私规则: 代理正片/代理备用仅走代理, 代理或反代不可用返回空地址;
#       正片专线/备用线路仅由用户手动选择后直连
#     - OK影视封面恢复反代且失败留空; 播放列表/分片/localProxy 禁止自动直连重试
#     - 已配置/探测到代理后, 站点抓取标死代理也不再切换直连 opener
#   v1.0.14
#     - 修复 OK影视首页分类封面不显示: 列表/文件夹/详情封面直接返回原始地址,
#       不再改写为设备无法访问的 127.0.0.1 /seg, 反代失败也不再产生空 vod_pic
#     - 修正 dummyimage 占位图查询参数 (&text= → ?text=); 播放代理逻辑保持不变
#   v1.0.13
#     - pyflakes 静态扫描清理: 删除未使用的 os / base64 导入 (全文件零引用,
#       无行为变化)
#   v1.0.12
#     - 恢复 192.168.1.8:7144 自动探测 (代理优先); 仍须经真实请求校验,
#       不再仅凭端口连通就采用
#   v1.0.11
#     - 代理探测改为真实请求校验;
#       坏代理返回 400/403/407/502/504 连续 2 次标死并直连重试
#     - HEAD/OPTIONS 不再 501: HEAD 轻量返回路由头, OPTIONS 返回 Allow
#     - 冷启动: 分类缓存单飞, /cat 与预热统一 5 页 (支持 ?pages=N),
#       /all.m3u 只读已就绪缓存, 跳过 4 个纯文件夹分类
#     - /seg 透传 Range, 支持 206/Content-Range 与本地切片兜底
#     - ThreadingHTTPServer 3.6 回退; serve 捕获端口占用并明确提示
#   v1.0.10 (2026-11-11)
#     - 详情页线路扩为 4 条 (原序): 代理正片 / 正片专线 / 代理备用 / 备用线路
#     - playerContent 按 flag 分流: 代理线清 _proxy_dead 再走反代, 不可用则回退直连;
#       直连线始终直连绝不改写; 未知 flag 维持原「存活走代理」行为
#   v1.0.9 (2026-11-11)
#     - 节点慢/不稳定: 超时 (TimeoutError/socket.timeout) 与拒绝/重置一样标死代理并直连重试,
#       修复 OK影视播放框「连接超时」且不自动切直连的问题
#     - 代理首跳短超时 (6s): 避免等满 15s 播放器先放弃; 标死后直连仍用完整 SRV_TIMEOUT
#   v1.0.8 (2026-11-10)
#     - 漏口封堵: dummyimage 早退绕过反代、代理存活时非白名单资源仍直连 —— 一律改走本机反代
#     - 白名单分层: 回环反代 (仅 127.0.0.1) 放行任意 http(s); 服务端 /seg /pl 仍白名单防 SSRF
#     - 代理存活但反代启动失败: 播放/封面返回空地址并记日志, 禁止回退直连 CDN 漏 IP
#     - 静态导出: 跳过回环改写 (避免文件里写死已退出的随机端口);
#       探测到代理时无 --force-direct 直接拒绝导出
#   v1.0.7 (2026-11-10)
#     - /seg 反代增加 CDN/站点 host 白名单, 拦截 SSRF (仅 surrit/sixyik/fourhoi/missav)
#     - 代理存活时 TVBox 插件播放改走本机反代 (playerContent 返回 127.0.0.1 /pl /seg),
#       封面图同样改写; 设备不再直连 CDN, 真实 IP 只出现在代理出口
#     - 代理连接层失败 (拒绝/重置) 时标死并直连重试一次: fetch_abs_playlist 与 /seg 对齐
#     - 静态导出 --static 在探测到代理时告警: 文件内嵌直连地址, 播放会暴露真实 IP
#     - 实现 localProxy (TVBox 内置代理入口): m3u8 重写分片 + 分片经代理取流
#   v1.0.6 (2026-11-10)
#     - 代理语义收紧为「隐藏真实 IP」: 代理存活时站点/playlist/分片全部经代理,
#       仅在代理连接层失败 (拒绝/重置/超时) 时标记死亡并改直连
#     - 代理存活时不再因 missav.fans/media 可用而放弃代理 (_switch_host 不再切直连优先)
#     - 服务模式新增 /seg 反代: 代理存活时 playlist 分片改写为本机 /seg?u=...,
#       由服务端经代理拉取后回给播放器, 播放器不再直连 CDN
#   v1.0.5 (2026-11-10)
#     - 详情页按原网页显示: 导演取 og:video:director/导演链接, 演员取站内女优链接
#       (回退 og:video:actor), 简介用原页 meta description, 不再加交流群前缀
#     - 全站清除「蝴蝶影视/蝴蝶」: 插件名、列表标注、线路名、详情默认值均去品牌化
#   v1.0.4 (2026-11-10)
#     - 直连域名: 写入 missav.fans / missav.media (抓取/详情/播放均无需代理)
#     - 代理优先: 有代理先走 missav.ws; 代理不可用或 ws 失败时自动切换直连域名
#     - 详情播放: 兼容 surrit.mrstcdn.store 与 packer 页, 播放地址优先 mrstcdn (直连可播)
#     - 播放头 Referer/Origin 跟随当前活动域名, 不再写死 missav.ws
#   v1.0.3 (2026-11-10)
#     - 分类末尾新增: 韩国直播 (klive → /cn/klive)、中国直播 (clive → /cn/clive)
#     - banned_slugs 加入 klive/clive 与页脚工具页 (contact/ads/terms/...),
#       防止导航/页尾链接被解析成伪影片条目
#     - 视频编号须含数字: 筛选空结果时回退正则不再误抓 contact/ads 等页脚链接
#   v1.0.2 (2026-11-10)
#     - 缓存上限: _cat_cache/_vid_cache 超过 512 条按最旧淘汰, 防长期运行内存增长
#     - 线程隔离: 服务模式 get_spider 改为线程本地实例, 避免多线程共用 opener/cookiejar
#     - 安全提示: 启动横幅与首页注明监听 0.0.0.0 (局域网可达)
#     - 非法筛选值统一: height/cup/age/debut/sort/filters 不在合法集合时按 all 忽略
#       (原 age=abc 返回默认、height=999 返回空, 现统一为忽略)
#   v1.0.1 (2026-11-10)
#     - 女优筛选与网页对齐: sort 增加 debut(出道)
#     - 女优 age 取值改为网页真实值: <20→0-20, >60→60-99 (原值为无效参数)
#     - 女优 debut 年份下限 2008→2000, 与网页 27 档一致
#   v1.0.0 (2026-11-10)
#     - 首个版本化发布; 文件由 MissAV.py 更名为 MissAV1.py
#     - 代理: 支持 ext 配置 {"proxy": "..."}; 自动探测列表含 127.0.0.1 与 192.168.1.8:7144
#     - resolve_play_url: 解析失败不再写入缓存, 避免瞬时错误导致 120 秒持续 503/黑屏
#     - serve 横幅: 缓存时长与聚合页数改为动态输出, 与 --cache-mins / --pages 实际值一致
#     - 服务器模式 (ysp-live 式 M3U): /all.m3u /cat/ /v/ /health, 静态导出 --static
#
# 约定: 以后每次更新递增版本号并在此追加一条更新简介 (最新在最上)

import sys
import os
import re
import json
import base64
import html as html_lib
import urllib.request
import urllib.parse
from urllib.parse import urlparse, quote, unquote
import http.cookiejar
import gzip
import zlib
import ssl
import socket

# /seg、localProxy、封面反代仅允许这些 host (防 SSRF; 子域同放行)
# 注意: 仅约束「对局域网暴露的服务端 /seg /pl」; 回环反代不查此表 (见 _revproxy_host_ok)
_SEG_ALLOWED_HOSTS = frozenset((
    "surrit.mrstcdn.store",
    "surrit.com",
    "sixyik.com",
    "fourhoi.com",
    "missav.fans",
    "missav.media",
    "missav.ws",
    "dummyimage.com",
))

# 反代固定端口: 端口随机变化会让客户端缓存的图片 URL 全部失效并显示 NO COVER
_REVPROXY_PORTS = (47311, 47312, 47313, 47314)

# 合法图片文件头, 用于识别 CDN 返回的 HTML 错误页
_IMG_MAGIC = (b"\xff\xd8\xff", b"\x89PNG\r\n\x1a\n", b"GIF87a", b"GIF89a", b"RIFF", b"BM")


def _is_image_bytes(data):
    return bool(data) and any(data.startswith(x) for x in _IMG_MAGIC)

# 封面缺失/图床故障时的统一外观: 彩色首字母卡片
_COVER_CARD_COLORS = (
    ("1e3a8a", "60a5fa"), ("14532d", "4ade80"), ("701a75", "f472b6"),
    ("7c2d12", "fb923c"), ("312e81", "818cf8"), ("831843", "fb7185"),
)


def _cover_badge(ref):
    """从封面/占位 URL 提取要显示的首字母 (取不到则 '?')。"""
    badge = "?"
    try:
        parsed = urllib.parse.urlparse(ref or "")
        label = (urllib.parse.parse_qs(parsed.query).get("text") or [""])[0].strip()
        if not label or label.upper() == "NO_COVER":
            parts = [x for x in unquote(parsed.path).strip("/").split("/")
                     if x and not x.lower().startswith("cover")]
            label = parts[-1] if parts else ""
        label = re.sub(r"^\d{2,4}x\d{2,4}$", "", label).replace("-", " ").strip()
        badge = label.upper()[:1] or "?"
    except Exception:
        pass
    return badge


def _cover_letter_card(ref):
    """按影片编号/名称生成彩色首字母卡片 (经 7144 加载), 避免出现 NO_COVER。"""
    badge = _cover_badge(ref)
    bg, fg = _COVER_CARD_COLORS[sum(ord(c) for c in badge) % len(_COVER_CARD_COLORS)]
    return "https://dummyimage.com/640x360/%s/%s.png?text=%s" % (bg, fg, quote(badge))


# ---- 本地彩色首字母卡片: 无网络/无 PIL, 用于替换深蓝渐变兜底图 ----
# 7 行 x 5 列点阵字体 ('#' = 亮像素); 字体外字符统一回退 '?', 保证始终彩色卡片
_FONT_5X7 = {
    "0": (".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."),
    "1": ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "2": (".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"),
    "3": ("#####", "....#", "...#.", "..#..", "...#.", "....#", ".###."),
    "4": ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    "5": ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    "6": ("..##.", ".#...", "#....", "####.", "#...#", "#...#", ".###."),
    "7": ("#####", "....#", "...#.", "..#..", ".#...", ".#...", ".#..."),
    "8": (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    "9": (".###.", "#...#", "#...#", ".####", "....#", "...#.", ".##.."),
    "A": (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "B": ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    "C": (".####", "#....", "#....", "#....", "#....", "#....", ".####"),
    "D": ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    "E": ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    "F": ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    "G": (".####", "#....", "#....", "#..##", "#...#", "#...#", ".####"),
    "H": ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "I": (".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "J": ("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."),
    "K": ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    "L": ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    "M": ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    "N": ("#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"),
    "O": (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "P": ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    "Q": (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    "R": ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    "S": (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    "T": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    "U": ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "V": ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    "W": ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"),
    "X": ("#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"),
    "Y": ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
    "Z": ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    "?": (".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."),
    "!": ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
    " ": (".....", ".....", ".....", ".....", ".....", ".....", "....."),
}
_LOCAL_CARD_BYTES = {}  # badge -> 渲染好的 PNG 字节 (仅约 36 种, 缓存避免重复绘制)


def _u32(n):
    return (n & 0xffffffff).to_bytes(4, "big")


def _hex_rgb(h):
    h = (h or "").lstrip("#")
    if len(h) < 6:
        return (30, 58, 138)
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def _render_letter_card_png(badge, W=640, H=360, scale=40):
    """纯 Python 生成一张彩色首字母卡片 PNG (垂直渐变背景 + 居中大字)。"""
    glyph = _FONT_5X7.get(badge) or _FONT_5X7["?"]
    bg, fg = _COVER_CARD_COLORS[sum(ord(c) for c in badge) % len(_COVER_CARD_COLORS)]
    bgr = _hex_rgb(bg)
    fgr = _hex_rgb(fg)
    bot = tuple(min(255, c + 45) for c in bgr)
    fg_b = bytes(fgr)
    gw, gh = 5 * scale, 7 * scale
    x0 = (W - gw) // 2
    y0 = (H - gh) // 2
    raw = bytearray()
    for y in range(H):
        t = y / (H - 1)
        r = int(bgr[0] * (1 - t) + bot[0] * t)
        g = int(bgr[1] * (1 - t) + bot[1] * t)
        b = int(bgr[2] * (1 - t) + bot[2] * t)
        row = bytearray((r, g, b)) * W
        gy = (y - y0) // scale
        if 0 <= gy < 7:
            line = glyph[gy]
            for gx in range(5):
                if line[gx] == "#":
                    xs = x0 + gx * scale
                    x1 = max(0, xs)
                    x2 = min(W, xs + scale)
                    if x2 > x1:
                        row[x1 * 3:x2 * 3] = fg_b * (x2 - x1)
        raw.append(0)          # PNG 行过滤器: None
        raw.extend(row)
    sig = b"\x89PNG\r\n\x1a\n"

    def chunk(typ, data):
        return _u32(len(data)) + typ + data + _u32(zlib.crc32(typ + data))

    ihdr = W.to_bytes(4, "big") + H.to_bytes(4, "big") + bytes([8, 2, 0, 0, 0])
    return sig + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b"")


def _local_letter_card_bytes(ref):
    badge = _cover_badge(ref)
    data = _LOCAL_CARD_BYTES.get(badge)
    if data is None:
        data = _render_letter_card_png(badge)
        if len(_LOCAL_CARD_BYTES) < 64:
            _LOCAL_CARD_BYTES[badge] = data
    return data


def _local_letter_card_datauri(ref):
    return "data:image/png;base64," + base64.b64encode(_local_letter_card_bytes(ref)).decode("ascii")

# 服务模式置 True: 封面由 Handler 按请求 Host 改写 /seg, 不用 127.0.0.1 反代
# (否则局域网订阅端拿不到服务器回环地址)
_srv_mode = False
# 静态导出置 True: 跳过一切反代改写 (进程退出后随机端口失效, 文件必须内嵌可用直连地址)
_static_mode = False


def _seg_host_ok(url):
    try:
        host = (urlparse(url).hostname or "").lower()
    except Exception:
        return False
    if not host:
        return False
    if host in _SEG_ALLOWED_HOSTS:
        return True
    for h in _SEG_ALLOWED_HOSTS:
        if host.endswith("." + h):
            return True
    return False


def _revproxy_host_ok(url, proxy_alive=False):
    """回环反代/localProxy 取流放行:
    - 代理存活 → 任意 http(s) (取流走代理, 不漏 IP; 反代仅 127.0.0.1 可达)
    - 代理死亡 → 仅服务端白名单 (防借回环反代扫内网)"""
    try:
        p = urlparse(url)
    except Exception:
        return False
    if p.scheme not in ("http", "https") or not p.hostname:
        return False
    if proxy_alive:
        return True
    return _seg_host_ok(url)


def _conn_layer_fail(reason):
    """连接层失败: 拒绝/重置/超时 → 代理慢节点或不可达, 应标死并终止代理请求。
    HTTPError 等在调用方已单独处理, 不会走到这里。"""
    if isinstance(reason, (ConnectionRefusedError, ConnectionResetError, TimeoutError)):
        return True
    # py<3.10 的 socket.timeout; 3.10+ 已是 TimeoutError 别名
    if type(reason).__name__ in ("timeout", "TimeoutError"):
        return True
    return False


try:
    from base.spider import Spider as SpiderBase
except ImportError:
    class SpiderBase(object):
        def getCache(self, key): return None
        def setCache(self, key, value): return "fail"
        def delCache(self, key): return "fail"

class Spider(SpiderBase):
    # MissAV 主站候选域名; 默认经 7144, 仅主站 HTML 403 时允许直连回退
    DIRECT_HOSTS = ["https://missav.fans", "https://missav.media"]
    PROXY_HOST = "https://missav.ws"

    def __init__(self):
        super(Spider, self).__init__()
        self.primaryHost = self.PROXY_HOST
        self.fallbackHost = self.DIRECT_HOSTS[0]
        self.baseHost = self.primaryHost
        self._proxy_ok = False
        self._proxy_dead = False   # 代理曾可用但连接层失败 → 代理请求失败关闭
        self._proxy_fail = 0       # 代理出口连续 HTTP 错误计数 (400/407/502/504)
        self._prefer_direct = False
        self._main_direct_hosts = {}  # 主站 403 直连回退时间; 5 分钟后重试 7144
        self._main_direct_fail = {}   # 主站直连失败时间; 10 分钟内不再直连该域名
        self._host_cooldown = {}      # 经 7144 403/超时的域名 -> 冷却截止; 期内 _fetch 跳过

        self._ua = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36"
        self.options = {}

        self.categoryRoutes = {
            "chinese_subtitle": "/dm278/cn/chinese-subtitle",
            "new": "/dm539/cn/new",
            "release": "/dm635/cn/release",
            "uncensored_leak": "/dm817/cn/uncensored-leak",
            "today_hot": "/dm301/cn/today-hot",
            "weekly_hot": "/dm170/cn/weekly-hot",
            "monthly_hot": "/dm273/cn/monthly-hot",
            "actresses": "/cn/actresses",
            "actresses_ranking": "/cn/actresses/ranking",
            "genres": "/cn/genres",
            "makers": "/cn/makers",
            "vr": "/cn/genres/VR",
            "fc2": "/dm597/cn/fc2",
            "heyzo": "/dm2208642/cn/heyzo",
            "tokyohot": "/dm42/cn/tokyohot",
            "1pondo": "/dm5199603/cn/1pondo",
            "caribbeancom": "/dm7704788/cn/caribbeancom",
            "caribbeancompr": "/dm91887/cn/caribbeancompr",
            "10musume": "/dm7208981/cn/10musume",
            "pacopacomama": "/dm3600557/cn/pacopacomama",
            "gachinco": "/dm150/cn/gachinco",
            "siro": "/dm36/cn/siro",
            "luxu": "/dm34/cn/luxu",
            "gana": "/dm34/cn/gana",
            "scute": "/dm38/cn/scute",
            "maan": "/dm1004/cn/maan",
            "ara": "/dm34/cn/ara",
            "naughty4610": "/dm33/cn/naughty4610",
            "naughty0930": "/dm37/cn/naughty0930",
            "madou": "/dm63/cn/madou",
            "twav": "/dm31/cn/twav",
            "furuke": "/dm15/cn/furuke",
            "marriedslash": "/dm37/cn/marriedslash",
            "xxxav": "/dm42/cn/xxxav",
            "klive": "/cn/klive",
            "clive": "/cn/clive"
        }

        self.color_palette = [
            ("1e3a8a", "60a5fa"), ("14532d", "4ade80"), ("701a75", "f472b6"),
            ("7c2d12", "fb923c"), ("1f2937", "38bdf8"), ("312e81", "818cf8"),
            ("831843", "fb7185"), ("064e3b", "34d399"), ("3b0764", "c084fc")
        ]

        self.ctx = ssl.create_default_context()
        self.ctx.check_hostname = False
        self.ctx.verify_mode = ssl.CERT_NONE

        self.cj = http.cookiejar.CookieJar()
        self._build_opener()

    FIXED_PROXY = "http://192.168.1.8:7144"

    def _build_opener(self):
        # 主站/封面/默认播放仅走 7144; 不探测其他代理, 不自动直连回退。
        self._proxy_ok = True
        self._proxy_dead = False
        self._prefer_direct = False
        proxy_handlers = [
            urllib.request.HTTPCookieProcessor(self.cj),
            urllib.request.HTTPSHandler(context=self.ctx),
            urllib.request.ProxyHandler({
                'http': self.FIXED_PROXY, 'https': self.FIXED_PROXY
            })
        ]
        self._opener_proxy = urllib.request.build_opener(*proxy_handlers)
        # 仅主站 HTML 403 回退使用; 空 ProxyHandler 防止意外读取环境代理。
        self._opener_main_direct = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(self.cj),
            urllib.request.HTTPSHandler(context=self.ctx),
            urllib.request.ProxyHandler({})
        )
        self.opener = self._opener_proxy
        self.primaryHost = self.PROXY_HOST
        self.baseHost = self.primaryHost

    def _proxy_alive(self):
        """固定 7144 代理是否仍应使用, 以及是否发生连接层死亡。"""
        return bool(self._proxy_ok and not self._proxy_dead and getattr(self, "_opener_proxy", None))

    def _mark_proxy_dead(self):
        """记录代理异常; 固定代理不得切换直连 opener, 防止静默泄露 IP。"""
        if self._proxy_ok and not self._proxy_dead:
            self._proxy_dead = True
            self._proxy_fail = 0

    def _opener_for(self, host):
        return self._opener_proxy

    def _host_candidates(self):
        """直连可用的主站优先 (baseHost 最前), missav.ws 直连必超时故置最后。"""
        hosts = []
        cur = self.baseHost
        if cur in self.DIRECT_HOSTS:
            hosts.append(cur)
        for h in self.DIRECT_HOSTS:
            if h not in hosts:
                hosts.append(h)
        hosts.append(self.PROXY_HOST)
        return hosts

    @staticmethod
    def _swap_host(url, new_host):
        p = urllib.parse.urlparse(url)
        np = urllib.parse.urlparse(new_host)
        return urllib.parse.urlunparse(
            (np.scheme or "https", np.netloc, p.path, p.params, p.query, p.fragment)
        )

    def _switch_host(self, host):
        """记录当前可用站点 (供 Referer); 代理存活时绝不因此放弃代理。"""
        self.primaryHost = host
        self.baseHost = host
        # 只有从未配置/探测到代理才允许「直连优先」固化
        if host in self.DIRECT_HOSTS and not self._proxy_ok:
            self._prefer_direct = True

    @staticmethod
    def _fetch_ok(res):
        text = res.get("text") or ""
        return (res.get("code") == 200 and len(text) >= 2000
                and "Just a moment" not in text)

    def init(self, extend=""):
        if isinstance(extend, dict):
            self.options = extend
        elif extend:
            try:
                self.options = json.loads(extend)
            except Exception:
                self.options = {}
        # 诊断落盘开关: ext 传 {"diagLog": false} 关闭 (默认开, 不传即开)
        global _DIAG_LOG_ON
        if isinstance(self.options, dict) and "diagLog" in self.options:
            _DIAG_LOG_ON = str(self.options.get("diagLog")).lower() not in ("0", "false", "no", "off")
        # 代理存活时确保本机反代在跑 (TVBox 插件播放/封面走它, 不直连 CDN)
        try:
            if self._proxy_alive():
                _ensure_revproxy(self)
        except Exception:
            pass
        return True

    def getName(self):
        return "MissAV"

    def isVideoFormat(self, url):
        low = (url or "").lower()
        return any(k in low for k in (".m3u8", ".mp4", ".flv", ".mkv", ".avi", ".ts", ".mpd", "index.png"))

    def manualVideoCheck(self):
        return False

    def _clean_pic_url(self, raw_pic, fallback_id=""):
        p = str(raw_pic or "").strip()
        if p.startswith("//"):
            p = "https:" + p
        elif p.startswith("/"):
            p = urllib.parse.urljoin(self.baseHost, p)

        if not p and fallback_id:
            # 与列表同源的封面更稳定; fourhoi 对部分影片返回 403
            p = "https://d-surrit.mrstcdn.store/%s/cover-t.jpg" % fallback_id

        if not p:
            p = _cover_letter_card("")

        # 彻底移除 @Referer= 与 @User-Agent= 等 iOS 无法识别的语法糖后缀
        if "@Referer=" in p:
            p = p.split("@Referer=")[0]
        # OK影视封面只允许经代理获取; 代理/反代不可用时留空, 不静默直连
        return self._maybe_seg(p)

    def _maybe_seg(self, url):
        """封面统一返回本机反代 /seg 的 http URL: 代理存活时经 7144 拉图;
        代理死亡/图床故障时由 /seg 输出本地彩色首字母卡片字节兜底。
        vod_pic 绝不返回 data URI —— OK 影视历史记录等场景的 Glide 加载器
        不支持 data:image, 会导致「看过的影片再次打开不显示图片」。"""
        if _static_mode or _srv_mode:
            return url
        if not url:
            url = _cover_letter_card("")
        if not url.startswith(("http://", "https://")):
            return _local_letter_card_datauri(url)
        host = (urlparse(url).hostname or "").lower()
        if host:
            with _COVER_HOST_LOCK:
                failed_at = _COVER_HOST_FAIL.get(host, 0)
            if failed_at and _time.time() - failed_at < _COVER_HOST_RETRY_SECS:
                # 图床短期故障: 目标换成彩色首字母卡片, /seg 拉不到再回退本地卡片
                if host != "dummyimage.com":
                    url = _cover_letter_card(url)
        port = _ensure_revproxy(self)
        if not port:
            _log("反代启动失败, 使用本地封面以隐藏真实 IP: %s" % url)
            return _local_letter_card_datauri(url)
        # 代理死亡同样返回 /seg URL: handler 判代理死亡后回退本地卡片, 不直连、不漏 IP
        return _seg_proxy_url(url, "127.0.0.1:%d" % port)

    def _raw_fetch(self, target_url, host_ctx="", main_direct=False):
        cur_host = host_ctx if host_ctx else self.baseHost
        headers = {
            "User-Agent": self._ua,
            "Referer": cur_host + "/",
            "Origin": cur_host,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Accept-Encoding": "gzip, deflate",
            "Connection": "keep-alive"
        }
        opener = self._opener_main_direct if main_direct else self._opener_for(cur_host)
        try:
            req = urllib.request.Request(target_url, headers=headers)
            with opener.open(req, timeout=8) as resp:
                raw = resp.read()
                enc = getattr(resp, "headers", {}).get("Content-Encoding", "")
                if raw.startswith(b"\x1f\x8b") or enc == "gzip":
                    raw = gzip.decompress(raw)
                elif enc == "deflate":
                    try:
                        raw = zlib.decompress(raw)
                    except Exception:
                        raw = zlib.decompress(raw, -zlib.MAX_WBITS)
                text = raw.decode("utf-8", errors="ignore")
                if not main_direct:
                    self._proxy_fail = 0
                    if self._proxy_ok and getattr(self, "_opener_proxy", None):
                        self._proxy_dead = False
                        self._prefer_direct = False
                return {"code": resp.getcode(), "text": text, "final_url": resp.geturl()}
        except urllib.error.HTTPError as e:
            if not main_direct:
                # 主站 403 是对当前出口的拒绝, 不代表 7144 无法获取图片/播放资源。
                if e.code == 403:
                    self._proxy_fail = 0
                elif self._proxy_alive() and e.code in (400, 407, 502, 504):
                    self._proxy_fail += 1
                    if self._proxy_fail >= 2:
                        self._mark_proxy_dead()
                else:
                    self._proxy_fail = 0
            return {"code": e.code, "text": ""}
        except Exception as e:
            reason = getattr(e, "reason", e)
            if not main_direct and self._proxy_alive() and _conn_layer_fail(reason):
                self._mark_proxy_dead()
            return {"code": -1, "text": ""}

    def _fetch(self, target_url):
        real_url = target_url
        if real_url.startswith("//"):
            real_url = "https:" + real_url
        elif real_url.startswith("/"):
            real_url = self.baseHost + real_url

        res = {"code": -1, "text": ""}
        # 慢域名快速失败: 冷却中的域名跳过 (仍有已授权直连窗口的域名除外);
        # 全部冷却时只放开冷却最早的一个做单点探测, 既不整站锁死也不全量重付超时
        candidates = self._host_candidates()
        now0 = _time.time()
        live = [h for h in candidates
                if now0 >= self._host_cooldown.get(h, 0)
                or now0 - self._main_direct_hosts.get(h, 0) < 300]
        if not live:
            live = [min(candidates, key=lambda h: self._host_cooldown.get(h, 0))]
        for host in live:
            url = self._swap_host(real_url, host)
            now = _time.time()
            direct_first = now - self._main_direct_hosts.get(host, 0) < 300
            # 直连超时的域名短期跳过, 避免每次进入页面都白等十几秒
            direct_blocked = now - self._main_direct_fail.get(host, 0) < 600
            used_direct = False
            res = None
            if direct_first and not direct_blocked:
                res = self._raw_fetch(url, host, main_direct=True)
                used_direct = True
                if not self._fetch_ok(res):
                    self._main_direct_hosts.pop(host, None)
                    if res.get("code") == -1:
                        self._main_direct_fail[host] = now
                        direct_blocked = True
                    used_direct = False
                    res = None
            if res is None:
                res = self._raw_fetch(url, host)
                if res.get("code") in (403, -1):
                    # 该域名经 7144 拒绝/超时: 冷却期内不再为它白等 (本回合并仍可直连回退)
                    self._host_cooldown[host] = now + _HOST_COOLDOWN_SECS
                elif self._fetch_ok(res):
                    self._host_cooldown.pop(host, None)
            if not used_direct and res.get("code") == 403 and not direct_blocked:
                # 用户明确授权: 仅主站 HTML 403 时直连, 图片和播放不进入此分支。
                _log("主站经 7144 返回 403, 仅主站页面临时直连: %s" % host)
                direct_res = self._raw_fetch(url, host, main_direct=True)
                if self._fetch_ok(direct_res):
                    self._main_direct_hosts[host] = now
                    self._main_direct_fail.pop(host, None)
                    used_direct = True
                    res = direct_res
                elif direct_res.get("code") == -1:
                    # 该域名直连不通 (如 missav.ws 需代理), 10 分钟内不再尝试
                    self._main_direct_fail[host] = now
            if self._fetch_ok(res):
                if not used_direct:
                    self._main_direct_hosts.pop(host, None)
                if host != self.baseHost:
                    self._switch_host(host)
                return res
        return res

    def homeContent(self, filter):
        classes = [
            {"type_name": "中文字幕", "type_id": "chinese_subtitle"},
            {"type_name": "最近更新", "type_id": "new"},
            {"type_name": "新作上市", "type_id": "release"},
            {"type_name": "无码流出", "type_id": "uncensored_leak"},
            {"type_name": "女优一览", "type_id": "actresses"},
            {"type_name": "女优排行", "type_id": "actresses_ranking"},
            {"type_name": "全部类型", "type_id": "genres"},
            {"type_name": "全部发行商", "type_id": "makers"},
            {"type_name": "VR 专区", "type_id": "vr"},
            {"type_name": "今日热门", "type_id": "today_hot"},
            {"type_name": "本周热门", "type_id": "weekly_hot"},
            {"type_name": "本月热门", "type_id": "monthly_hot"},
            {"type_name": "FC2", "type_id": "fc2"},
            {"type_name": "HEYZO", "type_id": "heyzo"},
            {"type_name": "东京热", "type_id": "tokyohot"},
            {"type_name": "一本道", "type_id": "1pondo"},
            {"type_name": "加勒比", "type_id": "caribbeancom"},
            {"type_name": "加勒比PR", "type_id": "caribbeancompr"},
            {"type_name": "天然素人", "type_id": "10musume"},
            {"type_name": "熟女俱乐部", "type_id": "pacopacomama"},
            {"type_name": "Gachinco", "type_id": "gachinco"},
            {"type_name": "SIRO", "type_id": "siro"},
            {"type_name": "LUXU", "type_id": "luxu"},
            {"type_name": "GANA", "type_id": "gana"},
            {"type_name": "S-CUTE", "type_id": "scute"},
            {"type_name": "PRESTIGE", "type_id": "maan"},
            {"type_name": "ARA", "type_id": "ara"},
            {"type_name": "顽皮4610", "type_id": "naughty4610"},
            {"type_name": "顽皮0930", "type_id": "naughty0930"},
            {"type_name": "麻豆传媒", "type_id": "madou"},
            {"type_name": "TWAV", "type_id": "twav"},
            {"type_name": "Furuke", "type_id": "furuke"},
            {"type_name": "人妻斩", "type_id": "marriedslash"},
            {"type_name": "XXX-AV", "type_id": "xxxav"},
            {"type_name": "韩国直播", "type_id": "klive"},
            {"type_name": "中国直播", "type_id": "clive"},
            {"type_name": "播放诊断", "type_id": "play_diag"}
        ]

        result = {"class": classes}

        if filter:
            filter_sort = {
                "key": "sort",
                "name": "排序",
                "init": "default",
                "value": [
                    {"n": "默认排序", "v": "default"},
                    {"n": "发行日期", "v": "released_at"},
                    {"n": "最近更新", "v": "published_at"},
                    {"n": "收藏最多", "v": "saved"},
                    {"n": "今日浏览", "v": "today_views"},
                    {"n": "本周浏览", "v": "weekly_views"},
                    {"n": "本月浏览", "v": "monthly_views"},
                    {"n": "总浏览数", "v": "views"}
                ]
            }
            filter_type = {
                "key": "filters",
                "name": "过滤",
                "init": "all",
                "value": [
                    {"n": "所有", "v": "all"},
                    {"n": "单人作品", "v": "individual"},
                    {"n": "多人作品", "v": "multiple"},
                    {"n": "中文字幕", "v": "chinese-subtitle"}
                ]
            }

            height_ranges = [
                "131-135", "136-140", "141-145", "146-150", "151-155",
                "156-160", "161-165", "166-170", "171-175", "176-180",
                "181-185", "186-190"
            ]
            filter_actress_height = {
                "key": "height",
                "name": "身高",
                "init": "all",
                "value": [{"n": "选择身高", "v": "all"}] + [{"n": "%scm" % r, "v": r} for r in height_ranges]
            }

            cups = ["A", "B", "C", "D", "E", "F", "G", "H", "I", "J", "K", "L", "M", "N", "O", "P", "Q"]
            filter_actress_cup = {
                "key": "cup",
                "name": "罩杯",
                "init": "all",
                "value": [{"n": "选择罩杯", "v": "all"}] + [{"n": "%s 罩杯" % c, "v": c} for c in cups]
            }

            filter_actress_age = {
                "key": "age",
                "name": "年龄",
                "init": "all",
                "value": [
                    {"n": "选择年龄", "v": "all"},
                    {"n": "< 20", "v": "0-20"},
                    {"n": "20 - 30", "v": "20-30"},
                    {"n": "30 - 40", "v": "30-40"},
                    {"n": "40 - 50", "v": "40-50"},
                    {"n": "50 - 60", "v": "50-60"},
                    {"n": "> 60", "v": "60-99"}
                ]
            }

            years = [str(y) for y in range(2026, 1999, -1)]
            filter_actress_debut = {
                "key": "debut",
                "name": "出道年份",
                "init": "all",
                "value": [{"n": "选择出道年份", "v": "all"}] + [{"n": "%s 以前" % y, "v": y} for y in years]
            }

            filter_actress_sort = {
                "key": "sort",
                "name": "排序",
                "init": "default",
                "value": [
                    {"n": "默认排序", "v": "default"},
                    {"n": "影片最多", "v": "videos"},
                    {"n": "出道", "v": "debut"}
                ]
            }

            filters_dict = {}
            for item in classes:
                cid = item["type_id"]
                if cid == "actresses":
                    filters_dict[cid] = [
                        filter_actress_sort,
                        filter_actress_height,
                        filter_actress_cup,
                        filter_actress_age,
                        filter_actress_debut
                    ]
                elif cid not in ("actresses_ranking", "genres", "makers"):
                    filters_dict[cid] = [filter_sort, filter_type]

            result["filters"] = filters_dict

        return result

    def homeVideoContent(self):
        res = self._fetch(self.primaryHost + "/dm247/cn")
        vod_list = self._parse_cards(res.get("text", ""), "video")
        return {"list": vod_list[:16]}

    def _parse_cards(self, html, mode="video"):
        if not html:
            return []

        body = html
        if "</nav>" in body:
            body = body.split("</nav>", 1)[1]
        elif "</header>" in body:
            body = body.split("</header>", 1)[1]

        vod_list = []
        seen_ids = set()

        if mode in ("actress", "actress_ranking"):
            is_ranking = (mode == "actress_ranking")

            chunks = re.findall(r'(<div[^>]*>\s*<a[^>]+href=["\'][^"\']*/actresses/[^"\']+["\'][^>]*>[\s\S]*?</div>\s*</div>)', body)
            if not chunks:
                chunks = re.findall(r'(<a[^>]+href=["\'][^"\']*/actresses/[^"\']+["\'][^>]*>[\s\S]*?</a>\s*<div[\s\S]*?</div>)', body)

            for block in chunks:
                href_m = re.search(r'href=["\']([^"\']*/actresses/[^"\']+)["\']', block)
                if not href_m:
                    continue
                href = href_m.group(1).strip()
                if href.endswith("/actresses/ranking") or "actresses/ranking" in href:
                    continue
                if href in seen_ids:
                    continue
                seen_ids.add(href)

                pic_m = re.search(r'(?:data-src|data-original|src)=["\']([^"\']+\.(?:jpg|jpeg|png|webp)[^"\']*)["\']', block, re.I)
                raw_pic = pic_m.group(1).strip() if pic_m else ""

                alt_m = re.search(r'alt=["\']([^"\']+)["\']', block)
                title = alt_m.group(1).strip() if alt_m else ""

                if not title:
                    txt_cands = re.findall(r'>([^<]+)<', block)
                    for tc in txt_cands:
                        t = tc.strip()
                        if t and not any(k in t for k in ("影片", "条", "條", "部", "出道", "年", "第", "名", "Ranking")):
                            if len(t) >= 2 and not t.isdigit():
                                title = t
                                break
                if not title:
                    title = "女优"

                title = html_lib.unescape(title)

                if raw_pic:
                    clean_pic = self._clean_pic_url(raw_pic)
                else:
                    # 缺人像时改用彩色首字母卡片, 不再显示 NO_COVER
                    label = title if title != "女优" else urllib.parse.unquote(href.rstrip("/").rsplit("/", 1)[-1]).replace("-", " ")
                    bg_color, fg_color = self.color_palette[len(seen_ids) % len(self.color_palette)]
                    clean_pic = self._maybe_seg(
                        "https://dummyimage.com/640x360/%s/%s.png?text=%s" % (
                            bg_color, fg_color, quote((label or "?").strip().upper()[:1] or "?")))

                if is_ranking:
                    rank_m = re.search(r'(第\s*\d+\s*名)', block)
                    sub_desc = rank_m.group(1).replace(" ", "") if rank_m else ""
                    remarks_text = sub_desc
                else:
                    count_m = re.search(r'(\d+)\s*(?:条影片|條影片|部影片|部)', block)
                    debut_m = re.search(r'(\d{4})\s*(?:出道|年出道)', block)
                    meta_arr = []
                    if count_m:
                        meta_arr.append("%s部" % count_m.group(1))
                    if debut_m:
                        meta_arr.append("%s出道" % debut_m.group(1))
                    sub_desc = " · ".join(meta_arr) if meta_arr else ""
                    remarks_text = sub_desc

                display_name = ("%s\n%s" % (title, sub_desc)) if sub_desc else title

                vod_list.append({
                    "vod_id": "folder@" + (href if href.startswith("http") else urllib.parse.urljoin(self.baseHost, href)),
                    "vod_name": display_name,
                    "vod_pic": clean_pic,
                    "vod_remarks": remarks_text,
                    "vod_tag": "folder",
                    "style": {"type": "oval", "ratio": 1.0}
                })
            return vod_list

        if mode in ("genres", "makers"):
            target_key = "genres" if mode == "genres" else "makers"
            cell_pattern = r'(<div>\s*<a[^>]+href=["\'][^"\']*/' + target_key + r'/[^"\']+["\'][^>]*>[\s\S]*?</div>)'
            cells = re.findall(cell_pattern, body)

            for idx, cell in enumerate(cells):
                href_m = re.search(r'href=["\']([^"\']*/' + target_key + r'/[^"\']+)["\']', cell)
                if not href_m:
                    continue
                clean_href = href_m.group(1).strip()
                if clean_href in seen_ids or clean_href.endswith(("/" + target_key, "/" + target_key + "/")):
                    continue
                seen_ids.add(clean_href)

                title_m = re.search(r'<a[^>]+class=["\'][^"\']*text-nord13[^"\']*["\'][^>]*>([\s\S]*?)</a>', cell)
                if not title_m:
                    title_m = re.search(r'<a[^>]+href=["\'][^"\']*/' + target_key + r'/[^"\']+["\'][^>]*>([\s\S]*?)</a>', cell)
                raw_title = title_m.group(1).strip() if title_m else ""
                title = html_lib.unescape(re.sub(r'<[^>]+>', '', raw_title)).strip()

                if not title:
                    continue

                count_m = re.search(r'(\d+)\s*(?:条影片|條影片|部影片|部)', cell)
                remarks = ("%s部" % count_m.group(1)) if count_m else ""

                first_char = title[0].strip().upper()
                bg_color, fg_color = self.color_palette[idx % len(self.color_palette)]
                card_pic = self._maybe_seg(
                    "https://dummyimage.com/640x360/%s/%s.png?text=%s" % (
                        bg_color, fg_color, quote(first_char)))

                vod_list.append({
                    "vod_id": "folder@" + (clean_href if clean_href.startswith("http") else urllib.parse.urljoin(self.baseHost, clean_href)),
                    "vod_name": title,
                    "vod_pic": card_pic,
                    "vod_remarks": remarks,
                    "vod_tag": "folder",
                    "style": {"type": "rect", "ratio": 1.78}
                })
            return vod_list

        card_chunks = []
        if 'class="relative group' in body:
            card_chunks = body.split('class="relative group')[1:]
        elif 'class="thumbnail' in body:
            card_chunks = body.split('class="thumbnail')[1:]
        else:
            card_chunks = re.findall(r'(<a[^>]+href=["\'][^"\']*(?:missav\.[^"\']+|/[^"\']+)["\'][^>]*>[\s\S]*?</a>)', body)

        banned_slugs = {
            "chinese-subtitle", "new", "release", "uncensored-leak", "today-hot",
            "weekly-hot", "monthly-hot", "genres", "actresses", "makers", "series", "tags",
            "vip", "saved", "playlists", "history", "login", "register", "siro", "luxu", "gana",
            "klive", "clive",
            # 页脚/工具页: 筛选空结果时回退正则易误抓
            "contact", "ads", "terms", "upload", "articles", "about", "privacy",
            "dmca", "disclaimer", "cookie", "sitemap", "search", "faq", "help",
            "password", "forget", "profile", "settings",
        }

        for ch in card_chunks:
            href_m = re.search(r'href=["\']([^"\']*/(?:cn|dm\d+/cn)/([A-Za-z0-9_-]+))["\']', ch)
            if not href_m:
                continue
            full_href, dvd_id = href_m.groups()
            dvd_low = dvd_id.lower()

            if dvd_low in banned_slugs or dvd_low in seen_ids or len(dvd_id) < 3:
                continue
            # 影片编号几乎必含数字; 页脚链接 (contact/ads/terms/...) 无数字
            if not any(c.isdigit() for c in dvd_id):
                continue
            seen_ids.add(dvd_low)

            title = ""
            name_div_m = re.search(r'<div[^>]*class=["\'][^"\']*(?:title|my-2|font-semibold)[^"\']*["\'][^>]*>([\s\S]*?)</div>', ch)
            if name_div_m:
                cand_title = re.sub(r'<[^>]+>', '', name_div_m.group(1)).strip()
                if cand_title and cand_title.lower() != dvd_low and len(cand_title) >= len(dvd_id):
                    title = cand_title

            if not title:
                alt_m = re.search(r'alt=["\']([^"\']+)["\']', ch)
                if alt_m:
                    cand_alt = alt_m.group(1).strip()
                    if cand_alt and cand_alt.lower() != dvd_low and len(cand_alt) >= len(dvd_id):
                        title = cand_alt

            if not title:
                txt_cands = re.findall(r'>([^<]{4,120})<', ch)
                for tc in txt_cands:
                    t_str = tc.strip()
                    if t_str and t_str.lower() != dvd_low and len(t_str) > len(dvd_id):
                        if not any(k in t_str for k in ("item.", "HD", "FHD", "4K", ":", "条影片")):
                            title = t_str
                            break

            if not title:
                title = dvd_id.upper()

            title = html_lib.unescape(title)

            pic_m = re.search(r'(?:data-src|data-original|src)=["\']([^"\']+\.(?:jpg|jpeg|png|webp)[^"\']*)["\']', ch, re.I)
            raw_pic = ""
            if pic_m and "item.dvd_id" not in pic_m.group(1):
                raw_pic = pic_m.group(1).strip()

            clean_pic = self._clean_pic_url(raw_pic, dvd_id)

            dur_m = re.search(r'(\d{1,2}:\d{2}(?::\d{2})?)', ch)
            dur = dur_m.group(1) if dur_m else ""

            pack_id = "%s@@%s" % (dvd_id, full_href)

            vod_list.append({
                "vod_id": pack_id,
                "vod_name": title,
                "vod_pic": clean_pic,
                "vod_remarks": dur,
                "style": {"type": "rect", "ratio": 1.78}
            })

        return vod_list

    def categoryContent(self, tid, pg, filter, extend):
        slug = str(tid).strip()
        page = int(pg) if str(pg).isdigit() else 1
        if slug == "play_diag":
            n = len(_diag_lines())
            return {"page": 1, "pagecount": 1, "limit": 1, "total": 1,
                    "list": [{"vod_id": "diag:show", "vod_name": "播放诊断 · 点击查看",
                              "vod_pic": "", "vod_remarks": "%d 条记录" % n}]}

        if slug.startswith("folder@"):
            target_url = slug.replace("folder@", "")
            parse_mode = "video"
        else:
            route_path = self.categoryRoutes.get(slug, self.categoryRoutes["chinese_subtitle"])
            target_url = "%s%s" % (self.primaryHost, route_path)
            if slug == "actresses":
                parse_mode = "actress"
            elif slug == "actresses_ranking":
                parse_mode = "actress_ranking"
            elif slug in ("genres", "makers"):
                parse_mode = slug
            else:
                parse_mode = "video"

        query_parts = []
        if page > 1:
            query_parts.append("page=%d" % page)

        if isinstance(extend, dict):
            if parse_mode == "actress":
                for param_k, allowed in (
                    ("height", _ACTRESS_HEIGHTS),
                    ("cup", _ACTRESS_CUPS),
                    ("age", _ACTRESS_AGES),
                    ("debut", _ACTRESS_DEBUTS),
                ):
                    val = extend.get(param_k)
                    # 非法值按 all 忽略, 与 age/height 站点行为差异解耦
                    if val and val != "all" and val in allowed:
                        query_parts.append("%s=%s" % (param_k, quote(val)))

                sort_val = extend.get("sort")
                if sort_val and sort_val != "default" and sort_val in _ACTRESS_SORTS:
                    query_parts.append("sort=%s" % sort_val)

            elif parse_mode == "video":
                active_sort = extend.get("sort", "default")
                if active_sort and active_sort != "default" and active_sort in _VIDEO_SORTS:
                    query_parts.append("sort=%s" % active_sort)

                active_filters = extend.get("filters", "all")
                if active_filters and active_filters != "all" and active_filters in _VIDEO_FILTERS:
                    query_parts.append("filters=%s" % active_filters)

        if query_parts:
            sep = "&" if "?" in target_url else "?"
            target_url = "%s%s%s" % (target_url, sep, "&".join(query_parts))

        res = self._fetch(target_url)
        vod_list = self._parse_cards(res.get("text", ""), parse_mode)

        return {
            "page": page,
            "pagecount": (page + 1) if len(vod_list) >= 12 else page,
            "limit": len(vod_list),
            "total": 999,
            "list": vod_list
        }

    def _extract_surrit_uuid(self, html):
        if not html:
            return ""

        uuid_pat = r'([a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12})'

        def _clean(u, pos):
            ctx = html[max(0, pos - 40):min(len(html), pos + 80)].lower()
            if any(bad in ctx for bad in ("user_uuid", "sample", "preview", "recombee", "thumbnail")):
                return ""
            return u

        # 直连域名详情页: surrit.mrstcdn.store (含 JS 转义 \/ 与 packer 拼接)
        for pat in (
            r'surrit\.mrstcdn\.store(?:\\/|/)' + uuid_pat,
            r'surrit\\+\.mrstcdn\\+\.store(?:\\/|/)' + uuid_pat,
        ):
            m = re.search(pat, html, re.I)
            if m:
                u = _clean(m.group(1), m.start(1))
                if u:
                    return u

        # packer keys 含完整 uuid 分段时直接拼
        pk = re.search(r"\}\('([\s\S]*?)',\s*16,\s*16,\s*'([^']+)'\.split\('\|'\)", html)
        if pk and "mrstcdn" in pk.group(2):
            keys = pk.group(2).split("|")
            joined = "|".join(keys)
            # 顺序: 0c1dcef7|e14b|4176|aacb|6a0a57dacff5 形态
            m = re.search(
                r'([a-f0-9]{8})\|([a-f0-9]{4})\|([a-f0-9]{4})\|([a-f0-9]{4})\|([a-f0-9]{12})',
                joined, re.I
            )
            if m:
                u = "%s-%s-%s-%s-%s" % m.groups()
                if "sample" not in pk.group(1).lower():
                    return u

        hls_match = re.search(
            r'hls\.loadSource\(["\']https?://[^/]+/' + uuid_pat + r'/playlist\.m3u8["\']\)', html)
        if hls_match:
            u = _clean(hls_match.group(1), hls_match.start(1))
            if u:
                return u

        urls_block = re.search(r'urls:\s*\[\s*["\']([^"\']+)["\']', html)
        if urls_block:
            target_link = urls_block.group(1)
            if "sample" not in target_link and "preview" not in target_link:
                u_m = re.search(uuid_pat, target_link)
                if u_m:
                    return u_m.group(1)

        scripts = re.findall(r'<script[^>]*>([\s\S]*?)</script>', html)
        for sc in scripts:
            if any(k in sc for k in ("surrit.com", "sixyik.com", "mrstcdn.store")) and "sample" not in sc:
                uuids = re.findall(uuid_pat, sc)
                for u in uuids:
                    u_pos = sc.find(u)
                    surround = sc[max(0, u_pos - 40):min(len(sc), u_pos + 60)]
                    if not any(bad in surround for bad in ("user_uuid", "sample", "preview", "thumbnail", "recombee")):
                        return u

        cands = re.findall(
            r'https?://(?:surrit\.com|sixyik\.com|surrit\.mrstcdn\.store)/' + uuid_pat + r'/(?:playlist\.m3u8)?',
            html)
        for c in cands:
            c_pos = html.find(c)
            if "sample" not in html[max(0, c_pos - 30):min(len(html), c_pos + 60)]:
                return c

        return ""

    def detailContent(self, ids):
        raw_id = ids[0] if isinstance(ids, (list, tuple)) else str(ids)
        if str(raw_id) == "diag:show":
            text = "\n".join(_diag_lines()) or "暂无诊断记录, 请先播放一次代理正片"
            return {"list": [{"vod_id": "diag:show", "vod_name": "播放诊断", "vod_pic": "",
                              "vod_content": text, "vod_play_from": "", "vod_play_url": ""}]}

        # 短时详情缓存: 重复进入同一影片不再重新抓 200KB 页面
        now = _time.time()
        with _cache_lock:
            hit = _detail_cache.get(raw_id)
        if hit and now - hit[0] < DETAIL_CACHE_TTL:
            # 命中详情缓存也必须预热播放清单: 清单缓存 90s 可能已过期,
            # 否则再次进入详情/历史记录播放时, 代理正片首击冷启动两跳超播放器读超时
            try:
                _prewarm_detail_playlist(hit[1])
            except Exception:
                pass
            return hit[1]

        if "@@" in raw_id:
            vid, origin_href = raw_id.split("@@", 1)
        else:
            vid = raw_id.replace("vod@", "").strip("/")
            origin_href = "%s/dm247/cn/%s" % (self.primaryHost, vid)

        cand_urls = []
        if origin_href.startswith("http"):
            cand_urls.append(origin_href)
        seen_u = set(cand_urls)
        for h in self._host_candidates():
            for path in ("/dm247/cn/%s" % vid, "/cn/%s" % vid):
                u = h + path
                if u not in seen_u:
                    seen_u.add(u)
                    cand_urls.append(u)

        html = ""
        for u in cand_urls:
            res = self._fetch(u)
            if res.get("code") == 200 and len(res.get("text", "")) > 3000:
                html = res.get("text", "")
                # 记录实际打开的站点, 供播放头 Referer 使用
                try:
                    final = res.get("final_url") or u
                    fh = urllib.parse.urlparse(final)
                    if fh.netloc:
                        self._switch_host("%s://%s" % (fh.scheme or "https", fh.netloc))
                except Exception:
                    pass
                break

        title_m = re.search(r'<title>(.*?)</title>', html, re.I)
        vod_name = vid.upper()
        if title_m:
            t_raw = title_m.group(1).split(" | ")[0].split(" - ")[0].strip()
            if t_raw:
                vod_name = t_raw

        # 演员: 站内女优链接优先, 回退 og:video:actor (与原网页一致, 不带品牌后缀)
        actress_matches = re.findall(r'<a[^>]+href=["\'][^"\']*/actresses/[^"\']+["\'][^>]*>([\s\S]*?)</a>', html)
        clean_actresses = []
        for a in actress_matches:
            name = re.sub(r'<[^>]+>', '', a).strip()
            if name and not any(k in name for k in ("排行", "Ranking", "一览", "SEP", "OCT", "NOV", "202")):
                if name not in clean_actresses:
                    clean_actresses.append(name)
        if not clean_actresses:
            for m in re.finditer(r'<meta[^>]+property=["\']og:video:actor["\'][^>]+content=["\']([^"\']+)["\']', html, re.I):
                name = html_lib.unescape(m.group(1)).strip()
                if name and name not in clean_actresses:
                    clean_actresses.append(name)
        actor_text = ", ".join(clean_actresses)

        # 导演: 原页 导演: 链接优先, 回退 og:video:director
        director_text = ""
        dm = re.search(r'<span>\s*导演\s*[:：]\s*</span>\s*<a[^>]*>([\s\S]*?)</a>', html)
        if dm:
            director_text = html_lib.unescape(re.sub(r'<[^>]+>', '', dm.group(1))).strip()
        if not director_text:
            dm = re.search(r'<meta[^>]+property=["\']og:video:director["\'][^>]+content=["\']([^"\']+)["\']', html, re.I)
            if dm:
                director_text = html_lib.unescape(dm.group(1)).strip()

        # 简介: 原页 meta description (无交流群前缀、无品牌文案)
        desc_m = re.search(r'<meta[^>]+name=["\']description["\'][^>]+content=["\']([^"\']*)["\']', html)
        if not desc_m:
            desc_m = re.search(r'<meta[^>]+property=["\']og:description["\'][^>]+content=["\']([^"\']*)["\']', html, re.I)
        desc = html_lib.unescape(desc_m.group(1)).strip() if desc_m else ""
        escaped_desc = desc.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

        # info 区其余字段: 发行日期/番号/类型/发行商/系列/标签, 与网页端对齐
        # 每行结构: <div class="text-secondary"><span>字段:</span> ... </div>
        def _info_values(label):
            m = re.search(r'<span>\s*%s\s*[:：]\s*</span>([\s\S]*?)</div>' % label, html)
            if not m:
                return []
            seg = m.group(1)
            vals = []
            for a in re.findall(r'<a[^>]*>([\s\S]*?)</a>', seg):
                t = html_lib.unescape(re.sub(r'<[^>]+>', '', a)).strip()
                if t and t not in vals:
                    vals.append(t)
            if not vals:
                # 发行日期在 <time>, 番号在 <span class="font-medium">, 均为纯文本
                t = html_lib.unescape(re.sub(r'<[^>]+>', '', seg)).strip()
                if t:
                    vals.append(t)
            return vals

        release_date = (_info_values("发行日期") or [""])[0]
        code_text = (_info_values("番号") or [""])[0] or vid.upper()
        genres = _info_values("类型")
        makers = _info_values("发行商")
        series = _info_values("系列")
        labels = _info_values("标[签籤]")  # 页面标签行为繁体「标籤」, 兼容简体

        # 元信息走标准字段展示: 发行日期→vod_year/vod_pubdate, 类型→vod_class,
        # 番号/发行商/系列/标签→vod_remarks; vod_content 只保留简介正文,
        # 多行元信息塞进简介会把客户端简介区顶成只显示首行「番号:xxx」
        remarks_parts = []
        for t in [code_text] + makers + series + labels:
            if t and t not in remarks_parts:
                remarks_parts.append(t)
        vod_remarks = " · ".join(remarks_parts)

        surrit_uuid = self._extract_surrit_uuid(html)

        play_froms = []
        play_urls = []

        if surrit_uuid:
            # 详情页真实 CDN 为 c-surrit; 主列表自动选清晰度, 备用固定通用 720p。
            # 代理线与直连线共用对应 URL, 区分只在 playerContent 的 flag 分支。
            real_m3u8 = "https://c-surrit.mrstcdn.store/%s/playlist.m3u8" % surrit_uuid
            backup_m3u8 = "https://c-surrit.mrstcdn.store/%s/720p/video.m3u8" % surrit_uuid
            real_play = _resolve_media_playlist(real_m3u8)
            # 播放地址直接写本机反代 URL (用户已批准): 诊断证实电视 OK 影视「自动播放
            # 首源」不调用 playerContent, 直接用 vod_play_url 原始地址直连 CDN 致首击失败
            # (手动切源才调 playerContent 转代理故备用能播)。写成反代地址后, 调不调
            # playerContent 都走 7144 代理; 反代未起时回退 CDN 原始地址由 playerContent
            # 兜底转代理; playerContent 对本机反代地址原样返回, 不二次包装
            try:
                _rp = _ensure_revproxy(self)
                _local = "127.0.0.1:%d" % _rp if _rp else None
            except Exception:
                _local = None

            def _proxied(cdn):
                return ("http://%s/pl?u=%s" % (_local, quote(cdn, safe=""))) if _local else cdn

            play_froms.append("代理正片")
            play_urls.append("超清原画正片$%s" % _proxied(real_play))
            play_froms.append("正片专线")
            play_urls.append("超清原画正片$%s" % real_play)
            play_froms.append("代理备用")
            play_urls.append("原画备线$%s" % _proxied(backup_m3u8))
            play_froms.append("备用线路")
            play_urls.append("原画备线$%s" % backup_m3u8)

            # 后台预热播放清单: 提前解析 master→1080p 并缓存, 首次点击播放 /pl 秒回,
            # 避免冷启动两跳加载超过播放器 ~8s 读超时导致「正片首击失败、备用可播」。
            # 预热仍全程走 7144, 不直连; 失败静默, 不影响详情页返回。
            try:
                _pl_prewarm_async(real_play)
                _pl_prewarm_async(backup_m3u8)
            except Exception:
                pass

        pic = "https://d-surrit.mrstcdn.store/%s/cover-n.jpg" % vid

        result = {
            "list": [{
                "vod_id": raw_id,
                "vod_name": html_lib.unescape(vod_name),
                "vod_pic": self._maybe_seg(pic),
                "vod_actor": actor_text,
                "vod_director": director_text,
                "vod_year": release_date,
                "vod_pubdate": release_date,
                "vod_class": ", ".join(genres),
                "type_name": genres[0] if genres else "",
                "vod_remarks": vod_remarks,
                "vod_content": escaped_desc,
                "vod_play_from": "$$$".join(play_froms) if play_froms else "正片专线",
                "vod_play_url": "$$$".join(play_urls) if play_urls else ("超清原画正片$" + cand_urls[0])
            }]
        }
        # 仅在成功抓到页面时缓存, 失败结果不入缓存
        if html:
            with _cache_lock:
                _cache_put_locked(_detail_cache, raw_id, (now, result))
        return result

    def playerContent(self, flag, id, vipFlags):
        url = str(id).strip()
        base = self.baseHost or self.primaryHost or self.PROXY_HOST
        header = {
            "User-Agent": self._ua,
            "Referer": base + "/",
            "Origin": base,
            "Accept": "*/*",
            "Connection": "keep-alive"
        }
        flag_s = str(flag or "").strip()
        _diag("pc入", "%s id=...%s" % (flag_s, str(id)[-28:]))
        # 代理存活: 播放地址改走本机反代 (playlist 用 /pl, 其它用 /seg), 设备不直连 CDN
        # 不查白名单 (回环反代放行任意 http(s)); 反代起失败则不回退直连 —— 会漏真实 IP
        def _via_revproxy(u):
            port = _ensure_revproxy(self)
            if not port:
                _log("反代启动失败, 返回空地址以隐藏真实 IP: %s" % u)
                return ""
            local = "127.0.0.1:%d" % port
            if ".m3u8" in u.lower():
                # playerContent 绝不做同步网络解析 (会阻塞 OK 影视调用, 慢网络首击被掐);
                # 与 v1.0.29 一致: 仅后台预热提前抓清单, /pl 命中缓存秒回
                _pl_prewarm_async(u)
                return "http://%s/pl?u=%s" % (local, quote(u, safe=""))
            return _seg_proxy_url(u, local)

        if url.startswith(("http://127.0.0.1", "http://localhost")):
            # 已是本机反代地址 (detailContent 直接写入 vod_play_url): 原样返回不二次包装,
            # 保证 OK 影视自动播放(不调 playerContent)与手动切源(调 playerContent)都走代理
            pass
        elif flag_s in ("代理正片", "代理备用"):
            # 显式代理线: 清 dead 允许重试; 代理仍不可用则失败, 绝不自动直连
            if getattr(self, "_proxy_ok", False):
                self._proxy_dead = False
                self._prefer_direct = False
            if not self._proxy_alive():
                url = ""
            elif url.startswith(("http://", "https://")):
                url = _via_revproxy(url)
            else:
                url = ""
        elif flag_s in ("正片专线", "备用线路"):
            # 直连线: 用户手动选择时返回 CDN 原始地址直连。代理线首击问题已由
            # vod_play_url 写反代地址 (v1.0.41) 解决, 与直连线无关; 恢复手动直连选项,
            # 避免代理失效时连备用直连也没有 (v1.0.40 误改直连线走代理, 予以回退)
            pass
        elif self._proxy_alive() and url.startswith(("http://", "https://")):
            url = _via_revproxy(url)
        else:
            url = ""
        _diag("player", "%s %s" % (flag_s, "master" if "playlist.m3u8" in url else ("media" if ".m3u8" in url else (url[:24] or "空"))))
        return {
            "parse": 0,
            "jx": 0,
            "url": url,
            "header": header
        }

    def searchContent(self, key, quick, pg="1"):
        page = int(pg) if str(pg).isdigit() else 1
        search_url = "%s/search/%s" % (self.primaryHost + "/dm247/cn", quote(key))
        if page > 1:
            search_url = "%s?page=%d" % (search_url, page)

        res = self._fetch(search_url)
        vod_list = self._parse_cards(res.get("text", ""), "video")

        return {
            "page": page,
            "pagecount": (page + 1) if len(vod_list) >= 12 else page,
            "limit": len(vod_list),
            "total": 999,
            "list": vod_list
        }

    def action(self, action):
        return {"msg": "ok"}

    def liveContent(self):
        return ""

    def localProxy(self, params):
        """TVBox 内置本地代理入口: m3u8 重写分片 + 分片/KEY 经代理取流。"""
        if not isinstance(params, dict):
            return [400, "text/plain; charset=utf-8", "bad params"]
        typ = str(params.get("type") or "").lower()
        target = str(params.get("url") or params.get("u") or "").strip()
        if not target or not target.startswith(("http://", "https://")):
            return [400, "text/plain; charset=utf-8", "bad url"]
        if not self._proxy_alive():
            return [502, "text/plain; charset=utf-8", "proxy unavailable"]
        if not _revproxy_host_ok(target, True):
            return [403, "text/plain; charset=utf-8", "host not allowed"]
        sp = self
        # 把线程本地指到当前实例, 让 fetch_abs_playlist/_site_ref_origin 用同一 opener/代理状态
        try:
            _spider_local.spider = self
        except Exception:
            pass
        ref, origin = _site_ref_origin()
        headers = {
            "User-Agent": sp._ua,
            "Referer": ref,
            "Origin": origin,
            "Accept": "*/*",
            "Connection": "keep-alive",
        }
        if typ in ("m3u8", "pl"):
            try:
                # 优先命中详情页预热缓存 (秒回); 仍全程走 7144, 失败不直连。
                # master 同样先解析 variant (与 playerContent 一致), 避免 localProxy
                # 成为仅剩的两跳路径: 正片 master 两跳超时、备用单跳能播的差异即来源于此
                port = _ensure_revproxy(sp) if sp._proxy_alive() else None
                local = "127.0.0.1:%d" % port if port else None
                body, _ = _pl_fetch_cached(_cached_variant(target) or target, local)
                return [200, "application/vnd.apple.mpegurl", body]
            except Exception:
                if sp._proxy_alive():
                    return [502, "text/plain; charset=utf-8", "playlist fetch failed via proxy"]
                return [502, "text/plain; charset=utf-8", "playlist fetch failed"]
        # media / 其它二进制: 经当前 opener (代理存活则走代理) 拉取后原样返回
        try:
            opener = sp._opener_for(target)
            req = urllib.request.Request(target, headers=headers)
            to = PROXY_HOP_TIMEOUT if sp._proxy_alive() else SRV_TIMEOUT
            with opener.open(req, timeout=to) as r:
                data = r.read()
                ctype = r.headers.get("Content-Type", "application/octet-stream")
            return [200, ctype, data]
        except Exception as e:
            reason = getattr(e, "reason", e)
            if sp._proxy_alive() and _conn_layer_fail(reason):
                sp._mark_proxy_dead()
            return [502, "text/plain; charset=utf-8", "media fetch failed via proxy"]

    def destroy(self):
        self.options = {}

# ================================================================ 服务器模式 (ysp-live 式)
#   python3 MissAV.py [port]            # 默认 19530, 起 HTTP 服务
#   python3 MissAV.py --static -o missav.m3u [--pages 5]
#
#   /all.m3u              聚合订阅: 第 1 块 (1--pages 页), 条目 -> 本机 /v/<id>.m3u8
#   /all-2.m3u            第 2 块 (6-10 页); 也支持 ?chunk=2 (参数优先)
#   /cat/<type_id>.m3u    单个分类, 同样支持 -N / ?chunk=
#   /v/<id>.m3u8          实时解析详情页拿 surrit m3u8, 服务端跟 variant 并转绝对地址
#   /health               健康检查
#
# 说明: Spider 类原封不动, TVBox 照常用; 直接运行时才起服务。

import time as _time
import threading as _threading
import argparse as _argparse
from http.server import BaseHTTPRequestHandler, HTTPServer
from socketserver import ThreadingMixIn
try:
    from http.server import ThreadingHTTPServer
except ImportError:  # Python 3.6 (ThreadingHTTPServer 3.7 才加入)
    class ThreadingHTTPServer(ThreadingMixIn, HTTPServer):
        daemon_threads = True

from urllib.parse import urljoin as _urljoin

SRV_PAGES = 5        # 每块抓几页 (--pages), /all.m3u 用
SRV_CAT_PAGES = 5    # /cat/ 单分类默认页数 (与预热对齐, 可用 ?pages=N 覆盖)
SRV_CACHE_MINS = 30  # 分类列表缓存分钟数
SRV_TIMEOUT = 15     # m3u8 下发超时秒数
PROXY_HOP_TIMEOUT = 8  # 固定代理首跳短超时: 失败不自动直连, 避免播放器长时间等待
                       # 8s: 适配 ExoPlayer/OK影视 ~8s 的 /pl 读超时, 冷链路也尽量一次成功
SRV_VID_CACHE_SECS = 120  # 解析出的播放地址缓存秒数
SRV_CACHE_MAX = 512  # _cat_cache/_vid_cache 最大条数, 超出按最旧淘汰
_PL_CACHE_TTL = 90  # 播放清单 (解析+改写后) 缓存秒数; 详情页预热后首次播放秒开

# 纯文件夹导航分类: /all.m3u 与预热跳过 (无直接可播放条目, 抓了也是 0 条)
M3U_SKIP = frozenset(("actresses", "actresses_ranking", "genres", "makers"))

# 合法筛选值 (与网页 option 对齐); 非法值在 categoryContent 中按 all 忽略
_VIDEO_SORTS = frozenset((
    "default", "released_at", "published_at", "saved",
    "today_views", "weekly_views", "monthly_views", "views",
))
_VIDEO_FILTERS = frozenset(("all", "individual", "multiple", "chinese-subtitle"))
_ACTRESS_SORTS = frozenset(("default", "videos", "debut"))
_ACTRESS_HEIGHTS = frozenset(
    ["all"] + ["%d-%d" % (a, a + 4) for a in range(131, 191, 5)]
)  # 131-135 .. 186-190
_ACTRESS_CUPS = frozenset(["all"] + list("ABCDEFGHIJKLMNOPQ"))
_ACTRESS_AGES = frozenset((
    "all", "0-20", "20-30", "30-40", "40-50", "50-60", "60-99",
))
_ACTRESS_DEBUTS = frozenset(["all"] + [str(y) for y in range(2000, 2027)])

# 播放请求头: 写入 M3U 条目属性, 供支持该写法的播放器在直连 CDN 分片时携带
# (surrit CDN 验 Referer/Origin/UA; 服务端抓取 m3u8 时同样携带这些头)
# 默认值仅作兜底; 运行时用 _site_ref_origin() 跟随当前活动域名 (fans/media/ws)。
M3U_REFERER = "https://missav.fans/"
M3U_ORIGIN = "https://missav.fans"

_spider_local = _threading.local()  # 每线程独立 Spider, 避免共享 opener/cookiejar 竞态
_cat_cache = {}   # (tid, chunk) -> (ts, [(vod_id, vod_name, vod_pic)])
_cat_inflight = {}  # key -> threading.Event: 同一分类只抓一次, 预热与请求共享结果
_vid_cache = {}   # raw_id -> (ts, play_url)
_detail_cache = {}  # raw_id -> (ts, detailContent 结果); 重复进入详情页秒开
DETAIL_CACHE_TTL = 300
_cache_lock = _threading.Lock()
# 播放清单缓存: target_url -> (ts, 改写后的 m3u8 文本)
# 详情页提前解析 master→1080p 并缓存, 首次播放 /pl 秒回, 避免冷启动 2 跳超过播放器读超时
_PL_CACHE = {}
_PL_INFLIGHT = {}      # target_url -> threading.Event: 在途预热单飞, 避免重复抓取
_PL_LOCK = _threading.Lock()
_COVER_HOST_FAIL = {}  # 图片 host -> 最近失败时间; 5 分钟后允许重试原图
_COVER_HOST_RETRY_SECS = 300
_COVER_HOST_LOCK = _threading.Lock()
# 主站域名经 7144 403/超时后的冷却秒数: 冷却期内 _fetch 跳过该域名, 避免每次进页面
# 重复白等 20+ 秒 (实测 missav.ws 403 一次让筛选页首测 26s); 全部域名冷却时自动放开
_HOST_COOLDOWN_SECS = 90

# 封面图内存缓存: 仅缓存图片, 有总量/条数上限, 超出按最早写入淘汰; 不缓存视频分片
_COVER_CACHE = {}          # 图片绝对地址 -> (写入时间, Content-Type, 字节)
_COVER_CACHE_LOCK = _threading.Lock()
COVER_CACHE_MAX_ITEMS = 400
COVER_CACHE_MAX_BYTES = 24 * 1024 * 1024
COVER_CACHE_ITEM_MAX = 2 * 1024 * 1024
COVER_CACHE_TTL = 1800


def _log(msg):
    print(msg, flush=True)


def get_spider():
    """线程本地 Spider: 网络句柄不跨线程共享; 列表/播放缓存仍是全局+锁。"""
    sp = getattr(_spider_local, "spider", None)
    if sp is None:
        sp = Spider()
        sp.init("")
        _spider_local.spider = sp
    return sp


def _cache_put_locked(cache, key, item):
    """写入缓存并限制最大条数 (调用方需已持有 _cache_lock)。item=(ts, value)。"""
    cache[key] = item
    if len(cache) > SRV_CACHE_MAX:
        # 按时间戳淘汰最旧, 且不淘汰刚写入的 key
        drop_n = len(cache) - SRV_CACHE_MAX
        for k in sorted(cache.keys(), key=lambda k: cache[k][0]):
            if k == key:
                continue
            del cache[k]
            drop_n -= 1
            if drop_n <= 0:
                break


def srv_cats():
    return get_spider().homeContent(False).get("class", [])


def _m3u_title(name):
    return re.sub(r"\s+", " ", str(name or "")).strip().replace(",", "，")


def _site_ref_origin():
    """当前活动站点的 Referer / Origin, 播放头与 M3U 属性共用。"""
    sp = get_spider()
    base = sp.baseHost or sp.primaryHost or M3U_ORIGIN
    if not base.startswith("http"):
        base = "https://" + base
    return base.rstrip("/") + "/", base.rstrip("/")


def _m3u_header_attrs():
    sp = get_spider()
    ref, origin = _site_ref_origin()
    return ('http-user-agent="%s" http-referer="%s" http-header="Origin=%s"'
            % (sp._ua, ref, origin))


def cached_category(tid, chunk=1, pages=None):
    pages = SRV_PAGES if pages is None else pages
    chunk = max(1, int(chunk))
    start = (chunk - 1) * pages + 1   # 第 chunk 块: start..end 页, 块之间不重叠
    end = chunk * pages
    now = _time.time()
    key = (tid, chunk, pages)
    with _cache_lock:
        hit = _cat_cache.get(key)
        if hit and now - hit[0] < SRV_CACHE_MINS * 60:
            return hit[1]
        ev = _cat_inflight.get(key)
        owner = ev is None
        if owner:
            ev = _threading.Event()
            _cat_inflight[key] = ev
    if not owner:
        # 预热/并发请求已在抓同一分类: 等它完成, 不再重复抓
        ev.wait(timeout=90)
        with _cache_lock:
            hit = _cat_cache.get(key)
        return hit[1] if hit else []

    videos = []
    try:
        sp = get_spider()
        _log("[%s] 开始抓取 chunk%d (%d页)..." % (tid, chunk, pages))
        for pg in range(start, end + 1):
            try:
                data = sp.categoryContent(tid, pg, {}, {})
            except Exception as e:
                _log("  [%s] 第%d页 列表抓取失败: %s" % (tid, pg, e))
                break
            vids = data.get("list", []) if isinstance(data, dict) else []
            if not vids:
                break
            for v in vids:
                vid = str(v.get("vod_id", "") or "")
                if not vid or vid.startswith("folder@"):
                    continue  # 女优/类型/发行商等文件夹条目不可直接播放, 跳过
                videos.append((vid, v.get("vod_name", ""), v.get("vod_pic", "")))
        _log("[%s] 抓取完成, 共 %d 条" % (tid, len(videos)))
        with _cache_lock:
            _cache_put_locked(_cat_cache, key, (now, videos))
        return videos
    finally:
        with _cache_lock:
            _cat_inflight.pop(key, None)
        ev.set()


def cached_category_ready(tid, chunk=1, pages=None):
    """只读已缓存分类, 不触发抓取; 供 /all.m3u 冷启动快速返回。"""
    pages = SRV_PAGES if pages is None else pages
    chunk = max(1, int(chunk))
    key = (tid, chunk, pages)
    now = _time.time()
    with _cache_lock:
        hit = _cat_cache.get(key)
        if hit and now - hit[0] < SRV_CACHE_MINS * 60:
            return hit[1]
    return None


def resolve_play_url(raw_id):
    """详情页 -> 可播放地址。拿不到(或不是媒体地址)返回 ''。"""
    sp = get_spider()
    now = _time.time()
    with _cache_lock:
        hit = _vid_cache.get(raw_id)
        if hit and now - hit[0] < SRV_VID_CACHE_SECS:
            return hit[1]
    url = ""
    try:
        d = sp.detailContent(raw_id)
        lst = d.get("list", []) if isinstance(d, dict) else []
        if lst:
            play = str(lst[0].get("vod_play_url", "") or "")
            # 可能是 多线路name$url$$$name$url; 只取第一条线路的地址
            first = play.split("$$$", 1)[0]
            url = (first.split("$", 1)[1] if "$" in first else first).strip()
            if not sp.isVideoFormat(url):
                url = ""
    except Exception:
        url = ""
    if url:
        # 只缓存成功结果; 失败不缓存, 避免瞬时网络错误导致后续 2 分钟持续 503/黑屏
        with _cache_lock:
            _cache_put_locked(_vid_cache, raw_id, (now, url))
    return url


def _parse_hls_attr_list(raw):
    """解析 HLS #EXT-X-STREAM-INF / #EXT-X-I-FRAME-STREAM-INF 属性。"""
    attrs = {}
    for m in re.finditer(r'([A-Z0-9-]+)=((?:"[^"]*")|(?:[^,]*))', raw or ''):
        key = m.group(1)
        value = m.group(2).strip()
        if value.startswith('"') and value.endswith('"'):
            value = value[1:-1]
        attrs[key] = value
    return attrs


def _hls_variant_score(attrs):
    """清晰度选择规则：优先 1080P；若无 1080P，则优先最高分辨率，再以最高码率决胜。"""
    resolution = str(attrs.get('RESOLUTION', '') or '')
    width = height = 0
    m = re.match(r'^(\d+)x(\d+)$', resolution)
    if m:
        width, height = int(m.group(1)), int(m.group(2))

    try:
        bandwidth = int(float(str(attrs.get('BANDWIDTH', '0')).strip() or 0))
    except Exception:
        bandwidth = 0
    try:
        average_bandwidth = int(float(str(attrs.get('AVERAGE-BANDWIDTH', '0')).strip() or 0))
    except Exception:
        average_bandwidth = 0

    # 1080P（高度在 1000~1199）优先；同为 1080P 时选择最高码率。
    is_1080 = 1 if 1000 <= height < 1200 else 0
    pixels = width * height
    effective_bw = max(bandwidth, average_bandwidth)

    # 规则：
    # 1. 有 1080P 时优先 1080P；
    # 2. 没有 1080P 时选择最高分辨率；
    # 3. 同分辨率下选择最高码率。
    return (is_1080, pixels, effective_bw, height, width)


def _select_hls_variant(text, final_url):
    """从 Master M3U8 中选择最佳视频 Variant，并返回绝对 URL。"""
    lines = text.splitlines()
    variants = []

    for i, line in enumerate(lines):
        stripped = line.strip()
        if not stripped.upper().startswith('#EXT-X-STREAM-INF:'):
            continue

        attrs = _parse_hls_attr_list(stripped.split(':', 1)[1])
        uri = ''

        # EXT-X-STREAM-INF 的 URI 按 HLS 规范通常位于下一条非注释行。
        for j in range(i + 1, len(lines)):
            candidate = lines[j].strip()
            if not candidate:
                continue
            if candidate.startswith('#'):
                continue
            uri = candidate
            break

        if not uri:
            continue

        variants.append({
            'attrs': attrs,
            'url': _urljoin(final_url, uri),
        })

    if not variants:
        return None

    variants.sort(key=lambda x: _hls_variant_score(x['attrs']), reverse=True)
    best = variants[0]
    attrs = best['attrs']
    resolution = attrs.get('RESOLUTION', 'unknown')
    bandwidth = attrs.get('BANDWIDTH') or attrs.get('AVERAGE-BANDWIDTH') or '0'
    _log('[HLS] 选择 Variant: %s, BANDWIDTH=%s, URL=%s' % (
        resolution, bandwidth, best['url']))
    return best['url']


def _rewrite_hls_media_playlist(text, final_url):
    """把 Media Playlist 中的分片、KEY、MAP、SESSION-KEY 等 URI 全部转成绝对地址。"""
    out = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            out.append(line)
            continue

        if stripped.startswith('#'):
            # HLS 标签中的 URI="..."，例如 EXT-X-KEY / EXT-X-MAP / EXT-X-MEDIA。
            line = re.sub(
                r'URI="([^"]+)"',
                lambda m: 'URI="%s"' % _urljoin(final_url, m.group(1)),
                line
            )
            out.append(line)
        else:
            out.append(_urljoin(final_url, stripped))
    return '\n'.join(out) + '\n'


def fetch_abs_playlist(url, depth=0):
    """
    抓远程 HLS M3U8，并兼容 APTV：

    1. 如果是 Master M3U8：优先选择 1080P；没有 1080P 时选择最高分辨率，
       同分辨率选择最高 BANDWIDTH / AVERAGE-BANDWIDTH。
    2. 如果是 Media Playlist：原样保留 HLS 标签，并把 TS/fMP4/KEY/MAP 等 URI
       转成绝对地址，避免 APTV 因相对路径导致黑屏或只有部分分片。
    3. 最多跟随 3 层 Variant，兼容某些 CDN 的多级 Master M3U8。
    """
    sp = get_spider()
    ref, origin = _site_ref_origin()
    req = urllib.request.Request(url, headers={
        'User-Agent': sp._ua,
        'Referer': ref,
        'Origin': origin,
        'Accept': 'application/vnd.apple.mpegurl,application/x-mpegURL,*/*',
        'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
        'Connection': 'keep-alive',
    })

    def _open_once(to):
        opener = sp._opener_for(url)
        with opener.open(req, timeout=to) as r:
            raw = r.read()
            enc = getattr(r, 'headers', {}).get('Content-Encoding', '')
            if raw.startswith(b'\x1f\x8b') or enc == 'gzip':
                try:
                    raw = gzip.decompress(raw)
                except Exception:
                    pass
            elif enc == 'deflate':
                try:
                    raw = zlib.decompress(raw)
                except Exception:
                    try:
                        raw = zlib.decompress(raw, -zlib.MAX_WBITS)
                    except Exception:
                        pass
            return raw.decode('utf-8', 'replace'), r.geturl()

    to_first = PROXY_HOP_TIMEOUT if sp._proxy_alive() else SRV_TIMEOUT
    try:
        text, final = _open_once(to_first)
    except Exception as e:
        # 冷启动/瞬时抖动: 同代理重试一次 (用完整超时), 绝不直连 (防止漏真实 IP)
        reason = getattr(e, "reason", e)
        if sp._proxy_alive() and _conn_layer_fail(reason):
            try:
                text, final = _open_once(SRV_TIMEOUT)
            except Exception as e2:
                reason2 = getattr(e2, "reason", e2)
                if sp._proxy_alive() and _conn_layer_fail(reason2):
                    sp._mark_proxy_dead()
                raise
        else:
            raise
    # 请求成功: 代理恢复存活, 清除之前的瞬时失败计数
    if sp._proxy_ok:
        sp._proxy_dead = False
        sp._proxy_fail = 0

    # Master Playlist：主动选择最佳清晰度。
    if depth < 3 and '#EXT-X-STREAM-INF' in text.upper():
        selected = _select_hls_variant(text, final)
        if selected:
            return fetch_abs_playlist(selected, depth + 1)

    # 已经是 Media Playlist：所有分片/KEY/MAP 地址绝对化。
    return _rewrite_hls_media_playlist(text, final)


def _v_url(host, vod_id):
    return "http://%s/v/%s.m3u8" % (host, quote(vod_id, safe=""))


def _seg_proxy_url(abs_url, local_host):
    """把 CDN 绝对地址改写为本机 /seg 反代 (代理存活时播放器不直连 CDN)。"""
    return "http://%s/seg?u=%s" % (local_host, quote(abs_url, safe=""))


def _rewrite_playlist_via_seg(text, local_host):
    """Media Playlist 中的分片/KEY/MAP 绝对地址 → 本机 /seg?u=..."""
    out = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            out.append(line)
            continue
        if stripped.startswith("#"):
            line = re.sub(
                r'URI="(https?://[^"]+)"',
                lambda m: 'URI="%s"' % _seg_proxy_url(m.group(1), local_host),
                line,
            )
            out.append(line)
        elif stripped.startswith("http://") or stripped.startswith("https://"):
            out.append(_seg_proxy_url(stripped, local_host))
        else:
            out.append(line)
    return "\n".join(out) + "\n"


# --- 本机反代 (TVBox 插件模式): 127.0.0.1 随机端口, 提供 /pl 与 /seg ---
_revproxy = {"httpd": None, "port": None, "lock": _threading.Lock(), "options": {}}


def _ensure_revproxy(spider=None):
    """确保本机反代在跑, 返回端口; 失败返回 None。仅绑 127.0.0.1。
    spider 非空时把其 options 存入反代, 供 handler 线程重建同配置实例。"""
    with _revproxy["lock"]:
        if spider is not None:
            try:
                if isinstance(spider.options, dict) and spider.options:
                    _revproxy["options"] = dict(spider.options)
            except Exception:
                pass
        if _revproxy["httpd"] is not None and _revproxy["port"]:
            return _revproxy["port"]
        try:
            httpd = None
            port = None
            for candidate in _REVPROXY_PORTS:
                try:
                    httpd = ThreadingHTTPServer(("127.0.0.1", candidate), _RevProxyHandler)
                    port = candidate
                    break
                except OSError:
                    httpd = None
            if httpd is None:
                httpd = ThreadingHTTPServer(("127.0.0.1", 0), _RevProxyHandler)
                port = httpd.server_address[1]
            t = _threading.Thread(target=httpd.serve_forever, daemon=True)
            t.start()
            _revproxy["httpd"] = httpd
            _revproxy["port"] = port
            _log("本机反代已启动: http://127.0.0.1:%d (/pl /seg)" % port)
            return port
        except Exception as e:
            _log("本机反代启动失败: %s" % e)
            return None


def _revproxy_spider():
    """反代 handler 线程用: 优先复用线程本地, 否则用存档 options 建实例。"""
    sp = getattr(_spider_local, "spider", None)
    if sp is None:
        sp = Spider()
        opts = {}
        try:
            opts = dict(_revproxy.get("options") or {})
        except Exception:
            opts = {}
        sp.init(opts)
        _spider_local.spider = sp
    return sp


def _pl_cache_get(target):
    now = _time.time()
    with _PL_LOCK:
        item = _PL_CACHE.get(target)
        if item and now - item[0] < _PL_CACHE_TTL:
            return item[1]
        return None


def _pl_fetch_cached(target, rewrite_host):
    """取「改写后的播放清单」: 命中缓存秒回; 在途预热则等其结果; 否则现抓并写缓存。
    全程仍走 7144 (fetch_abs_playlist / _rewrite), 失败抛异常由调用方转 502, 绝不直连。
    返回 (body, from_cache)。"""
    body = _pl_cache_get(target)
    if body is not None:
        return body, True
    ev = None
    owner = False
    with _PL_LOCK:
        ev = _PL_INFLIGHT.get(target)
        if ev is None:
            ev = _threading.Event()
            _PL_INFLIGHT[target] = ev
            owner = True
    if not owner:
        # 有预热在途: 等它完成 (不超过播放器读超时), 完成后优先命中缓存
        ev.wait(timeout=9.0)
        body = _pl_cache_get(target)
        if body is not None:
            return body, True
        # 预热失败或超时: 自行抓取
    try:
        body = fetch_abs_playlist(target)
        if rewrite_host:
            body = _rewrite_playlist_via_seg(body, rewrite_host)
            with _PL_LOCK:
                _PL_CACHE[target] = (_time.time(), body)
        return body, False
    finally:
        if owner:
            with _PL_LOCK:
                _PL_INFLIGHT.pop(target, None)
            ev.set()


# master→variant 映射缓存: 代理正片 playlist.m3u8 是 master, 若在 /pl 内把
# master 解析+variant 子清单两跳合并进一次播放器请求, 慢网络首击必超 8s 读超时
# (备用仅单跳故能播, 备用播后连接/缓存热了正片也能播)。提前解析成媒体清单地址,
# /pl 就只剩「媒体清单」单跳, 与备用同量级。映射不含 token, 可长缓存。
# 界面内播放诊断: 电视端取不到日志, 把 /pl /seg 关键指标存内存,
# 首页「播放诊断」分类直接以列表文字显示, 便于在电视上查看定位
_PLAY_DIAG = []
_PLAY_DIAG_LOCK = _threading.Lock()
# 诊断落盘: 电视端取不到 stdout, 插件重启后内存诊断即丢; 同时追加到文件供外部读取。
# 上限 256KB 超出滚动为 .1 (保留最近一份); init 传 {"diagLog": false} 关闭
_DIAG_LOG_PATH = os.path.join(os.path.expanduser("~"), ".missav_diag.log")
_DIAG_LOG_MAX = 256 * 1024
_DIAG_LOG_ON = True


def _diag_log_write(line):
    """落盘一行诊断; 任何失败静默, 绝不影响播放主流程。"""
    try:
        try:
            if os.path.getsize(_DIAG_LOG_PATH) > _DIAG_LOG_MAX:
                os.replace(_DIAG_LOG_PATH, _DIAG_LOG_PATH + ".1")
        except OSError:
            pass
        with open(_DIAG_LOG_PATH, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        pass


def _diag(tag, msg):
    try:
        line = "%s %s %s" % (_time.strftime("%H:%M:%S"), tag, msg)
        with _PLAY_DIAG_LOCK:
            _PLAY_DIAG.append(line)
            del _PLAY_DIAG[:-40]
        if _DIAG_LOG_ON:
            # 文件行带日期, 跨天不混淆 (内存行保持短时间戳, 电视上好读)
            _diag_log_write("%s %s" % (_time.strftime("%Y-%m-%d"), line))
    except Exception:
        pass


def _diag_lines():
    with _PLAY_DIAG_LOCK:
        return list(reversed(_PLAY_DIAG))


_MASTER_VARIANT = {}
_MASTER_VARIANT_TTL = 1800


def _fetch_m3u8_layer(url):
    """经 7144 拉一层 m3u8 文本 (不展开 variant), 返回 (text, final_url)。绝不直连。"""
    sp = get_spider()
    ref, origin = _site_ref_origin()
    req = urllib.request.Request(url, headers={
        "User-Agent": sp._ua, "Referer": ref, "Origin": origin,
        "Accept": "application/vnd.apple.mpegurl,application/x-mpegURL,*/*",
        "Connection": "keep-alive",
    })
    opener = sp._opener_for(url)
    to = PROXY_HOP_TIMEOUT if sp._proxy_alive() else SRV_TIMEOUT
    with opener.open(req, timeout=to) as r:
        raw = r.read()
        enc = getattr(r, "headers", {}).get("Content-Encoding", "")
        if raw.startswith(b"\x1f\x8b") or enc == "gzip":
            try:
                raw = gzip.decompress(raw)
            except Exception:
                pass
        return raw.decode("utf-8", "replace"), r.geturl()


def _resolve_media_playlist(url):
    """master m3u8 → 选中的 variant 媒体清单地址 (带映射缓存);
    已是媒体清单或解析失败时返回原 url (后者走 /pl 原两跳展开兜底)。
    会同步拉取 master, 仅允许在后台预热线程中调用, 不得阻塞 playerContent//pl。"""
    if not url.rstrip("/").lower().endswith("/playlist.m3u8"):
        return url
    now = _time.time()
    with _PL_LOCK:
        hit = _MASTER_VARIANT.get(url)
    if hit and now - hit[0] < _MASTER_VARIANT_TTL:
        return hit[1]
    try:
        text, final = _fetch_m3u8_layer(url)
        selected = _select_hls_variant(text, final) if "#EXT-X-STREAM-INF" in text.upper() else ""
        result = selected or final or url
    except Exception:
        return url
    with _PL_LOCK:
        _MASTER_VARIANT[url] = (now, result)
    return result


def _cached_variant(url):
    """非阻塞查询 master→variant 映射 (仅读缓存, 不拉取); 无则返回 None。"""
    if not url.rstrip("/").lower().endswith("/playlist.m3u8"):
        return None
    with _PL_LOCK:
        hit = _MASTER_VARIANT.get(url)
    if hit and _time.time() - hit[0] < _MASTER_VARIANT_TTL:
        return hit[1]
    return None


def _pl_prewarm_async(target):
    """详情页后台预热: 提前解析并缓存播放清单, 首次播放秒开; 已缓存/在途则跳过。"""
    if _pl_cache_get(target) is not None:
        return
    with _PL_LOCK:
        if target in _PL_INFLIGHT:
            return

    def _run():
        try:
            port = _revproxy.get("port") or _ensure_revproxy()
            local = "127.0.0.1:%d" % port if port else None
            # master 先解析 variant 再缓存媒体清单, 首击 /pl 直接命中单跳缓存
            _pl_fetch_cached(_resolve_media_playlist(target), local)
        except Exception:
            pass

    _threading.Thread(target=_run, daemon=True).start()


def _prewarm_detail_playlist(result):
    """从详情结果提取全部 m3u8 并后台预热 (命中详情缓存时调用)。"""
    try:
        v = result["list"][0]
        for part in (v.get("vod_play_url") or "").split("$$$"):
            if "$" in part:
                u = part.split("$", 1)[1].strip()
                if ".m3u8" in u.lower() and u.startswith(("http://", "https://")):
                    _pl_prewarm_async(u)
    except Exception:
        pass


def _seg_fetch_bytes(target, headers, timeout=SRV_TIMEOUT, range_header=None):
    """经 7144 拉字节; 图片 CDN 故障不影响全局代理状态, 不直连重试。
    返回 (data, ctype, status, content_range, accept_ranges)。"""
    sp = get_spider()
    hdrs = dict(headers)
    is_image = bool(re.search(r"\.(?:jpe?g|png|webp)$", urlparse(target).path, re.I))
    if range_header:
        hdrs["Range"] = range_header

    def _once(opener, to):
        req = urllib.request.Request(target, headers=hdrs)
        with opener.open(req, timeout=to) as r:
            return (r.read(),
                    r.headers.get("Content-Type", "application/octet-stream"),
                    r.getcode(),
                    r.headers.get("Content-Range", ""),
                    r.headers.get("Accept-Ranges", ""))

    try:
        opener = sp._opener_for(target)
        to = PROXY_HOP_TIMEOUT if sp._proxy_alive() else timeout
        result = _once(opener, to)
        if sp._proxy_ok and getattr(sp, "_opener_proxy", None):
            sp._proxy_dead = False
            sp._proxy_fail = 0
        return result
    except urllib.error.HTTPError as e:
        if not is_image and sp._proxy_alive() and e.code in (400, 403, 407, 502, 504):
            sp._proxy_fail += 1
            if sp._proxy_fail >= 2:
                sp._mark_proxy_dead()
        raise
    except Exception as e:
        reason = getattr(e, "reason", e)
        if not is_image and sp._proxy_alive() and _conn_layer_fail(reason):
            sp._mark_proxy_dead()
        raise


def _cover_cache_get(url):
    """命中返回 (ctype, data); 过期或未命中返回 None。"""
    now = _time.time()
    with _COVER_CACHE_LOCK:
        item = _COVER_CACHE.get(url)
        if not item:
            return None
        if now - item[0] > COVER_CACHE_TTL:
            _COVER_CACHE.pop(url, None)
            return None
        # 命中后移到末尾, 近似 LRU 保活
        _COVER_CACHE.pop(url, None)
        _COVER_CACHE[url] = item
        return item[1], item[2]


def _cover_cache_put(url, ctype, data):
    """写入封面缓存; 超大图跳过, 超出上限按最早写入淘汰。"""
    if not data or len(data) > COVER_CACHE_ITEM_MAX:
        return
    with _COVER_CACHE_LOCK:
        _COVER_CACHE.pop(url, None)
        _COVER_CACHE[url] = (_time.time(), ctype, data)
        total = sum(len(v[2]) for v in _COVER_CACHE.values())
        while _COVER_CACHE and (len(_COVER_CACHE) > COVER_CACHE_MAX_ITEMS
                                or total > COVER_CACHE_MAX_BYTES):
            oldest = next(iter(_COVER_CACHE))
            total -= len(_COVER_CACHE[oldest][2])
            _COVER_CACHE.pop(oldest, None)


def _slice_range(data, rng):
    """把完整响应按 Range 切一段; 返回 (chunk, start, end, total) 或 None。"""
    m = re.match(r"^\s*bytes=(\d*)-(\d*)\s*$", rng or "")
    if not m or not data:
        return None
    a, b = m.group(1), m.group(2)
    if not a and not b:
        return None
    total = len(data)
    if not a:
        n = int(b)
        if n <= 0:
            return None
        start, end = max(0, total - n), total - 1
    else:
        start = int(a)
        end = int(b) if b else total - 1
    if start >= total or end < start:
        return None
    end = min(end, total - 1)
    return data[start:end + 1], start, end, total


class _RevProxyHandler(BaseHTTPRequestHandler):
    """只绑 127.0.0.1 的反代: /pl 拉 playlist 并改写分片, /seg 拉单个资源。"""

    server_version = "missav-revproxy/1.0"

    def log_message(self, fmt, *args):
        pass

    def _send(self, code, body, ctype="text/plain; charset=utf-8", extra=None):
        data = body.encode("utf-8") if isinstance(body, str) else (body or b"")
        try:
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Cache-Control", "no-cache")
            for k, v in (extra or {}).items():
                if v:
                    self.send_header(k, v)
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def do_HEAD(self):
        path = urlparse(self.path).path
        if path not in ("/pl", "/seg"):
            try:
                self.send_response(404)
                self.send_header("Content-Length", "0")
                self.end_headers()
            except (BrokenPipeError, ConnectionResetError):
                pass
            return
        try:
            self.send_response(200)
            self.send_header("Content-Type",
                             "application/vnd.apple.mpegurl" if path == "/pl"
                             else "application/octet-stream")
            self.send_header("Content-Length", "0")
            if path == "/seg":
                self.send_header("Accept-Ranges", "bytes")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
        except (BrokenPipeError, ConnectionResetError):
            pass

    def do_OPTIONS(self):
        try:
            self.send_response(204)
            self.send_header("Allow", "GET, HEAD, OPTIONS")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Content-Length", "0")
            self.end_headers()
        except (BrokenPipeError, ConnectionResetError):
            pass

    def do_GET(self):
        try:
            parsed = urlparse(self.path)
            path = parsed.path
            qs = urllib.parse.parse_qs(parsed.query)
            if path == "/seg":
                self._handle_seg(qs)
                return
            if path == "/pl":
                self._handle_pl(qs)
                return
            self._send(404, "not found\n")
        except Exception:
            self._send(500, "error\n")

    def _handle_seg(self, qs):
        target = qs.get("u", [""])[0]
        if not target.startswith(("http://", "https://")):
            self._send(400, "bad url\n")
            return
        is_image = bool(re.search(r"\.(?:jpe?g|png|webp)$", urlparse(target).path, re.I))
        # surrit 把 HLS 视频分片伪装成图片扩展名 (/<uuid>/720p/video0.jpeg, 内容实为 MP2T):
        # 绝不能按图片处理 —— 否则文件头校验把 MP2T 误判为「非图片响应」并回退彩色卡片,
        # 播放器首击收到 PNG 无法解码 (带 Range 的重试绕过校验, 故表现为首次播不出)。
        # 分片判定用清晰度目录, 封面 (cover-n.jpg) 与 dummyimage 卡片均不受影响;
        # _seg_fetch_bytes 中分片仍按图片类对待, 分片失败不杀全局代理, 该保护不变。
        if is_image and re.search(r'/(?:\d{3,4}p|4k)/[^/]+\.(?:jpe?g|png|webp)$', urlparse(target).path, re.I):
            is_image = False
        rng = self.headers.get("Range")
        _t = _time.time()
        _kind = "img" if is_image else "seg"
        # 图片且非 Range 请求: 命中内存缓存直接返回, 不再重复握手下载
        if is_image and not rng:
            hit = _cover_cache_get(target)
            if hit:
                self._send(200, hit[1], hit[0], {"Accept-Ranges": "bytes"})
                return
        sp = _revproxy_spider()
        if not sp._proxy_alive():
            if is_image:
                self._send(200, _local_letter_card_bytes(target), "image/png")
            else:
                self._send(502, "proxy unavailable\n")
            return
        # 插件反代只处理代理请求, 代理失效后不得直连目标
        if not _revproxy_host_ok(target, True):
            self._send(403, "host not allowed\n")
            return
        ref, origin = _site_ref_origin()
        headers = {
            "User-Agent": sp._ua,
            "Referer": ref,
            "Origin": origin,
            "Accept": "*/*",
            "Connection": "keep-alive",
        }
        try:
            data, ctype, code, crange, arange = _seg_fetch_bytes(
                target, headers, range_header=rng)
            # CDN 可能返回 200 的 HTML 错误页, 交给占位卡片兜底而不是把坏内容给客户端
            if is_image and not rng and not _is_image_bytes(data):
                raise ValueError("not an image response")
            if is_image:
                host = (urlparse(target).hostname or "").lower()
                with _COVER_HOST_LOCK:
                    _COVER_HOST_FAIL.pop(host, None)
                # 只缓存完整图片响应 (200 且非 Range), 供下一次直接命中
                if code == 200 and not rng and data:
                    _cover_cache_put(target, ctype, data)
            if code not in (200, 206):
                code = 200
            if code == 200 and rng:
                sliced = _slice_range(data, rng)
                if sliced:
                    chunk, start, end, total = sliced
                    self._send(206, chunk, ctype, {
                        "Content-Range": "bytes %d-%d/%d" % (start, end, total),
                        "Accept-Ranges": "bytes"})
                    return
            extra = {"Accept-Ranges": arange or "bytes"}
            if code == 206 and crange:
                extra["Content-Range"] = crange
            if _kind == "seg" and "MP2T" not in ctype:
                _diag("/seg", "分片异常 %d %s %dB %.1fs" % (code, ctype, len(data), _time.time() - _t))
            self._send(code, data, ctype, extra)
        except Exception as seg_err:
            # 原图 CDN 故障时仍经 7144 取占位图, 不直连、不泄露真实 IP
            if is_image:
                host = (urlparse(target).hostname or "").lower()
                # 404 只代表该图不存在, 不应连带拉黑整个图床
                if host and getattr(seg_err, "code", None) != 404:
                    with _COVER_HOST_LOCK:
                        _COVER_HOST_FAIL[host] = _time.time()
                parts = urlparse(target).path.strip("/").split("/")
                label = unquote(parts[-2]).upper() if len(parts) >= 2 else "NO_COVER"
                fallback = _cover_letter_card(target if label.upper() != "NO_COVER" else "")
                try:
                    data, ctype, code, crange, arange = _seg_fetch_bytes(fallback, headers)
                    self._send(200, data, ctype)
                    return
                except Exception:
                    pass
                self._send(200, _local_letter_card_bytes(target), "image/png")
                return
            _diag("/seg", "%s 502 %.1fs %s" % (_kind, _time.time() - _t, seg_err))
            self._send(502, "seg fetch failed\n")

    def _handle_pl(self, qs):
        target = qs.get("u", [""])[0]
        if not target.startswith(("http://", "https://")):
            self._send(400, "bad url\n")
            return
        sp = _revproxy_spider()
        if not sp._proxy_alive():
            self._send(502, "proxy unavailable\n")
            return
        # 插件反代只处理代理请求, 代理失效后不得直连目标
        if not _revproxy_host_ok(target, True):
            self._send(403, "host not allowed\n")
            return
        _t = _time.time()
        _mk = "master" if target.rstrip("/").lower().endswith("/playlist.m3u8") else "media"
        try:
            port = _revproxy.get("port") or _ensure_revproxy()
            local = "127.0.0.1:%d" % port if port else None
            # 预热已解析出 variant 则直接用媒体清单 (单跳), 否则按原样两跳展开;
            # 一次性 Content-Length 下发 (与 v1.0.29 一致, 电视老播放器兼容性最好,
            # 不使用无 CL 的流式响应)
            body, _ = _pl_fetch_cached(_cached_variant(target) or target, local)
            _diag("/pl", "%s 200 %.1fs %dB" % (_mk, _time.time() - _t, len(body)))
            self._send(200, body, "application/vnd.apple.mpegurl")
        except Exception as _e:
            _diag("/pl", "%s 失败 %.1fs %s" % (_mk, _time.time() - _t, _e))
            if sp._proxy_alive():
                self._send(502, "playlist fetch failed via proxy\n")
            else:
                self._send(502, "playlist fetch failed\n")


def _m3u_logo(pic, host, sp=None):
    """M3U tvg-logo: 代理存活且 host 白名单 → 改写为请求 Host 的 /seg。"""
    if not pic:
        return ""
    if sp is None:
        try:
            sp = get_spider()
        except Exception:
            sp = None
    if sp is not None and sp._proxy_alive() and _seg_host_ok(pic) and host:
        return _seg_proxy_url(pic, host)
    return pic


def build_cat_m3u(tid, host, chunk=1, pages=None):
    cats = {c["type_id"]: c["type_name"] for c in srv_cats()}
    if tid not in cats:
        return None
    videos = cached_category(tid, chunk=chunk, pages=pages)
    cname = cats[tid]
    hattrs = _m3u_header_attrs()
    lines = ["#EXTM3U",
             "#EXT-X-APTV-PREVIEW: FALSE",
             "#EXT-X-APTV-LATENCY: FALSE",
             "#EXT-X-APTV-LOGO: FALSE"]
    for vid, name, pic in videos:
        logo_url = _m3u_logo(pic, host)
        logo = ' tvg-logo="%s"' % logo_url if logo_url else ""
        lines.append('#EXTINF:-1 group-title="%s"%s %s,%s' % (cname, logo, hattrs, _m3u_title(name)))
        lines.append(_v_url(host, vid))
    return "\n".join(lines) + "\n"


class Handler(BaseHTTPRequestHandler):
    server_version = "missav-m3u/1.0"

    def log_message(self, fmt, *args):
        pass

    def _send(self, code, body, ctype="text/plain; charset=utf-8", extra=None):
        data = body.encode("utf-8") if isinstance(body, str) else body
        try:
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Cache-Control", "no-cache")
            for k, v in (extra or {}).items():
                if v:
                    self.send_header(k, v)
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def _redirect(self, url):
        try:
            self.send_response(302)
            self.send_header("Location", url)
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
        except (BrokenPipeError, ConnectionResetError):
            pass

    def _chunk_of(self, path_num, qs):
        """取块号: ?chunk=N 参数优先, 其次路径里的 -N 后缀, 都没有则为 1。"""
        try:
            q = int(qs.get("chunk", [""])[0])
            if q >= 1:
                return q
        except (ValueError, TypeError):
            pass
        if path_num:
            return max(1, int(path_num))
        return 1

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        path, qs = u.path, urllib.parse.parse_qs(u.query)
        host = self.headers.get("Host", "localhost:19530")
        if path in ("/", "/index.html"):
            self._send(200, _index_page(), "text/html; charset=utf-8")
            return
        if path == "/health":
            self._send(200, "ok")
            return
        m = re.match(r"^/all(?:-(\d+))?\.m3u$", path)
        if m:
            chunk = self._chunk_of(m.group(1), qs)
            cats = srv_cats()
            names = {c["type_id"]: c["type_name"] for c in cats}
            # 只读预热好的缓存, 不在请求线程里现抓 (冷启动不再阻塞 30s+)
            ready = []
            for c in cats:
                if c["type_id"] in M3U_SKIP:
                    continue
                vids = cached_category_ready(c["type_id"], chunk=chunk)
                if vids is not None:  # [] 表示已缓存但该分类为空, 不能当成未就绪
                    ready.append((c, vids))
            expected = len([c for c in cats if c["type_id"] not in M3U_SKIP])
            if len(ready) < expected:
                _start_prewarm(chunk)
            if not any(v for _, v in ready) and len(ready) < expected:
                self._send(503, "预热中，请 5 秒后重试\n",
                           extra={"Retry-After": "5"})
                return
            hattrs = _m3u_header_attrs()
            lines = ["#EXTM3U",
                     "#EXT-X-APTV-PREVIEW: FALSE",
                     "#EXT-X-APTV-LATENCY: FALSE",
                     "#EXT-X-APTV-LOGO: FALSE"]
            for c, vids in ready:
                for vid, name, pic in vids:
                    logo_url = _m3u_logo(pic, host)
                    logo = ' tvg-logo="%s"' % logo_url if logo_url else ""
                    lines.append('#EXTINF:-1 group-title="%s"%s %s,%s'
                                 % (names[c["type_id"]], logo, hattrs, _m3u_title(name)))
                    lines.append(_v_url(host, vid))
            self._send(200, "\n".join(lines) + "\n", "application/vnd.apple.mpegurl")
            return
        m = re.match(r"^/cat/([A-Za-z0-9_]+)(?:-(\d+))?\.m3u$", path)
        if m:
            pages = SRV_CAT_PAGES
            raw_pages = qs.get("pages", [""])[0]
            if raw_pages:
                try:
                    pages = max(1, min(30, int(raw_pages)))
                except Exception:
                    pages = SRV_CAT_PAGES
            body = build_cat_m3u(m.group(1), host, chunk=self._chunk_of(m.group(2), qs),
                                 pages=pages)
            if body is None:
                self._send(404, "未知分类\n")
            else:
                self._send(200, body, "application/vnd.apple.mpegurl")
            return
        m = re.match(r"^/seg$", path)
        if m:
            target = qs.get("u", [""])[0]
            if not (target.startswith("http://") or target.startswith("https://")):
                self._send(400, "bad url\n")
                return
            if not _seg_host_ok(target):
                self._send(403, "host not allowed\n")
                return
            # 反代分片: 代理存活则经代理拉取, 播放器只见本机地址
            sp = get_spider()
            ref, origin = _site_ref_origin()
            headers = {
                "User-Agent": sp._ua,
                "Referer": ref,
                "Origin": origin,
                "Accept": "*/*",
                "Connection": "keep-alive",
            }
            try:
                rng = self.headers.get("Range")
                data, ctype, code, crange, arange = _seg_fetch_bytes(
                    target, headers, range_header=rng)
                if code not in (200, 206):
                    code = 200
                if code == 200 and rng:
                    sliced = _slice_range(data, rng)
                    if sliced:
                        chunk, start, end, total = sliced
                        self._send(206, chunk, ctype, {
                            "Content-Range": "bytes %d-%d/%d" % (start, end, total),
                            "Accept-Ranges": "bytes"})
                        return
                extra = {"Accept-Ranges": arange or "bytes"}
                if code == 206 and crange:
                    extra["Content-Range"] = crange
                self._send(code, data, ctype, extra)
            except Exception:
                self._send(502, "seg fetch failed\n")
            return
        m = re.match(r"^/pl$", path)
        if m:
            target = qs.get("u", [""])[0]
            if not (target.startswith("http://") or target.startswith("https://")):
                self._send(400, "bad url\n")
                return
            if not _seg_host_ok(target):
                self._send(403, "host not allowed\n")
                return
            sp = get_spider()
            try:
                body = fetch_abs_playlist(target)
                if sp._proxy_alive():
                    body = _rewrite_playlist_via_seg(body, host)
                self._send(200, body, "application/vnd.apple.mpegurl")
            except Exception:
                if sp._proxy_alive():
                    self._send(502, "playlist fetch failed via proxy\n")
                else:
                    self._send(502, "playlist fetch failed\n")
            return
        m = re.match(r"^/v/(.+)\.m3u8$", path)
        if m:
            raw_id = unquote(m.group(1))
            url = resolve_play_url(raw_id)
            if not url:
                self._send(503, "视频暂无可播放地址, 请稍后重试\n")
                return
            if ".m3u8" in url.lower():
                try:
                    body = fetch_abs_playlist(url)
                    # 代理存活: 分片改走本机 /seg (服务端经代理), 播放器不直连 CDN
                    sp = get_spider()
                    if sp._proxy_alive():
                        body = _rewrite_playlist_via_seg(body, host)
                    self._send(200, body, "application/vnd.apple.mpegurl")
                except Exception:
                    sp = get_spider()
                    if sp._proxy_alive():
                        # 代理模式下禁止 302 直连 CDN (会暴露真实 IP)
                        self._send(502, "playlist fetch failed via proxy\n")
                    else:
                        self._redirect(url)  # 无代理时才允许播放器直连
            else:
                sp = get_spider()
                if sp._proxy_alive():
                    # 非 playlist 资源也走反代, 避免 302 暴露真实 IP 连 CDN
                    self._redirect(_seg_proxy_url(url, host))
                else:
                    self._redirect(url)
            return
        self._send(404, "not found\n")

    def do_HEAD(self):
        """轻量 HEAD: 只回路由与类型, 不触发抓取/解析, 避免播放器探测拿到 501。"""
        path = urllib.parse.urlparse(self.path).path
        ctype = None
        code = 200
        if path in ("/", "/index.html"):
            ctype = "text/html; charset=utf-8"
        elif path == "/health":
            ctype = "text/plain; charset=utf-8"
        elif (re.match(r"^/all(?:-\d+)?\.m3u$", path)
              or re.match(r"^/cat/[A-Za-z0-9_]+(?:-\d+)?\.m3u$", path)
              or re.match(r"^/v/.+\.m3u8$", path)):
            ctype = "application/vnd.apple.mpegurl"
        elif path == "/pl":
            ctype = "application/vnd.apple.mpegurl"
        elif path == "/seg":
            ctype = "application/octet-stream"
        else:
            code = 404
        try:
            self.send_response(code)
            if ctype:
                self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", "0")
            if path == "/seg":
                self.send_header("Accept-Ranges", "bytes")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()
        except (BrokenPipeError, ConnectionResetError):
            pass

    def do_OPTIONS(self):
        try:
            self.send_response(204)
            self.send_header("Allow", "GET, HEAD, OPTIONS")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Content-Length", "0")
            self.end_headers()
        except (BrokenPipeError, ConnectionResetError):
            pass


def _index_page():
    items = []
    for c in srv_cats():
        items.append('<li><a href="/cat/%s.m3u">%s</a> <span>/cat/%s.m3u</span></li>'
                     % (c["type_id"], c["type_name"], c["type_id"]))
    return ("<!DOCTYPE html><html><head><meta charset='utf-8'>"
            "<meta name='viewport' content='width=device-width,initial-scale=1'>"
            "<title>MissAV M3U 服务</title>"
            "<style>body{font-family:-apple-system,Helvetica,Arial,sans-serif;max-width:720px;"
            "margin:0 auto;padding:20px;}li{margin:6px 0;}span{color:#888;font-size:12px;"
            "margin-left:8px;}code{background:#f4f4f4;padding:1px 5px;border-radius:3px;}</style></head><body>"
            "<h2>MissAV M3U 服务 (%d 个分类)</h2>"
            "<p>聚合订阅: <a href='/all.m3u'>/all.m3u</a> (第 1 块, 1–%d 页) · "
            "<a href='/all-2.m3u'>/all-2.m3u</a> (第 2 块, %d–%d 页) · "
            "也支持 <code>?chunk=N</code> 参数 (参数优先)。块之间不重叠, "
            "超出范围的块返回空列表。</p>"
            "<p>条目指向本机 <code>/v/&lt;id&gt;.m3u8</code>, 服务端实时解析详情页拿 surrit 播放地址。"
            "代理存活时分片经本机 <code>/seg</code> 反代 (服务端走代理, 播放器不直连 CDN); "
            "代理不可用时才回退播放器直连。女优 / 类型 / 发行商为文件夹导航, 在 M3U 中无可播放条目。</p>"
            "<p>服务监听 <code>0.0.0.0</code>, 局域网内设备可直接订阅; 仅在可信网络下运行。</p>"
            "<p>分类列表缓存 %d 分钟 (按块缓存)。</p>"
            "<ul>%s</ul></body></html>"
            % (len(items), SRV_PAGES, SRV_PAGES + 1, SRV_PAGES * 2,
               SRV_CACHE_MINS, "".join(items)))


def _prewarm(chunk=1):
    """后台预热指定块, 首个 /all(.N).m3u 直接命中缓存, 不用现抓等超时。"""
    chunk = max(1, int(chunk))
    try:
        cats = [c for c in srv_cats() if c["type_id"] not in M3U_SKIP]
        _log("后台预热开始 chunk%d, %d 个分类..." % (chunk, len(cats)))
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(max_workers=8) as pool:
            list(pool.map(lambda c: cached_category(c["type_id"], chunk=chunk), cats))
        _log("后台预热完成 chunk%d" % chunk)
    except Exception as e:
        _log("后台预热失败 chunk%d: %s" % (chunk, e))


_warm_lock = _threading.Lock()
_warm_running = set()


def _start_prewarm(chunk=1):
    """每个块最多一个预热线程; /all.m3u 冷启动时也可安全触发。"""
    chunk = max(1, int(chunk))
    with _warm_lock:
        if chunk in _warm_running:
            return
        _warm_running.add(chunk)

    def _run():
        try:
            _prewarm(chunk)
        finally:
            with _warm_lock:
                _warm_running.discard(chunk)

    _threading.Thread(target=_run, daemon=True).start()


def serve(port):
    global _srv_mode
    _srv_mode = True
    try:
        srv = ThreadingHTTPServer(("0.0.0.0", port), Handler)
    except OSError as e:
        print("端口 %d 无法监听: %s（可能被占用）" % (port, e), flush=True)
        return 2
    ncats = len(srv_cats())
    print("=" * 64, flush=True)
    print("MissAV M3U 服务启动: %d 个分类, 端口 %d" % (ncats, port), flush=True)
    print("  监听: 0.0.0.0:%d （局域网内可访问, 仅限可信网络）" % port, flush=True)
    print("  聚合订阅: http://127.0.0.1:%d/all.m3u （默认前 %d 页）" % (port, SRV_PAGES), flush=True)
    print("  分页: http://127.0.0.1:%d/all.m3u?chunk=2 （chunk=2=%d-%d页, 以此类推）"
          % (port, SRV_PAGES + 1, SRV_PAGES * 2), flush=True)
    print("  分类: http://127.0.0.1:%d/cat/<分类ID>.m3u （默认%d页, 可加 ?pages=N）  健康检查: /health"
          % (port, SRV_CAT_PAGES), flush=True)
    try:
        lan_ip = socket.gethostbyname(socket.gethostname())
    except Exception:
        lan_ip = ""
    if lan_ip and not lan_ip.startswith("127."):
        print("  局域网: http://%s:%d/all.m3u" % (lan_ip, port), flush=True)
    print("  缓存: 分类列表%d分钟, 播放地址%d秒" % (SRV_CACHE_MINS, SRV_VID_CACHE_SECS), flush=True)
    print("  分类列表:")
    for c in srv_cats():
        print("    %s = %s" % (c["type_id"], c["type_name"]), flush=True)
    print("=" * 64, flush=True)
    _start_prewarm()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


def build_m3u_static(cats=None, pages=5, threads=8, max_videos=0):
    """静态模式: 一次性生成 M3U, 条目为直连 surrit 地址。
    置 _static_mode: 跳过一切反代改写 (进程退出后随机端口失效)。"""
    global _static_mode
    _static_mode = True
    sp = get_spider()
    allcats = srv_cats()
    if cats:
        want = {c.strip() for c in cats if c.strip()}
        sel = [c for c in allcats if c["type_id"] in want or c["type_name"] in want]
    else:
        sel = allcats
    if not sel:
        raise ValueError("没有匹配的分类")
    videos = []  # (cat_name, vod_id, name, pic)
    for c in sel:
        for pg in range(1, pages + 1):
            try:
                data = sp.categoryContent(c["type_id"], pg, {}, {})
            except Exception as e:
                _log("  [%s] 第%d页 列表抓取失败: %s" % (c["type_name"], pg, e))
                break
            vids = data.get("list", []) if isinstance(data, dict) else []
            if not vids:
                break
            for v in vids:
                vid = str(v.get("vod_id", "") or "")
                if vid and not vid.startswith("folder@"):
                    videos.append((c["type_name"], vid, v.get("vod_name", ""), v.get("vod_pic", "")))
            _log("  [%s] 第%d页 %d 条" % (c["type_name"], pg, len(vids)))
            if max_videos and len(videos) >= max_videos:
                break
        if max_videos and len(videos) >= max_videos:
            break
    videos = videos[:max_videos] if max_videos else videos
    _log("共 %d 条视频, 开始解析播放地址 (线程=%d)..." % (len(videos), threads))

    results = [None] * len(videos)
    lock = _threading.Lock()
    done = [0]

    def _worker(idx):
        cat_name, vid, name, pic = videos[idx]
        url = resolve_play_url(vid)
        if url:
            results[idx] = (cat_name, name, pic, url)
        with lock:
            done[0] += 1
            if done[0] % 20 == 0 or done[0] == len(videos):
                _log("  解析进度 %d/%d" % (done[0], len(videos)))

    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=threads) as pool:
        list(pool.map(_worker, range(len(videos))))

    lines = ["#EXTM3U",
             "#EXT-X-APTV-PREVIEW: FALSE",
             "#EXT-X-APTV-LATENCY: FALSE",
             "#EXT-X-APTV-LOGO: FALSE"]
    ok = 0
    hattrs = _m3u_header_attrs()
    for r in results:
        if not r:
            continue
        cat_name, name, pic, url = r
        ok += 1
        logo = ' tvg-logo="%s"' % pic if pic else ""
        lines.append('#EXTINF:-1 group-title="%s"%s %s,%s' % (cat_name, logo, hattrs, _m3u_title(name)))
        lines.append(url)
    return "\n".join(lines) + "\n", ok, len(videos) - ok


def main(argv=None):
    ap = _argparse.ArgumentParser(description="MissAV -> M3U 服务 (ysp-live 式)")
    ap.add_argument("port", nargs="?", type=int, default=19530, help="监听端口 (默认 19530)")
    ap.add_argument("--static", action="store_true", help="静态模式: 一次性生成 M3U 文件, 不起服务")
    ap.add_argument("-o", "--output", default="missav.m3u", help="静态模式输出文件 (默认 missav.m3u)")
    ap.add_argument("--cats", default="", help="只包含这些分类, 逗号分隔 (type_id 或分类名, 默认全部)")
    ap.add_argument("--pages", type=int, default=5, help="每个分类抓几页 (默认5; 服务模式下为每块页数)")
    ap.add_argument("--threads", type=int, default=8, help="静态模式详情页并发数 (默认8)")
    ap.add_argument("--max", type=int, default=0, help="静态模式最多抓多少条视频 (默认0=不限)")
    ap.add_argument("--cache-mins", type=int, default=10, help="服务模式分类列表缓存分钟数 (默认10)")
    ap.add_argument("--force-direct", action="store_true",
                    help="静态导出: 明确接受直连 CDN 暴露真实 IP 的风险 (代理存活时无此参数拒绝导出)")
    args = ap.parse_args(argv)

    global SRV_PAGES, SRV_CACHE_MINS
    SRV_PAGES = args.pages
    SRV_CACHE_MINS = args.cache_mins

    if args.static:
        _log("MissAV -> 静态 M3U 开始")
        # 静态文件内嵌直连 CDN 地址, 播放器不经过本进程 → 无法藏 IP
        try:
            sp = get_spider()
            if sp._proxy_ok and not args.force_direct:
                _log("错误: 检测到代理, --static 导出的是直连地址,")
                _log("      播放时播放器将直连 CDN 并暴露真实 IP。")
                _log("      要么改用服务模式 (去掉 --static),")
                _log("      要么加 --force-direct 明确接受风险。")
                return 1
            if sp._proxy_ok and args.force_direct:
                _log("警告: --force-direct 已指定, 静态文件将暴露真实 IP。")
        except Exception:
            pass
        m3u, ok, fail = build_m3u_static(
            cats=[c for c in args.cats.split(",") if c.strip()] or None,
            pages=args.pages, threads=args.threads, max_videos=args.max)
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(m3u)
        _log("完成: 成功 %d 条, 失败 %d 条 -> %s" % (ok, fail, args.output))
        return

    return serve(args.port)


if __name__ == "__main__":
    sys.exit(main())
