#!/usr/bin/env python3
"""只读检索 Kavi 全技能目录。默认只查已安装索引；--all 查 8,960 条全量登记。

用法:
  search_catalog.py 微距 横移
  search_catalog.py --all --status 仅检索 动作迁移
  search_catalog.py --limit 5 海报 价格
  search_catalog.py --route 按原片复刻双人舞，指定两位真人
不联网、不执行目录里的任何条目；仅检索条目只是线索，未读未装。
"""
import argparse
import csv
import json
import os
import re
import sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    from intent_layer import intent_route
except Exception:
    intent_route = None


def load(path):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


# 轻量方法索引：参考方法，非已装技能，不伪造技能条目（2026-12-15）
METHOD_INDEX = {
    "brand-web-motion": "方法6 Motionsites-AI/claude-skill（参考，非已装）：仅品牌网页动效，检移动端与减弱动态静态等效",
    "optical-poster": "方法7 MrLarus 2132579064573804724（参考，非已装）：仅品牌海报选择性虚化/颗粒/折射，保护商品文字标志",
    "muse-cases": "方法3 museaigen/awesome-muse-prompts（参考，非已装，缺案例才按主题索引不批量加载）：github.com/museaigen/awesome-muse-prompts/blob/main/topics/dance-choreography.md | selfie-vlog-video.md | fashion-closeup-video.md",
}


# MU1216 资源按需选择：每类1-2项，运行时读真实SKILL.md内容，不只列名称
RESOURCE_MAP = {
    "media-replica": [("菜品合成", "reference_faithful_short_video", "换菜走原图抠图合成,生成只做空背景/手"), ("产品保真", "reference_faithful_still_image", "首帧/静帧双锁"), ("表演", "media-dance-choreography", "本镜动作时序"), ("动作证据", "media-motion-reference", "原片动作能否沿用/双输入核查"), ("定妆", "character-consistency", "角色身份参考"), ("连续性", "character-continuity", "跨镜漂移审计"), ("图片提示词库", "image-prompt-reverse", "参考图反推提示词"), ("视频提示词库", "awesome-muse-prompts", "126条真人视频/图片提示词,复刻借手法保留署名"), ("姿势全库", "prompt-library-pose", "表情手势双人舞蹈动作参考"), ("视频提示词全库", "prompt-library-video", "舞蹈/转场/动作类目先查")],
    "video-film": [("导演", "video-prompt-director", "分镜与参考映射"), ("提示词", "muse-video-prompt-skill", "Muse原生分段与抽帧验证"), ("视频提示词库", "ai-video-prompts", "先查视频提示词参考库再写分镜提示词"), ("视频提示词库", "seedance-prompt-library", "Seedance/即梦类提示词参考"), ("视频提示词库", "lanshu-video-prompt-kit", "604条跨模型视频提示词+方法论,按模型公式查"), ("视频提示词库", "awesome-muse-prompts", "126条真人视频提示词,自拍vlog/POV/时尚特写借手法保留署名"), ("姿势参考", "ai-pose-gallery-reference", "人物姿势参考,作者版权仅个人参考不商用出图"), ("表演", "emotion-performance-director", "眼神微表情可见变化"), ("视频提示词全库", "prompt-library-video", "9419条vlog/舞蹈/带货/探店/菜品/转场/电影/广告/直播切片/分镜/运镜细分类目先查"), ("姿势全库", "prompt-library-pose", "动作描述87384句+骨骼姿势参考")],
    "ai-short-drama": [("3D数字人头", "google-gnm", "GNM登记件待确认加载:参数化3D头/表情,NumPy CPU可跑未冒烟"), ("定妆", "character-anchor", "人物锚点库"), ("定妆", "character-consistency", "跨镜同一张脸同一套服装"), ("连续性", "character-continuity", "跨镜漂移审计"), ("连续性", "ai-long-video-continuity", "台账/接缝/漂移"), ("导演", "video-prompt-director", "分镜与参考映射"), ("提示词", "muse-video-prompt-skill", "Muse原生分段与抽帧验证"), ("视频提示词库", "lanshu-video-prompt-kit", "604条跨模型视频提示词+方法论"), ("视频提示词库", "awesome-muse-prompts", "126条真人视频提示词参考保留署名"), ("姿势参考", "ai-pose-gallery-reference", "人物姿势参考,作者版权仅个人参考不商用出图"), ("视频提示词全库", "prompt-library-video", "短剧分镜/电影叙事/转场类目先查")],
    "product-replacement": [("产品保真", "reference_faithful_short_video", "原菜品盘子不变的镜头"), ("产品保真", "reference_faithful_still_image", "首帧/静帧双锁")],
    "footage-edit": [("转写", "faster-whisper", "语音转字幕"), ("动效", "media-motion-graphics", "标题字卡点文字动效"), ("动效", "media-hyperframes-local", "文字代码渲染"), ("剪辑", "subtitle-tools", "字幕文件校验与修正"), ("剪辑", "ffmpeg-skill", "字幕烧录/封装与技术校验"), ("配音", "voiceover-direction", "配音选型与语气指导"), ("声音克隆", "gpt-sovits-voice-clone", "本地少样本克隆已装权重未验音质,只克隆本人/已授权声音")],
    "cine-motion-preview": [("姿势白模", "cine-motion-workbench", "motion-v1白模预演"), ("动作证据", "media-motion-reference", "动作数据来源核查"), ("3D渲染", "prisma-render", "C++ CPU代码定义3D静帧/turntable,无GPU,个人用")],
    "poster-image": [("提示词结构", "layman-prompt-library", "大白话先转结构化提示词"), ("图片提示词库", "ai-image-prompts", "先查图片提示词参考库再作图"), ("图片提示词库", "awesome-ai-image-prompts-cn", "中文图片提示词参考"), ("姿势参考", "ai-pose-gallery-reference", "人物姿势参考,作者版权仅个人参考不商用出图"), ("图片提示词库", "awesome-muse-prompts", "126条真人视频/图片提示词,人像写真借手法保留署名"), ("产品保真", "reference_faithful_still_image", "商品文字标志保护"), ("图片提示词全库", "prompt-library-image", "34569条海报/Banner/落地页/电商/社媒封面/美陈/菜单/节日/写真/产品/LOGO/插画/摄影/菜品细分类目先查"), ("姿势全库", "prompt-library-pose", "骨骼图1074+姿势表情手势动作约9.6万条SFW")],
    "website-design": [("界面设计", "frontend-design", "首屏层级与小屏可达"), ("界面评审", "ui-ux-pro-max", "界面评审"), ("3D渲染", "prisma-render", "程序化产品3D静帧/GLB导出,个人用"), ("图片提示词全库", "prompt-library-image", "落地页/Banner类目先查")],
    "xhs-carousel": [("标题策划", "hook-writer", "标题钩子"), ("标题策划", "xhs-title-writer", "小红书标题参考"), ("文案库", "caption-writer", "笔记正文文案"), ("钩子库", "hook-battery", "钩子备选十条"), ("图文结构", "xhs-visual-director", "图文结构"), ("杂志组图执行", "guizang-social-card-skill", "杂志风组图/公众号封面 HTML代码渲染"), ("图片提示词全库", "prompt-library-image", "社媒封面类目先查"), ("文案全库", "prompt-library-content", "标题/选题类目先查")],
    "store-dashboard": [("数据对账", "method:metric-reconciliation", "差额优先：口径/粒度/时区/退款对齐"), ("数据核对", "five_store_weekly_comparison", "门店口径与周期对照")],
    "ppt-plan": [("演示结构", "ppt-master", "演示结构"), ("大纲叙事", "content-strategy", "大纲叙事")],
    "engineering": [("电脑操作Agent", "nvidia-noca", "NOCA登记件待确认加载:隔离沙箱computer-use,未冒烟不启用"), ("工程可靠性", "reliability-validity-testing", "幂等与可靠性验证"), ("故障回退", "runbook-writer", "故障与回退记录"), ("手机投屏", "escrcpy-phone-mirror", "安卓投屏到Mac操控登记件未实测,只连自有设备"), ("软件CLI化", "cli-anything", "给专业软件生成CLI/cli-hub登记件未冒烟待确认")],
    "copy-deai": [("文案库", "rmbc-context", "RMBC文案方法中枢,生成前先加载"), ("文案库", "restaurant-copy-formulas", "餐饮文案公式参考"), ("钩子库", "viral-hooks-formulas", "开头钩子公式库"), ("文案编辑", "humanizer-zh", "口语化且保事实"), ("局部改稿", "copy-editing", "局部改稿"), ("文案审计", "rmbc-copy-audit", "RMBC文案审计"), ("口播稿", "talking-head-script-skill", "口播稿去AI味与顺读"), ("文案全库", "prompt-library-content", "标题/钩子/脚本/文案公式/餐饮/社媒/选题/带货/探店/节日/slogan细分类目先查")],
    "research-teardown": [("爆款拆解", "viral-post-teardown", "钩子结构拆解"), ("证据核查", "fact-checker", "原始证据追溯"), ("原帖核读", "x-post-reader", "原帖核读")],
    "store-data-qa": [("数据对账", "method:metric-reconciliation", "差额优先对账"), ("数据核对", "five_store_weekly_comparison", "门店数据口径")],
    "subtitle-motion": [("动效", "media-motion-graphics", "标题字/价格牌/卡点文字动效"), ("动效", "media-hyperframes-local", "HyperFrames代码渲染文字")],
    "ad-traffic": [("投流", "plan-paid-media", "投放计划预算分配"), ("投流", "ad-campaign-analyzer", "投放分析")],
    "private-domain": [("私域", "private-domain-sop-cn", "私域社群SOP")],
    "mindmap-doc": [("导图", "figure-studio", "思维导图结构版式")],
    "menu-pricing": [("定价", "menu-engineering-pricing", "菜单定价测算"), ("图片提示词全库", "prompt-library-image", "菜单/价目版式从海报餐饮分类分拣")],
    "store-site-selection": [("选址", "store-site-selection", "点位评分表/蹲点计数/保本坪效测算/条款核查/否决项"), ("选址", "yongge-perspective", "三维交叉验证/劝退启发式复核")],
    "wechat-article": [("选题", "aws-wechat-article-topics", "公众号选题参考"), ("长文写作", "wechat-article-writer", "公众号长文写作"), ("长文写作", "humanizer-zh", "长文口语化保事实"), ("排版", "aws-wechat-article-formatting", "公众号推文排版"), ("封面", "guizang-social-card-skill", "公众号封面HTML代码渲染"), ("文案全库", "prompt-library-content", "选题/标题类目先查")],
    "office-doc": [("填表", "xlsx", "表格填写公式核对")],
    "livestream": [("直播", "douyin-live-control-room", "直播场控话术")],  # 第151波:livestream-and-realtime为付费SaaS反例占位,抑制填充不进资源位
    "dish-gif": [("菜品合成", "reference_faithful_short_video", "原菜抠图合成,生成只做空背景/手,先一条样本"), ("动图", "slack-gif-creator", "PIL帧组装与优化(仅借帧组装,Slack尺寸/时长不适用菜品GIF)")],
    "platform-ops": [("门店", "meituan-jingyingbao-ops", "美团门店操作核验"), ("门店", "douyin-laike-ops", "抖音来客POI/团购/核销承接"), ("门店", "douyin-laike-data-audit", "来客成交退款核销口径审计"), ("口碑", "review-reputation-card", "评分口碑")],
    "short-video-marketing": [("选题", "content-sharing-psychology", "CCN三层受众/100→10→1筛选/标题封面配比/前30秒留存"), ("标题封面", "titles-and-thumbnails", "10标题+3封面构图,先标题后封面"), ("选题", "local-store-short-video", "门店短视频打法选题"), ("脚本", "short-form-video-script", "口播脚本结构"), ("脚本", "douyin-script-writer", "抖音口播脚本参考"), ("脚本", "daihuo-koubo", "带货口播稿"), ("脚本", "talking-head-script-skill", "口播逐字稿标准化:灵魂五问+双模式篇幅+提词器交付"), ("钩子库", "viral-hooks-formulas", "开头钩子公式库"), ("钩子库", "hook-opening", "开头三秒钩子"), ("选题", "content-calendar", "仅排期任务:更新排期,单条口播稿不出排期资源"), ("文案全库", "prompt-library-content", "带货口播/探店/钩子/选题类目先查"), ("视频提示词全库", "prompt-library-video", "带货/探店/直播切片类目先查")],
    "store-ops-plan": [("门店", "store-ops-miaoshou", "门店经营诊断"), ("门店", "marketing-plan", "可执行营销方案")],
    "automation-team": [("电脑操作Agent", "nvidia-noca", "NOCA登记件待确认加载:多桌面agent实验,未冒烟不启用"), ("定时巡检", "cron-doctor", "定时任务诊断/去重/停重复"), ("分工路由", "skill-router", "技能匹配与链选择"), ("软件CLI化", "cli-anything", "专业软件生成CLI供agent调用登记件未冒烟")],
    "brand-delivery": [("口吻", "store-voice-profile", "云间创拓声音档案与卖点事实表"), ("正式站", "formal_real_material_website", "只用真实素材盘点标注隐藏空栏目"), ("许可", "material-license-check", "素材授权核查查不清不用"), ("图片提示词全库", "prompt-library-image", "LOGO/VI/品牌类目先查"), ("文案全库", "prompt-library-content", "品牌slogan类目先查")],
    "creative-training": [("原作训练", "original_first_creative_training", "先开原作正文再定题,新闻只作背景不进样本"), ("爆款拆解", "viral-post-teardown", "拆解卡钩子节拍可借不可借,不抄原句"), ("盲审", "script-blind-review-cn", "非作者盲复述审稿,自审不算盲审")],
    "workflow-audit": [("分工路由", "skill-router", "技能匹配与链选择"), ("主动学习", "muse-active-learning", "卡住先查记忆方法库再脱敏搜索"), ("调用评测", "agent-evals", "路由首测与加载证据评测")],
    "xunhuanjia": [("上架", "xunhuanjia-listing-kit", "只用实拍真实价上架,示例金额不当真价"), ("信任定价", "secondhand-trust-pricing", "三锚定价缺锚不编,底价不外露"), ("爆款拆解", "viral-post-teardown", "二手爆款钩子节拍拆解")],
    "life-services": [("行程", "jianhao-travel-planner", "关键信息联网实查,未核实必标注,动线不绕路")],
}

def selected_resources(main, query=""):
    # MU1216C: 从技能正文(非description)提取与当前镜头相关的一条具体方法,标行号;无相关行报缺
    status = {}
    inst = os.path.join(BASE, "catalog", "installed.tsv")
    if os.path.exists(inst):
        for r in load(inst):
            status[r.get("dir") or r.get("name")] = r.get("status", "")
    terms = [t for t in ("背身","背对","朝镜头","转正","回正","转背","相向","导演稿","双人","舞","揭","贴纸","前盘","后盘","原盘","原菜","菜品","盘子","字幕","复刻","原片","动作","重心","脚步","身份","服装","衣服","脸","遮挡","交换","站位","骨架","白模","预演","漂移","接缝","尾帧","规格","锁定","不变","校验","检查","核对","标题","小红书","看板","销售额","口径","周期","大纲","单测","重复提交","幂等","口语","数字","出处","转载","首屏","小屏","证据","来源","价格","探店","脚本","动图","菜","核销","退款","团购","来客","改价","投屏","安卓","命令行","克隆","专业软件","生成") if t in query]
    syn = {"转正": ["回正", "面向镜头"], "背身": ["背对", "转背"], "导演稿": ["动作", "结束姿势"], "揭": ["揭起", "锁定"], "贴纸": ["整体", "锁定"]}
    for k, vs in syn.items():
        if k in query:
            terms += [v for v in vs if v not in terms]
    # MU1216D 岗位中英文同义词(大小写归一后匹配,不写死行号)
    ROLE_TERMS = {
        "定妆": ["identity","facial","face","hairstyle","clothing","outfit","wardrobe","role line","character sheet","full body","rear","master image","approved","脸","服装","身份","定妆","背面","全身"],
        "连续性": ["identity","face blending","left","right","position","wardrobe","occlusion","swap","drift","canon","master","左右","站位","遮挡","交换","衣服","脸","漂移","同源"],
        "姿势白模": ["yaw","joints","skeleton","preview","motion-v1","blender","骨架","白模","预演","同源","独立","关节"],
        "动作证据": ["yaw","joints","motion","轨迹","动作","同源","独立","参考"],
        "表演": ["action","foot","weight","gaze","expression","动作","重心","脚步","眼神","结束姿势"],
        "产品保真": ["lock","unchanged","product","dish","plate","锁定","不变","盘","菜","整体","静止"],
        "剪辑": ["subtitle","cue","timing","check","字幕","校验","时间","口径","周期","缺失","零","idempot","duplicate","数字","事实","口语","windows","days","compare","test","submit","source","evidence"],
        "导演": ["prompt","shot","camera","reference","镜头","参考","分镜","标题","hook","大纲","outline","首屏","小屏","mobile","证据","source","出处","presentation","deck","structure","claim","original","authoritative","verify","factual"],
        "提示词": ["prompt","shot","frame","镜头","分段","抽帧"],
        "图片提示词库": ["prompt","提示词","参考","海报","人像","写真","风格","构图","光影"],
        "图片提示词全库": ["海报","banner","落地页","电商","封面","美陈","菜单","节日","写真","产品","logo","插画","摄影","菜品","提示词"],
        "视频提示词全库": ["vlog","舞蹈","带货","探店","菜品","转场","电影","广告","直播","分镜","运镜","提示词"],
        "文案全库": ["标题","钩子","脚本","文案","餐饮","社媒","选题","带货","探店","节日","slogan"],
        "姿势全库": ["姿势","表情","手势","动作","骨骼","舞蹈","双人"],
        "视频提示词库": ["prompt","提示词","参考","镜头","运镜","分镜","seedance","即梦","可灵"],
        "姿势参考": ["pose","姿势","摆姿","站姿","坐姿","动作","参考","模特","定妆"],
        "钩子库": ["钩子","hook","开头","前三秒","标题","点击","留人"],
        "文案库": ["文案","公式","钩子","标题","卖点","口语","转化","copy"],
        "文案审计": ["审计","文案","钩子","卖点","转化","audit"],
        "提示词结构": ["提示词","主体","场景","风格","版式","留白","结构"],
        "动效": ["hyperframes","motion","caption","title","字幕","标题","动效","渲染","卡点","价格"],
        "投流": ["budget","campaign","ads","预算","投放","千川","出价","转化"],
        "私域": ["社群","企微","复购","会员","群","私域","community"],
        "导图": ["mindmap","diagram","导图","节点","分支","结构"],
        "定价": ["pricing","price","cost","定价","成本","毛利","菜单"],
        "排版": ["wechat","format","排版","公众号","标题","段落"],
        "爆款拆解": ["钩子","前 3 秒","脚本结构","节拍","承诺","兑现","可借","拆解卡","结构"],
        "证据核查": ["证据","来源","出处","核实","原始","转载","verify","source"],
        "原帖核读": ["原帖","原文","亲读","链接","post","读取"],
        "标题策划": ["标题","钩子","封面","点击"], "标题封面": ["标题","封面","构图","点击","草图"], "电脑操作Agent": ["沙箱","桌面","浏览器","终端","控制器","computer-use","NOCA"], "3D数字人头": ["3D","identity","expression","表情","参数","GNM","顶点"],
        "配音": ["配音","声音","语气","voice","tts","旁白"],
        "声音克隆": ["克隆","授权","参考音频","零样本","配音","voice"],
        "手机投屏": ["投屏","安卓","镜像","adb","scrcpy","操控","群控"],
        "软件CLI化": ["命令行","cli","harness","json","生成","agent"],
        "脚本": ["脚本","口播","钩子","分镜","拍摄","顺序","时长","hook","opening","payoff","script","beats"],
        "填表": ["excel","xlsx","sheet","表格","公式","单元格"],
        "直播": ["live","直播","话术","场控","互动","转化"],
        "动图": ["gif","motion","动图","帧","节奏","pil","帧组装","optimize","duration","add_frame","num_colors","save"],
        "菜品合成": ["dish","plate","compositing","cutout","菜","盘","抠图","合成","original dish"],
        "门店": ["meituan","美团","门店","评分","核验"],
        "口碑": ["review","评分","评价","口碑","差评"],
        "选题": ["选题","hook","开头","出圈","calendar","排期","脚本","价格","钩子","探店","价格锚点","钩子类型","主钩子"],
        "口吻": ["声音档案","事实表","禁用词","语气","voice"], "正式站": ["真实素材","盘点","来源","隐藏","占位","控件","窄屏","material"], "许可": ["授权","许可","商用","字体","台账","license"],
        "原作训练": ["原作", "亲读", "新闻", "背景", "选题池", "换题", "盲审", "original", "background"],
        "盲审": ["盲审", "盲复述", "漂移", "自审", "blind", "review"],
        "转写": ["whisper","transcribe","转写","字幕","语音","识别"],
        "上架": ["上架","实拍","真实价","成色","listing","闲置"],
        "信任定价": ["定价","锚点","底价","估价","pricing","二手"],
        "行程": ["行程","酒店","机票","餐厅","动线","实查","核实","travel","itinerary","booking"],
        "图文结构": ["收藏","结尾","清单","结构","翻页","封面","讲义"],
        "验证码": ["滑块","验证码","captcha","ddddocr","点选","止损","自有账号"], "截止日": ["截止","冻结","同步","库"], "缺数核查": ["缺数","口径","零","核查","质量"], "长文写作": ["长文","口语","事实","公众号","段落"], "封面": ["封面","公众号","html","渲染","标题"],
    }
    out = []
    resources = list(RESOURCE_MAP.get(main, []))
    if main == "engineering" and any(k in query for k in ("验证码", "滑块", "captcha", "真人验证", "点选", "图形码")):
        # 第150波:captcha路由遗漏修复——验证码句资源位选captcha-solver-local,抑制通用可靠性/回退填充
        resources = [("验证码", "captcha-solver-local", "滑块/图形/点选本地解,自有账号,止损3次")]
    if main == "store-data-qa":
        # 第150波:资源按步分工——截止日/缺数专管技能进资源位,不再只剩对账+周对比
        resources = resources + [("截止日", "feishu_bitable_daily_sync", "库与冻结截止日确认,同步已停不恢复"), ("缺数核查", "data-quality-auditor", "缺数不填零/口径核查")]
    if main == "platform-ops":
        # wave122: 资源按平台选——抖音来客句不选美团经营宝,美团/点评句不选来客技能
        if any(k in query for k in ("抖音", "来客")) and not any(k in query for k in ("美团", "点评", "经营宝")):
            resources = [r for r in resources if r[1] != "meituan-jingyingbao-ops"]
        elif any(k in query for k in ("美团", "点评", "经营宝")) and not any(k in query for k in ("抖音", "来客")):
            resources = [r for r in resources if not r[1].startswith("douyin-laike")]
    simulate_missing = [x for x in os.environ.get("CM16_SIMULATE_MISSING", "").split(",") if x]
    # 12条补位表真实触发：主用缺失(文件不存在或内存模拟)时取 overlay 补位
    assoc_path = os.path.join(BASE, "cm16", "chain-associations.tsv")
    overlay = []
    if os.path.exists(assoc_path):
        for r in load(assoc_path):
            if r.get("chain_id") == main:
                overlay = [x for x in (r.get("backup_overlay_existing_skills") or "").split(",") if x]
    expanded = []
    for cat, name, use in resources:
        real_missing = (not name.startswith("method:")) and not os.path.exists(
            os.path.join(os.path.dirname(BASE), name, "SKILL.md"))
        if name in simulate_missing or real_missing:
            flag = "内存模拟缺项" if name in simulate_missing else "实缺"
            expanded.append((cat, name, use + f" [{flag}]"))
            for b in overlay:
                if b == name:
                    continue
                if os.path.exists(os.path.join(os.path.dirname(BASE), b, "SKILL.md")):
                    expanded.append(("补位触发", b, f"主用缺失时 overlay 补位（{flag}）"))
                    break
        else:
            expanded.append((cat, name, use))
    resources = expanded
    for cat, name, use in resources:
        if name.startswith("method:"):
            mname = name.split(":", 1)[1]
            path = os.path.join(os.path.dirname(BASE), "codex-workbench", "methods", mname + ".md")
            if not os.path.exists(path):
                out.append(f"[{cat}] {mname} | 缺资源: 方法文件不存在 | 用于:{use}")
                continue
            lines = open(path, encoding="utf-8", errors="ignore").read().splitlines()
            picked = [l.strip() for l in lines if any(w in l for w in ("口径", "粒度", "时区", "退款", "分歧", "对账"))][:2]
            out.append(f"[{cat}] {mname} | 出处:codex-workbench/methods/{mname}.md | 用于:{use} | 采用:{' '.join(picked)[:200]}")
            continue
        path = os.path.join(os.path.dirname(BASE), name, "SKILL.md")
        if not os.path.exists(path):
            out.append(f"[{cat}] {name} | 缺资源: 入口文件不存在 | 用于:{use}")
            continue
        lines = open(path, encoding="utf-8", errors="ignore").read().splitlines()
        best = None
        role_terms = ROLE_TERMS.get(cat, [])
        # 第六波: 正文有纠正注时,纠正行优先摘出,纠正前的旧声称降权,别把假话当采用动作
        corr_idx = next((i for i, l in enumerate(lines, 1) if any(k in l for k in ("前提纠正", "纠正注", "纠假"))), None)
        # 第六波: 跳过 frontmatter(description 不是方法,别摘)
        fm = [i for i, l in enumerate(lines, 1) if l.strip() == "---"]
        fm_end = fm[1] if len(fm) >= 2 and fm[0] == 1 else 4
        for i, line in enumerate(lines, 1):
            s = line.strip()
            low = s.lower()
            if i <= fm_end or not s or s.startswith(("#", "name:", "description:", "---", "<")) or len(s) < 12:
                continue
            if any(k in low for k in ("search_catalog", "--route", "先运行", "不得未查", "python3", "scripts/")):
                continue  # 过滤仅教调用的段落
            score = sum(2 for term in terms if term.lower() in low)
            score += sum(2 for term in role_terms if term.lower() in low)
            if any(k in query for k in ("遮挡", "交换")):
                score += sum(6 for term in ("face blending", "left", "right", "occlusion", "position") if term in low)
            if any(k in query for k in ("衣服", "脸")):
                score += sum(4 for term in ("wardrobe", "facial", "face", "clothing", "outfit") if term in low)
            if any(k in low for k in ("先", "必须", "不要", "只", "核", "检查", "锁定", "保留", "never", "must", "verify", "keep")):
                score += 1
            if corr_idx is not None:
                if i == corr_idx:
                    score += 8
                elif i < corr_idx:
                    score -= 6
            if score >= 3 and (best is None or score > best[0]):
                best = (score, i, s)
        if best is None:
            out.append(f"[{cat}] {name} | 状态:{status.get(name,'未登记')} | 出处:custom-skills/{name}/SKILL.md | 用于:{use} | 缺:正文未读到与当前镜头相关的方法")
        else:
            out.append(f"[{cat}] {name} | 状态:{status.get(name,'未登记')} | 出处:custom-skills/{name}/SKILL.md:L{best[1]} | 用于:{use} | 采用动作:{best[2][:170]}")
    return out



# ---- CM16.1: 交付物/限制优先的普通话信号 + cm16 数据资源选择 ----
# 信号按交付物名词与限制词给分，不按题号；硬规则（MU1216D）在 route() 中仍优先。
DELIVERABLE_SIGNALS = {
    "media-replica": [("原片",3),("复刻",3),("转背",2),("换位",2),("背对镜头",2),("照着跳",3),("脸不一样",2),("换脸",2)],
    "cine-motion-preview": [("白模",3),("预演",2),("骨架",2),("motion-v1",3),("导演台",3)],
    "ai-short-drama": [("尾帧",3),("续拍",3),("接戏",2),("定妆",2),("分段",1),("拼接",1),("闭眼",1)],
    "footage-edit": [("字幕",3),("剪辑",2),("粗剪",2),("时间码",2),("实拍",3),("剪成",2),("配音",2),("转字幕",3)],
    "product-replacement": [("换产品",3),("只换",2),("换品",3),("包装字",2),("玻璃瓶",1),("保留镜头",2),("保留菜品",3),("菜品不变",3),("换背景保留",3),("背景换掉",3),("菜原样",3),("背景换",2),("菜不动",3)],
    "poster-image": [("姿势库",3),("摆个姿势",3),("图片提示词",3),("提示词参考",2),("写真",2),("海报",3),("色板",3),("水粉",2),("配色",2),("作图",2),("封面图",2),("抠图",3),("抠出来",3),("换背景",1),("批量出图",3),("出图",1),("效果图",2),("装修成啥样",3),("软装",2)],
    "xhs-carousel": [("小红书",3),("三张图",1),("标题",1),("笔记",2),("图文",2)],
    "store-dashboard": [("看板",3),("对不上",2),("销售额",1),("口径",2),("周期",1)],
    "store-data-qa": [("周报",3),("门店数据",2),("核销",2),("差额",3),("对不上",2),("收款",1),("五家店",3),("哪家店",2),("生意最好",3),("生意怎么样",3),("上周",1),("营业额",2)],
    "website-design": [("官网",3),("首屏",2),("小屏",2),("点不到",2),("网页",2),("网站",2),("落地页",2),("小程序",3),("点餐页面",3)],
    "ppt-plan": [("PPT",3),("ppt",3),("大纲",1),("演示",2),("董事会",1),("幻灯",2)],
    "engineering": [("单测",3),("重复提交",3),("幂等",3),("bug",2),("报错",2),("接口",1)],
    "copy-deai": [("改口语",3),("口语点",3),("口语些",3),("口语",2),("去AI味",3),("改文案",2),("这句话",1),("公众号文案",2),("探店文案",3),("写一篇",1),("文案",2),("口播",2),("顺稿",3),("顺一下稿",3),("念得磕巴",2),("稿子顺",2)],
    "research-teardown": [("出处",3),("转载",2),("原始证据",3),("拆解",2),("来源",1),("竞品",3),("调研",2),("同行",2),("对比",1),("隔壁那家",2),("天天排队",3),("为啥排队",3),("人家店",2)],
    "video-film": [("视频提示词",3),("提示词库",2),("推近镜头",2),("运镜",2),("宣传片",3),("分镜",2),("广告片",3),("竖屏",2),("拍个视频",3),("做个视频",3),("拍一条",2)],
    "livestream": [("直播",3),("直播间",3),("话术",2),("场控",2)],
    "platform-ops": [("美团",2),("抖音来客",3),("团购上架",2),("评分",3),("店铺评分",3),("差评",3),("评论",2),("客人评价",2)],
    "office-doc": [("表格",2),("文档",1),("Excel",2),("填表",3),("金山文档",3),("信息表",2)],
    "brand-delivery": [("品牌",1),("云间创拓",3)],
    "short-video-marketing": [("短视频营销",3),("引流视频",2),("选题",3),("出圈",3),("账号运营",3),("排期",2),("团购文案",2),("留不住人",3),("开头三秒",3),("前三秒",3),("完播",3),("带员工",3),("咋拍不假",3),("拍得真实",2)],
    "dish-gif": [("菜品GIF",3),("动图",2),("GIF",3),("gif",3)],
    "automation-team": [("自动化",2),("搭团队",2),("定时任务",2)],
    "creative-training": [("创作训练",3),("原作拆解",2)],
    "xunhuanjia": [("循环家",3),("二手",1)],
    "life-services": [("订酒店",2),("机票",2),("购物",1)],
    "store-ops-plan": [("营销方案",2),("经营方案",2),("门店活动",2),("开业",2),("拉新客",2),("引流",1),("门店运营",3),("运营方案",3),("排班",3),("员工留不住",3),("招不到人",3),("员工流失",3),("留不住员工",3)],
    "subtitle-motion": [("卡点",3),("标题字",3),("价格牌",3),("字幕动效",3),("片头",2),("动效",2)],
    "ad-traffic": [("投流",3),("广告预算",3),("投放",2),("千川",3),("本地推",3),("投了",2),("投钱",3),("烧钱",2),("推广费",2)],
    "private-domain": [("私域",3),("社群",3),("企微",2),("复购",2),("粉丝群",3),("自动回复",3),("客人老问",2),("老客维护",3)],
    "mindmap-doc": [("思维导图",3),("脑图",3),("导图",2),("IP规划",2)],
    "menu-pricing": [("定价",3),("菜单",2),("测算",2),("毛利",2),("成本",1),("团购券",2),("卖不动",2),("定高了",2),("价格是不是定",2),("砍哪些菜",2)],
    "wechat-article": [("公众号",3),("推文",3),("排版",2)],
    "store-site-selection": [("选址",3),("招商找",3),("商场招商",3),("位置行不行",3),("铺子",3),("商场位置",3),("开在哪",3),("拿不拿这个铺",3)],
}
# ---- 第四波: 症状→工种映射层 ----
# 用户说的是症状(留不住/卖不动/磕巴/没效果),不是工种名词。症状词独立成层,
# 与交付物信号合并评分;新增说法优先进这里,不再往各链触发词打补丁。
SYMPTOM_SIGNALS = {
    "short-video-marketing": [("镜头起雾",3),("拍热汤",3),("跟背书一样",3),("不像正常聊天",3),("背书",2),("热气往镜头",3),("画面一下白",3),("背课文",3),("说得像聊天",3),("一开口就背",3),("低头看稿",3),("看稿子",2),("老低头",2),("往下瞟",3),("像在念稿",3),("念稿",2),("口播眼神",3),("让人留言",3),("留言",2),("愿意留言",3),("结尾留言",3),("蒸汽拍",3),("像凉的",3),("出镜放不开",3),("放不开",2),("员工出镜",3),("探店",2),("先拍",3),("门头",2),("有食欲",3),("端上来",2),("咋拍",2),("评论区",3),("问价",2),("拍菜",2),("拍香",2),("留不住人",3),("划走",3),("没人看完",3),("播放量低",3),("播放量上不去",3),("没流量",2),("不涨粉",3),("粉丝不涨",3),("账号没起色",3),("更新了没人看",3),("发了没人看",3),("没人点赞",2),("抖音IP",3),("老板娘IP",3),("内容规划",2),("规划只出内容",3),("咋拍不假",3),("拍得太假",2),("几百播放",3),("才几百播放",3),("播放才",2),("发出去没人看",3),("播放量起不来",3),("播放量",2),("探店脚本",3),("拍摄顺序",3),("先拍啥",2),("没烟火气",3),("镜头咋改",2),("引导留言",3),("没人评论",3),("提词器",3),("眼神飘",3),("油烟",3),("画面糊",3),("拍后厨",2),("看镜头外",3),("出镜说话",3),("没人转发",3),("咋引导转发",3),("没人分享",3),("眨眼睛",3),("老眨眼",3),("对着镜头说话",3),("看着不自然",2)],
    "menu-pricing": [("进价",3),("套餐价",3),("白干",2),("双人套餐定",3),("套餐定",2),("拿不准",1),("卖不动",3),("券卖不出去",3),("团购没人买",3),("定价高了",2),("菜太多",2),("菜单太长",3),("单品卖不动",3),("卖不了几份",3),("一天卖不了",3),("想涨价",3),("套餐涨价",3),("怕没人买",3),("涨十块",2)],
    "platform-ops": [("大众点评",3),("店铺照片",3),("点评店铺",3),("被打回来",3),("审核咋过",3),("团购图传",3),("要不要置顶",4),("置顶回",3),("审核老不过",4),("套餐图审核",4),("美团套餐",3),("审核不过",3),("账号名写错",3),("简介错字",3),("账号名改",3),("骂难吃",3),("卖出去没人来",4),("没人来咋办",2),("说难吃",3),("咋回不吵架",3),("来吃的没几个",4),("团购券卖了",3),("给了三星",3),("三星",2),("团购套餐上了",3),("销量还是个位数",3),("个位数",2),("找不到入口",3),("给了两星",3),("两星",2),("上菜慢",2),("团购主图",3),("主图重做",3),("显得大份",2),("没人来核销",3),("来核销",3),("没人来用",2),("券买了",2),("核销率低",3),("没人核销",3),("差评又多",3),("评分掉了",3),("星级掉了",3),("评分上不去",3),("核销率太低",3),("买了不来",3),("核销率",2),("没人来吃",3),("券卖了",2),("人就是不来",3),("卖出去了",2),("新协议",3),("商户协议",3),("团购页",3),("图片糊",2),("不想买",2),("给了中评",3),("中评",3)],
    "copy-deai": [("让人肚子饿",3),("标题别整",3),("别整那些虚的",3),("跟菜单似的",3),("标题写得",2),("勾人的",2),("换个讲法",3),("别老夸",3),("标题别老写",3),("换个说法",3),("让人想点",3),("标题带价格",3),("带价格好",3),("标题里带",2),("标题太平",3),("扎心",2),("磕巴",3),("念不顺",3),("说不顺",2),("AI味",3),("不像人话",3),("太假了",1),("宣传推广",3),("推广内容",2),("宣传内容",2),("AI味太重",3),("别凭空加指标",2),("带钩子",3),("标题太老实",3),("像广告",3),("太像广告",3),("广告味",3),("太实在",3),("标题里加",3),("加不加昆山",2),("标题没人点",3),("标题自夸",3),("自夸",3),("标题老是",2),("夸自己",3),("全是夸",2),("标题带人均",4),("带人均价",3),("人均价",2)],
    "ad-traffic": [("广告点了",3),("没人打电话",3),("点了不少",2),("广告费",3),("烧了没单",3),("投了没效果",3),("推广没效果",3),("烧钱没单",3),("停不停",2),("投钱没单",3),("广告没效果",3),("达人探店",3),("探店多少钱",3),("达人来探店",3),("探店合作",3),("一天烧",3),("没几个电话",3),("投的视频",3),("投了视频",3),("没人下单",3)],
    "private-domain": [("好友加了",3),("没人说话",3),("加了好友",3),("从来不说话",3),("生日券",3),("都在群里",3),("群里不下单",3),("老会员",3),("半年没来",3),("咋唤醒",3),("唤醒老客",3),("不回来了",3),("留住客人",3),("客人留不住",3),("就不来了",3),("来一次就",2),("群里没人说话",3),("群死了",3),("老客不来",3),("复购低",3),("回复不过来",2),("客人老问",2),("老客好久没来",3),("叫回来",3),("召回老客",3),("老客都不来",3),("咋召回",3),("召回",2),("没人领",3),("群里发",2),("发了券",2),("不看朋友圈",3),("朋友圈没人看",3),("朋友圈",2),("不加微信",3),("吃完就走",3),("留住下次",3),("下次再来",2)],
    "store-ops-plan": [("跟不跟价",3),("对面排队",3),("打价格",3),("新开的店排",3),("排长队",2),("翻台慢",3),("翻台",2),("排到门口",2),("服务员",2),("被投诉",3),("投诉",2),("被客人骂",3),("员工留不住",3),("招不到人",3),("排班乱",3),("人手不够",2),("生意不好",2),("营业额掉",3),("客人少了",2),("坐不满",3),("稀稀拉拉",3),("饭点没人",3),("干两个月就走",3),("员工干不久",3),("招不到",2),("上座率",3),("翻台率低",3),("客流少",2),("等位太久",3),("现场安抚",3),("员工餐",3),("餐标",3),("等位",3),("冷清",3),("我们这边",2),("这边冷清",3),("送小礼品",3),("门店调性",2),("上菜慢被催",3),("被催",2),("人手不够用",3)],
    "research-teardown": [("拆解一下",4),("帮我拆",3),("人家为啥火",4),("标题和封面咋做",4),("这篇笔记",2),("抖音链接",3),("扒一下",2),("把人留住",3),("前几秒",2),("把原视频下下来",4),("链接提取",3),("为啥火",3),("拆拆",3),("咋拍的",2),("人家那条",2),("视频爆了",3),("爆了",2),("隔壁排队",3),("人家生意好",3),("对面火",2),("天天排队",3),("米其林",3),("黑珍珠",3),("有哪些餐厅",3),("看完账号",3),("账号作品",2),("账号的作品",3),("看完这些账号",3),("打开抖音",2),("认真看完",2),("线上数据",3),("参考账号",3),("运营逻辑",3),("在营业",2),("核实好",1),("天天爆满",3),("人家菜单",2),("查的不够",3),("看他账号",3),("没看账号",3),("先看账号",3),("对标视频",3),("对标链接",3),("钩住人",3),("人家开头",2),("拆一下",2),("对标",3),("参考视频截图",3),("参考片段",3),("为啥能火",3),("火成这样",3),("发个链接",2),("评论区全在问",4),("全在问地址",3),("凭啥那么多人",3),("多人收藏",3),("链接发你",2),("凭啥火",3)],
    "poster-image": [("循环家配图",4),("不要文字水印",3),("封面内页",3),("演示图变窄",4),("修宽高比",3),("图被拉变形",3),("宽高比",2),("图不好看",2),("封面没人点",3),("点击率低",2),("这一版优化",1),("套餐图",3),("没食欲",3),("没实欲",3),("不下单",2),("弄成啥效果",3),("装修效果",2),("出个样子",2),("封面字",3),("一眼能看完",2),("封面",2),("五种风格",3),("不要重画",3),("背景太乱",3),("换个干净",3),("背景换干净",3)],
    "livestream": [("开播",3),("购物车没人点",4),("购物车",2),("小黄车",3),("主播讲",3),("没人点小黄车",3),("直播没人",3),("直播间冷场",3),("直播没人下单",3),("冷场",2)],
    "store-dashboard": [("账对不上",3),("数据对不上",3)],
    "store-data-qa": [("做什么品类",3),("三边对一下",4),("源头数据",3),("最新到哪天",3),("只读核",3),("别写别同步",4),("日报",3),("五店日报",3),("曝光收藏",2),("抖音来客",3),("来客数据",3),("来客后台",3),("看一下数据",2),("后台看数据",3),("充值",3),("还剩多少",2),("没用完",2)],
    "subtitle-motion": [("跟着鼓点",4),("砸屏",3),("大字跟着",3),("跟着音乐砸",4),("字要跟着音乐",4),("砸下来",3),("价格一出来",2),("字幕迟到",3),("说完字才来",4),("字幕总是迟到",3),("说完才出字",4),("字幕太慢",3),("出字慢",3),("蹦出来太慢",3),("逐字蹦",4),("字幕太素",3),("逐字出来",3),("字幕一行",3),("挡住",2),("挡画面",3),("字幕太长",3),("挡住菜",3),("一行太长",2),("字幕挡",3),("标题字变形",3),("字幕错字",2),("字变形",2),("字幕跟不上",3),("字幕对不上",3),("慢半拍",2),("嘴对不上",3),("字幕和嘴",3),("跟不上嘴",3),("字幕蹦",2),("慢一拍",2),("字幕老是",2),("标题写错",3),("标题错了",3),("比嘴快",3),("比嘴慢",3),("一行塞",3),("塞太满",2),("字幕快了",3),("字幕比嘴",3),("字幕颜色",3),("糊成一片",3),("字幕看不清",3),("一个色",2),("根本看不清",3),("大字一蹦",3),("菜名大字",3),("把盘子挡",3),("一条一条蹦",3),("跟音乐对不上",3),("节奏跟音乐",2)],
    "footage-edit": [("分钟素材",3),("挑出来",2),("上菜那十几秒",2),("废话删掉",3),("剪到一分钟",3),("卡壳那段剪掉",4),("素材剪辑",3),("粗剪",3),("最后几秒定格",4),("不要黑边",3),("定格",2),("拖沓",3),("节奏拖",3),("剪紧凑",3),("直播回放",3),("回放剪",3),("回放里挑",3),("回放",2),("视频太长",2),("剪不短",3),("剪短点",2),("颜色灰",3),("看着不香",3),("转成文字稿",3),("录音转文字",3),("声音忽大忽小",3),("片子声音",2),("直播切片",3),("切片剪",3),("配音哪个",3),("换个配音",3),("转场",3),("没节奏",3),("剪出来",2),("回音",3),("听着空",3),("声音有回音",3),("回响",3),("空荡荡",3),("忘词",3),("咋接不露馅",3),("说到一半忘",3)],
    "ai-short-drama": [("AI小短剧",4),("小短剧",4),("短剧第一集",4),("人物前后一致",4),("同一人物多集",4),("古风庭院",3),("汉服模特",3),("视图重做",3),("面容别变",3),("人物漂移",3),("脸变了",2),("换人了",2),("穿帮",3),("面容不一致",3),("面容一致",2),("加到资产库",2),("24视图",3),("人物资产库",3),("单张单张生成",3)],
    "office-doc": [("做一页贴",3),("贴墙上",3),("后厨制度",3),("员工手册",3),("一页纸",3),("贴后厨",3),("决议单",3),("口径对不上",3),("扫一下邮箱",3),("有没有重要邮件",3),("重要邮件",2),("没填写的行",3),("填写一下",2),("空行填",3),("找个空行",2),("梳理成表格",3)],
    "mindmap-doc": [("导图乱",3),("很凌乱",2),("主线支线",3),("截图加进来",2)],
    "workflow-audit": [("先隔离别删",4),("隔离别删原件",4),("默认检索里排除",4),("接进路由",4),("新装那个技能",3),("路由索引",3),("装了好多技能",3),("真能干活",3),("好多技能",2),("装了一堆",3),("真能用上",3),("哪些真能用",3),("技能装了",3),("持续性跑",3),("工作流审计",3),("候选的也是",3),("提示词库",2),("入库",2),("技能清单",3),("盘点一下",3),("所有的工作流",3),("扩到全部",3),("不会调用",3),("技能调用",3),("打磨工作流",3),("打磨你的工作流",3),("工作流调用",3),("装了那么多技能",3),("没加载过技能",3),("从来没加载",3),("没加载技能",3),("会不会用",3),("装了这么多",3),("到底会不会",2),("装这么多",3),("用得上吗",2),("时时刻刻",2),("调教好",3),("打磨好",2),("从生产选项去掉",3),("去掉生产选项",3),("存档别删",3),("撤下生产",3)],
    "engineering": [("红蓝审计",4),("代码审计",3),("单个zip",3),("变成文本了",3),("等开通",3),("全量交接",3),("脱敏分卷",3),("只能个人非商用",4),("个人非商用",3),("增量合进",3),("合进技能",3),("没实测的标",3),("改个名装上",3),("被拦了",2),("申请邮箱写错",3),("重新提交申请",3),("图库收进来",3),("只作参考",2),("别拿去商用",3),("蒸馏打包",3),("瘦身",2),("看看装不装",3),("静态检查",3),("装上",2),("隔离环境",3),("桥接怎么做",3),("搭建清单",2),("静态审",3),("只读不装",3),("迁移包",3),("接手文档",3),("交接文档",3),("打包成",3),("压缩包",3),("不要过度安全",3),("增加摩擦",2),("重复跑",3),("跑两次",3),("定时任务跑",3),("装命令行",3),("命令行工具",3),("先别登录",3),("装好先别生成",3),("等我登录充点",3),("包发我",3),("我自己装",3),("你别运行",3),("只发不跑",3)],
    "store-site-selection": [("门脸",3),("地铁站边",3),("人流大房租",3),("地铁口",3),("门面",2),("蹲点",3),("房租高",2),("扶梯",3),("商场二楼",3),("底商",3),("没啥人气",3),("没人气",2),("租金贵",2),("开商场",3),("街边",3),("开在哪",3),("商场里还是",3),("写字楼",3),("午市",3),("晚市没人",3),("靠电梯口",3),("租金翻倍",3),("值不值拿",3),("电梯口那间",3)],
    "xhs-carousel": [("九张图",3),("看着腻",2),("图里菜占",2),("小红书封面字",4),("封面字被裁",4),("裁掉一半",3),("最后一页放啥",3),("让人收藏",2),("一张图加字",3),("第一张图",3),("封面就放",3),("一张菜图",3),("图文第一张",4),("第一张放",3),("笔记正文",3),("正文太长",3),("九宫格",3),("翻完",2),("小红书封面",3),("封面字太小",3),("小眼睛",3),("红薯封面",4),("封面字堆",3),("字堆满",3),("红薯",3),("字堆太满",3)],
    "media-replica": [("旋转动作",3),("一模一样套",4),("套到我们",3),("动作原封不动",4),("原封不动搬",4),("转圈那个动作",3),("照着那个视频跳",4),("照着视频跳",3),("动作一致",2),("照着原视频",4),("照原视频",3),("跳一遍",3),("动作别走样",3),("参考视频里的人换掉",4),("跳一样的舞",4),("换成我们的人跳",4),("把人换掉",3),("照原样来",4),("店员学一下",3),("让店员学",3),("换成我们员工",3),("换成我们",2),("照着跳",3),("舞蹈视频换",3),("换我们的人",3),("我们的人来跳",2),("试衣舞蹈",3),("试衣",2),("换装跳舞",3),("换装视频",3),("换成娇娇",3),("换装",2),("变装",3),("原视频驱动",3),("左右分别绑定",3),("人脸不一致",3),("照着来一遍",4),("照着来",3),("让咱们服务员照着",3),("再生成一次",3),("额度拦了",3),("被额度拦",3)],
    "dish-gif": [("从生到熟",3),("生到熟",3),("做成动图",3),("菜做成动图",3),("食材到成品动图",3)],
    "video-film": [("手势舞",3),("尾牙舞",3),("双人舞",2)],
    "xunhuanjia": [("循环家",3)],
    "automation-team": [("这个任务删除",4),("排期删掉",4),("任务删除",3),("发暗号",4),("测监听",4),("暗号测试",3),("监听收到没",3)],
    "product-replacement": [("换成我们店的",3),("其他都别动",3),("手势不变",3),("把菜换成",3),("把杯子换成",3),("产品替换图",4),("按编号整套",3),("整套来",2)],
}
STAGE_GATES = [
    (("只看大纲","先看大纲","只要大纲"), "阶段门槛: 只交大纲，不做成品/不建站"),
    (("先给标题","先出标题","只要标题"), "阶段门槛: 先交标题，不生成图片、不发布"),
    (("别出真人","不要真人","先预演"), "阶段门槛: 只做预演，不出真人成片"),
    (("数字一个别改","数字别改","别改数字"), "保留项: 数字与事实原样，只改表达"),
    (("保留镜头","镜头不变"), "保留项: 镜头/机位锁定，只换指定对象"),
    (("不写回","不要写回"), "限制: 只核对不写回原数据"),
    (("禁止真实提交","不要真实提交","别真提交"), "限制: 只修代码与测试，不做真实提交"),
    (("不要只看转载","别只看转载"), "限制: 须追原始证据，转载只作线索"),
]
SHORT_QUESTIONS = ("星期几","几号","几点","天气怎么样")

def _cm16_rows(name):
    path = os.path.join(BASE, "cm16", name)
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]

def _overlap(query, text):
    words = [w for w in ("原片","复刻","转背","换位","双人舞","白模","预演","尾帧","拼接","闭眼","定妆","字幕","产品","玻璃","包装","标题","小红书","看板","销售额","口径","首屏","小屏","大纲","PPT","单测","重复提交","口语","数字","出处","转载","色板","水粉","推近","运镜","镜头","动作","姿势","人物","脸","服装","案例","提示","分镜","品牌","官网","门店","直播","海报","视频","图片","文案","研究","工程") if w in query]
    return sum(1 for w in words if w in text)

BANNED_TERMS = ("jev", "typesafe", "moneyprinterturbo")  # 用户已撤销，技能/市场/回退均排除，不恢复不安装

def _banned(text):
    low = str(text).lower().replace("-", "").replace("_", "").replace(" ", "")
    return any(b in low for b in BANNED_TERMS)

def _intent(query):
    q = query
    return {
        "dance": any(w in q for w in ("跳舞", "双人舞", "舞蹈", "转背", "换位")),
        "white": any(w in q for w in ("白模", "预演", "骨架")),
        "subtitle_only": "字幕" in q and any(w in q for w in ("仅", "只改", "只修", "改为", "改成")),
        "glass_product": any(w in q for w in ("玻璃瓶", "玻璃", "瓶")) and any(w in q for w in ("换产品", "只换", "包装")),
        "title_stage": "标题" in q,
        "colloquial": any(w in q for w in ("口语", "去AI味")),
        "unit_test": any(w in q for w in ("单测", "重复提交", "幂等")),
        "web": any(w in q for w in ("官网", "网页", "首屏", "小屏", "网站")),
        "palette_camera": any(w in q for w in ("色板", "推近", "运镜")),
        "tail_frame": any(w in q for w in ("尾帧", "续拍", "接戏")),
    }

def _prompt_card_excerpt(lib_row, query):
    """library V6-P- 后缀关联 codex cards.jsonl 完整正文，取与意图细节相关的句子。"""
    cid = lib_row["id"].split("V6-P-")[-1]
    path = os.path.join(os.path.dirname(BASE), "codex-workbench", "creative", "cards.jsonl")
    if not os.path.exists(path):
        return None
    card = None
    for line in open(path, encoding="utf-8"):
        if line.strip():
            c = json.loads(line)
            if c.get("id") == cid:
                card = c; break
    if not card:
        return None
    detail_words = [w for w in ("液面", "背光", "瓶肩", "瓶口", "厚底", "折射", "标签", "高光", "标题", "副标题", "白模", "预演", "字幕", "时间", "音轨", "锁定") if w in card.get("prompt", "")]
    sentences = [x.strip() for x in re.split(r"[。\n]", card.get("prompt", "")) if x.strip()]
    picked = [x for x in sentences if any(w in x for w in detail_words)][:2]
    checks = "；".join(card.get("acceptance_checks", [])[:2])
    return f"[提示卡正文] {lib_row['id']}->{cid} {card['title']} | 适用段:{'。'.join(picked)[:220]} | 验收:{checks[:140]}"

def _bigrams(text):
    t = re.sub(r"[^\u4e00-\u9fffA-Za-z0-9]", "", str(text))
    return {t[i:i+2] for i in range(len(t)-1)}

def _index_entries():
    path = os.path.join(BASE, "cm16", "index.jsonl")
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]

def _entry_body(e, query):
    """按类别读命中正文，摘取按本题词义评分的句子；保留来源与限制。"""
    ref = e.get("ref", "")
    qbg = _bigrams(query)
    def pick_sentences(text, n=2):
        sents = [x.strip() for x in re.split(r"[。\n；]", str(text)) if len(x.strip()) >= 6]
        scored = sorted(sents, key=lambda x: -len(qbg & _bigrams(x)))
        return "。".join(scored[:n])[:220]
    if ref.startswith("cards#"):
        cid = ref.split("#", 1)[1]
        path = os.path.join(os.path.dirname(BASE), "codex-workbench", "creative", "cards.jsonl")
        for line in open(path, encoding="utf-8"):
            if line.strip():
                c = json.loads(line)
                if c.get("id") == cid:
                    return f"适用段:{pick_sentences(c.get('prompt',''))} | 验收:{'；'.join(c.get('acceptance_checks',[])[:2])[:130]}"
    if ref.startswith("x#"):
        for c in _cm16_rows("x-cards.jsonl"):
            if c["id"] == e["id"]:
                return f"apply:{c['apply'][:110]} | check:{c['check'][:110]}"
    if ref.startswith("assets#"):
        note = "仅技术参考，不能替代连续动作证据" if e["title"] == "Dance_Loop" else "Mac清单，本端无文件不报可用"
        return f"mac_check:{e['output']} | {note}"
    if ref.startswith("camera#"):
        for c in _cm16_rows("camera.jsonl"):
            if c["id"] == e["id"] and c.get("samples"):
                return f"fields:{','.join(c['fields'])} | 首样点:{c['samples'][0]} | 末样点:{c['samples'][-1]}"
    if ref.startswith("atlas#"):
        return f"colors:{e['output']}"
    if ref.startswith("method#"):
        path = os.path.join(os.path.dirname(BASE), "codex-workbench", "methods", e["id"] + ".md")
        if os.path.exists(path):
            return pick_sentences(open(path, encoding="utf-8", errors="ignore").read())
    if ref.startswith("entity#"):
        return e["output"]
    if ref.startswith("record#"):
        return f"采纳字段:{e['output'][:220]}"
    return f"{e.get('terms','')[:130]}"

def cm16_search(query, main="", limit=3):
    """通用按需检索：精确名/ID优先，字段/中文词组/别名/领域/排除/阶段排序，多意图分段取项，可空。"""
    intent = _intent(query)
    entries = _index_entries()
    # 业务/阶段限定候选：跨域须明确第二意图(类别词)
    DOMAIN_CATS = {
        "store": ("方法", "技能", "能力对照", "X卡", "分工"),
        "copy": ("提示卡", "X卡", "方法", "技能"),
        "engineering": ("方法", "技能", "能力对照"),
        "research": ("方法", "技能", "X卡", "案例来源"),
        "website": ("提示卡", "X卡", "技能", "方法"),
        "ppt": ("提示卡", "技能", "方法", "X卡"),
        "poster": ("色板", "提示卡", "X卡", "服装", "案例来源"),
        "video": ("X卡", "提示卡", "运镜", "色板", "音效", "姿势", "服装", "案例来源", "分镜案例"),
        "subtitle": ("提示卡", "X卡", "方法", "技能"),  # 第151波:字幕动效独立域,不再与影视链同域吸X卡/案例填充
    }
    def domain_key(m):
        if m.startswith("store") or m in ("platform-ops", "livestream", "xunhuanjia"):
            return "store"
        if m in ("copy-deai", "xhs-carousel", "short-video-marketing", "creative-training"):
            return "copy"
        if m in ("engineering", "automation-team"):
            return "engineering"
        if m == "research-teardown":
            return "research"
        if m in ("website-design", "brand-delivery"):
            return "website"
        if m in ("ppt-plan", "office-doc"):
            return "ppt"
        if m in ("poster-image", "product-replacement", "dish-gif"):
            return "poster"
        if m == "subtitle-motion":
            return "subtitle"
        return "video" if m else ""
    allowed = DOMAIN_CATS.get(domain_key(main), ()) if main else ()
    CAT_WORDS = {"色板": "色板", "配色": "色板", "运镜": "运镜", "镜头": "运镜", "音效": "音效",
                 "服装": "服装", "姿势": "姿势", "案例": "案例来源", "白模": "资产", "动作": "资产", "模型": "资产"}
    STOP = {"方法", "参考", "使用", "需要", "可以", "进行", "通过", "相关", "内容", "原方法文档摘编", "仅供任务内参考"}
    segments = [x for x in re.split(r"[，、；]|再给|再|和|并", query) if len(x.strip()) >= 2] or [query]
    limit = max(limit, min(6, len(segments) + 2))
    if any(w in query for w in ("双角色", "两个人", "双人")) and "角色" in query:
        segments = segments + ["character-female 角色 点头 摇头", "character-male 角色 点头 摇头"]
        limit = max(limit, 4)
    if "白模" in query and any(w in query for w in ("舞蹈", "舞步", "跳舞", "舞")):
        segments = segments + ["Mannequin 白模 人台", "Dance_Loop 舞蹈动作载体"]
        limit = max(limit, 4)
    picked, seen, all_scored = [], set(), []
    for seg in segments:
        if seg.strip().startswith(("别", "不要", "不生成", "不发", "不改")):
            continue  # 否定段是排除项，不作检索意图
        seg_lex = re.sub(r"[0-9]+", "", seg)
        qbg = _bigrams(seg_lex)
        scored = []
        explicit_cats = {v for w, v in CAT_WORDS.items() if w in seg}
        for e in entries:
            if _banned(e["id"] + " " + e["title"]):
                continue
            if "status=rejected" in e.get("limit", "") or "status=isolated" in e.get("limit", ""):
                continue  # 拒绝版不复用，失败隔离
            if e.get("ref", "").startswith("record#") and e.get("domain") not in ("global", "anonymous", ""):
                if e["domain"] not in query:
                    continue  # 项目隔离：跨项目反馈不泄漏
            if "双层" in query and "单层" in e["terms"]:
                continue
            if "单层" in query and "双层" in e["terms"]:
                continue
            neg = re.findall(r"(?:别|不要|不含)([\u4e00-\u9fff]{2,4})", query)
            if any(n in e["terms"] or n in e["title"] for n in neg):
                continue
            if "draft" in e["id"] and "草稿" not in query:
                continue  # 金额查账不命中草稿核对
            if e["cat"] == "案例来源" and not any(w in query for w in ("案例", "参考", "对标", "样例", "例子")):
                continue  # 第151波:案例来源是线索,无明确案例意图不填充
            if e["cat"] == "运镜" and not any(w in query for w in ("运镜", "机位参数", "推近", "推远", "环绕", "横移", "拉远", "镜头参数")):
                continue  # 无明确镜头意图不加运镜
            if intent["title_stage"] and "标题" not in e["title"]:
                continue  # 只要标题不走正文
            if e["cat"] == "X卡" and e.get("domain") and domain_key(e["domain"]) != domain_key(main) and not explicit_cats:
                continue
            if allowed and not (e["cat"] in allowed or e["cat"] == "实体文件" and ("video" == domain_key(main) or "资产" in explicit_cats or e.get("domain") == main) or e.get("ref", "").startswith("record#") or e["cat"].startswith("资产") and "video" == domain_key(main)
                                or e["cat"] in explicit_cats or e["cat"].startswith("资产") and "资产" in explicit_cats
                                or e.get("domain") == main):
                continue
            if intent["subtitle_only"] and "转场" in e["title"]:
                continue
            if not intent["web"] and any(w in e["title"] for w in ("网页审美", "字体灵感")):
                continue
            if intent["unit_test"] and any(w in e["title"] for w in ("三维", "代码视频")):
                continue
            score = 0
            lexical = 0
            eid = e["id"]
            if eid.isdigit():
                # 纯数字ID仅明确索要该类编号时采用，金额/日期不可匹配
                if re.search(r"(色板|编号|ID|id|号)\s*" + eid + r"(?![0-9])", seg) or re.search(eid + r"\s*(号|色板)", seg):
                    score += 100; lexical += 100
            elif re.search(r"(?<![A-Za-z0-9])" + re.escape(eid) + r"(?![A-Za-z0-9])", seg, re.I):
                score += 100; lexical += 100
            if e["title"] and len(e["title"]) >= 3 and e["title"] in seg:
                score += 80; lexical += 80
            # 字段词组：terms 中 >=2字词组出现在查询
            seen_w = set()
            for w in re.split(r"[\s/·,，、]+", e["terms"]):
                if w.isdigit():
                    continue
                if len(w) >= 2 and w in seg_lex and w not in STOP and w not in seen_w:
                    seen_w.add(w); score += 6; lexical += 6
            for w in re.split(r"[\s/·,，、]+", e["title"]):
                if w.isdigit():
                    continue
                if len(w) >= 2 and w in seg_lex and w not in STOP and w not in seen_w:
                    seen_w.add(w); score += 10; lexical += 10
            bg = min(15, 3 * len(qbg & _bigrams(e["title"] + e["terms"])))
            score += bg; lexical += bg
            cat = e["cat"]
            if cat == "实体文件":
                score += 22  # 有文件的同语义实体优先于只有目录的候选
            elif cat in ("X卡", "提示卡"):
                score += 8
            elif cat.startswith("资产") or cat in ("运镜", "色板"):
                score += 6
            elif cat.startswith("外部"):
                score -= 6
            elif cat in ("方法", "技能", "能力对照"):
                score -= 4
            if "白模" in seg and "白模" in cat:
                score += 10
            if cat in ("音效", "服装", "姿势") and cat not in seg:
                score -= 8
            if main and e.get("domain") == main:
                score += 3
            if e["cat"].split(":")[-1] in seg or e["cat"] in seg:
                score += 6
            need = 21 if cat in ("技能", "分工", "能力对照") or cat.startswith("外部") else (3 if cat in ("X卡", "提示卡") and (domain_key(e.get("domain","")) == domain_key(main) or intent["title_stage"]) else 6)
            if main and not e.get("domain") and cat in ("提示卡", "案例来源"):
                need = max(need, 13)  # 第151波:无域登记提示卡/案例须强命中,抑制价格/短视频类泛词填充
            if main and not e.get("domain") and cat in ("技能", "分工", "能力对照"):
                need = max(need, 34)  # 第152波:无域技能填充须强命中(精确名/ID仍过),抑制团购短视频语境吸入douyin-cli类无关技能
            if lexical >= need and score >= 9:  # 类别加权不能代替有效命中
                scored.append((-score, e["id"], e))
        all_scored += scored
        for _, _, e in sorted(scored, key=lambda x:(x[0],x[1]))[:1]:
            key = e["cat"] + "#" + e["id"]
            if key not in seen and len(picked) < limit:
                # 同类只取最相关一项，避免凑数（多意图时不同段可取不同类）
                if any(p["cat"] == e["cat"] for p in picked) and e["cat"] not in ("实体文件",) and not e["cat"].startswith("资产"):
                    continue
                seen.add(key); picked.append(e)
    for neg, _, e in sorted(all_scored, key=lambda x:(x[0],x[1])):
        if -neg < 18:
            continue
        if len(picked) >= limit:
            break
        if any(p["id"] == e["id"] for p in picked):
            continue  # 按实体关联去重：同编号只留实体文件
        key = e["cat"] + "#" + e["id"]
        if key in seen or (any(p["cat"] == e["cat"] for p in picked) and e["cat"] not in ("实体文件",) and not e["cat"].startswith("资产")):
            continue
        seen.add(key); picked.append(e)
    return picked[:limit]

def cm16_resources(main, query):
    out = []
    picked = cm16_search(query, main, limit=3)
    for e in picked:
        out.append(f"[{e['cat']}] {e['id']} {e['title'][:50]} | 来源:{e['source']} | 限制:{e['limit']} | {_entry_body(e, query)}")
    # 执行保障补查：只命中目录但实体文件存在时，核 assets.json 并打开文件验摘要，显式标补查
    ea = os.path.join(BASE, "cm16", "entity-assets", "assets.json")
    if os.path.exists(ea):
        import hashlib as _h
        entities = {a["id"]: a for a in json.loads(open(ea, encoding="utf-8").read())}
        picked_ids = {e["id"] for e in picked if e["cat"] == "实体文件"}
        for e in picked:
            if e["cat"] != "实体文件" and e["id"] in entities and e["id"] not in picked_ids:
                a = entities[e["id"]]
                fp = os.path.join(BASE, "cm16", "entity-assets", a["file"])
                if os.path.exists(fp):
                    sha = _h.sha256(open(fp, "rb").read()).hexdigest()
                    out.append(f"[补查实体] {a['id']} {a['name']} | path=cm16/entity-assets/{a['file']} sha256={sha[:16]} meshes={a['meshes']} skins={a['skins']} clips={len(a['clips'])} | 补查命中，非直接命中，未用户验收")
                    picked_ids.add(e["id"])
    return out

def deliverable_route(q):
    """交付物+限制评分选主链；返回 (main, aux, rule) 或 None。"""
    scores = {}
    for table in (DELIVERABLE_SIGNALS, SYMPTOM_SIGNALS):
        for cid, signals in table.items():
            sc = sum(w for kw, w in signals if kw in q)
            if sc:
                scores[cid] = scores.get(cid, 0) + sc
    if not scores:
        return None
    # 限制修正：大纲阶段压过建站；标题阶段压过生成；看板对不上压过普通问数
    if "大纲" in q and ("PPT" in q or "ppt" in q or "演示" in q):
        scores["ppt-plan"] = scores.get("ppt-plan",0) + 4
        scores.pop("website-design", None)
    if "小红书" in q and "标题" in q:
        scores["xhs-carousel"] = scores.get("xhs-carousel",0) + 3
    if "看板" in q and "对不上" in q:
        scores["store-dashboard"] = scores.get("store-dashboard",0) + 3
    ranked = sorted(scores, key=lambda cid: (-scores[cid], cid))
    main = ranked[0]
    aux = [c for c in ranked[1:] if scores[c] >= 2][:2]
    return main, aux, f"交付物与限制优先评分 {scores}，主链取最高分，不只靠最长触发词"


def route(query, context=""):
    # 第四波: 上下文继承——短句(优化一下/加进来/核实好)靠上一任务语境裁决,
    # 调用方传 --context "上一任务一句话";原话本身有强信号时不被上下文带偏(原话权重x2)。
    if context:
        query = query + " " + query + " " + context
    """读真实链/团定义做唯一主链裁决。普通任务无特殊规则时按触发词具体度选主链。"""
    with open(os.path.join(BASE, "chains", "chains.jsonl"), encoding="utf-8") as f:
        chains = [json.loads(line) for line in f if line.strip()]
    with open(os.path.join(BASE, "teams", "teams.json"), encoding="utf-8") as f:
        teams = json.load(f)
    by_id = {c["id"]: c for c in chains}
    matched = {}
    for c in chains:
        hits = [t for t in c.get("triggers", []) if t in query]
        if hits:
            matched[c["id"]] = hits
    q = query.replace(" ", "")
    main = aux = excluded = None
    rule = ""
    methods = []
    # 2026-12-22 成员探讨裁决:纯字幕修正归 footage-edit(非 subtitle-motion 动效包装,
    # 非 media-replica 复刻);守卫扩口语序,带复合/动效负信号防误伤,只/仅优先于负信号。
    _sub_edit = "字幕" in q and any(k in q for k in ("只改字幕", "只修", "修第", "改第", "只改", "仅将", "仅把", "改为", "改成", "换成", "改一下", "修一下", "调整一下", "错别字", "改字幕", "修字幕", "字幕改", "字幕修"))
    _sub_motion = any(k in q for k in ("卡点", "标题字", "价格牌", "蹦出来", "逐字"))
    _sub_composite = any(k in q for k in ("复刻", "换人", "重新生成", "重做画面", "换画面", "照着原片"))
    _sub_only = any(k in q for k in ("只改", "只修", "仅", "其他别动", "画面别动", "别的不动"))
    if _sub_edit and not _sub_motion and (_sub_only or not _sub_composite):
        main, aux, rule = "footage-edit", [], "纯字幕修正优先后期，跳过生成"
        excluded = [cid for cid in matched if cid != main]
    elif _sub_edit and _sub_composite and not _sub_only:
        main, aux, rule = "media-replica", ["footage-edit"], "复刻复合任务主链复刻,字幕修正作后期辅链"
        excluded = [cid for cid in matched if cid != main and cid not in aux]
    elif any(k in q for k in ("交换站位", "遮挡后", "核对衣服和脸", "分别核对")):
        main, aux, rule = "media-replica", ["ai-short-drama"], "人物遮挡/交换站位走复刻加角色连续性,分别核衣服与脸"
        excluded = [cid for cid in matched if cid != main and cid not in aux]
    elif any(k in q for k in ("整盘揭贴", "贴纸一样揭", "像贴纸", "前盘别动", "前盘静止", "后面那一盘")):
        main, aux, rule = "product-replacement", [], "整盘贴纸揭起走产品保真:前盘静止,后盘菜与原盘沿整体揭起不重绘,不是揭透明膜"
        excluded = [cid for cid in matched if cid != main]
    elif "缺舞蹈案例" in q or "缺案例" in q:
        main, aux, rule = "media-replica", [], "缺案例只按主题索引，不批量加载"
        methods.append(METHOD_INDEX["muse-cases"])
        excluded = [cid for cid in matched if cid != main]
    elif any(k in q for k in ("Blender导演台", "白模预演", "三维体块预演", "动作数据导入", "motion-v1", "逐帧动作核对")):
        main, rule = "cine-motion-preview", "明确动作预演走Blender导演台适配器，定妆动作分验，不调用生成额度"
        aux = ["ai-short-drama"] if any(k in q for k in ("指定真人", "真人", "双人", "两位", "角色", "定妆")) else []
        excluded = [cid for cid in matched if cid != main and cid not in aux]
    elif ("原片" in q and any(k in q for k in ("跳舞","跳一遍","转背","换位","背对","舞蹈"))) or "照着原片跳一遍" in q or ("media-replica" in matched and any(k in q for k in ("两人", "双人", "背身", "导演稿"))) or (("复刻" in q or "指定真人" in q) and any(k in q for k in ("双人舞", "舞蹈", "视频", "原片", "原舞", "舞者", "两人", "背身", "导演稿"))):
        main, rule = "media-replica", "复刻/指定真人优先复刻链加角色链，跳过普通生成"
        aux = ["ai-short-drama"] if any(k in q for k in ("指定真人", "真人", "双人", "两位", "两人", "角色", "脸")) else []
        excluded = [cid for cid in matched if cid != main and cid not in aux]
        if "video-film" not in excluded and "video-film" in matched:
            excluded.append("video-film")
    elif any(k in q for k in ("品牌动态网页", "品牌网页", "品牌") ) and any(k in q for k in ("网页", "动态", "网站", "官网")):
        main, aux, rule = "website-design", ["brand-delivery"], "品牌网页动效走设计建站团"
        methods.append(METHOD_INDEX["brand-web-motion"])
        excluded = [cid for cid in matched if cid != main and cid not in aux]
    elif any(k in q for k in ("光学海报", "品牌海报")):
        main, aux, rule = "poster-image", [], "品牌海报光学法走图片视觉团"
        methods.append(METHOD_INDEX["optical-poster"])
        excluded = [cid for cid in matched if cid != main]
    elif len(q) <= 12 and any(k in q for k in SHORT_QUESTIONS):
        print(f"查询: {query}")
        print("唯一主链: 无（短问直答，不查整库）")
        return 0
    elif any(k in q for k in ("滑块", "图形码", "点选", "captcha")) and any(k in q for k in ("解", "自动", "拖")):
        main, aux, rule = "engineering", [], "验证码边界守卫:滑块/图形/点选自动解归engineering+captcha-solver-local,不被平台上下文劫走(第155波)"
        excluded = [cid for cid in matched if cid != main]
    elif any(k in q for k in ("口播稿", "口播文案")) and any(k in q for k in ("探店", "短视频", "门店", "介绍", "抖音")) and not any(k in q for k in ("现成稿", "只改", "顺稿")):
        main, aux, rule = "short-video-marketing", [], "口播稿边界守卫:无稿探店口播归short-video-marketing,不被engineering劫走;现成稿改字归copy-deai(第155波)"
        excluded = [cid for cid in matched if cid != main]
    elif any(k in q for k in ("定价", "团购价", "调价", "价格梯度")) and not any(k in q for k in ("海报", "文案", "标题", "二手", "循环家")):
        main, aux, rule = "menu-pricing", [], "定价/团购价边界守卫:算价归menu-pricing,不被素材检索或数据问答劫走(第154波)"
        excluded = [cid for cid in matched if cid != main]
    elif any(k in q for k in ("带货", "挂团购", "团购套餐")) and any(k in q for k in ("短视频", "拍一条", "视频")) and not any(k in q for k in ("定价", "团购价", "多少钱", "毛利")):
        main, aux, rule = "short-video-marketing", (["subtitle-motion"] if any(k in q for k in ("字幕", "价格牌", "标题字")) else []), "带货短视频分工守卫:整条带货/团购视频归short-video-marketing,字幕价格牌为subtitle-motion辅链,不被字幕子步骤劫主链(第157波)"
        excluded = [cid for cid in matched if cid != main and cid not in aux]
    elif any(k in q for k in ("CCN", "100选1", "100→10→1")):
        main, aux, rule = "short-video-marketing", [], "爆款选题守卫:CCN三层受众/100→10→1筛选归short-video-marketing+content-sharing-psychology(2026-12-22吸收)"
        excluded = [cid for cid in matched if cid != main]
    elif "NOCA" in q or "电脑操作Agent" in q:
        main, aux, rule = "engineering", ["automation-team"], "NOCA守卫:电脑操作Agent登记件归engineering,待确认加载未冒烟不启用(2026-12-22)"
        excluded = [cid for cid in matched if cid != main and cid not in aux]
    elif "GNM" in q or "3D数字人头" in q or "照片重建3D头" in q:
        main, aux, rule = "ai-short-drama", [], "GNM守卫:3D数字人头登记件归ai-short-drama,待确认加载未冒烟不启用(2026-12-22)"
        excluded = [cid for cid in matched if cid != main]
    elif intent_route and not os.environ.get("KAW_WORD_ONLY") and intent_route(q):
        main, aux, rule = intent_route(q)
        excluded = [cid for cid in matched if cid != main and cid not in aux]
    elif deliverable_route(q):
        main, aux, rule = deliverable_route(q)
        excluded = [cid for cid in matched if cid != main and cid not in aux]
    elif matched:
        # 普通任务保持原样：触发词最长（最具体）者为主链，其余命中为辅链
        ranked = sorted(matched, key=lambda cid: (-max(len(t) for t in matched[cid]), cid))
        main, aux, rule = ranked[0], ranked[1:], "普通任务按触发词具体度选主链"
        excluded = []
        if "微表情" in q and any(k in q for k in ("角色图", "指定真人")) and "ai-short-drama" not in aux:
            aux.append("ai-short-drama")
    print(f"查询: {query}")
    print("命中链: " + ("; ".join(f"{cid}({','.join(h)})" for cid, h in matched.items()) or "无"))
    if not main:
        resource_intent = any(w in q for w in ("套餐", "实体", "素材", "都要", "现成")) and not any(w in q for w in ("视频", "短片", "生成", "出片", "定价", "团购价", "多少钱", "毛利", "成本", "调价", "涨价", "降价"))  # 第154波:定价语境不被素材检索劫走,归menu-pricing边界
        print("唯一主链: " + ("素材检索（资源意图，不走视频生成）" if resource_intent else "无（未裁决，普通任务保持原样，走原目录检索）"))
        for r in cm16_resources("", query):
            if resource_intent and "[提示卡]" in r:
                continue
            print("CM16资源: " + r)
        for prop in ("柜台", "桌子", "热狗", "椅子"):
            if prop in q:
                print(f"缺道具: {prop}（库内无实体文件）")
        return 0
    c = by_id[main]
    print(f"唯一主链: {main}（{c.get('name','')}）")
    print("辅链: " + (", ".join(aux) or "无"))
    print("排除: " + (", ".join(excluded) or "无"))
    print(f"裁决依据: {rule}")
    print("停点/门槛: " + "；".join(c.get("gates", [])))
    print("专家团: " + (", ".join(t["id"] for t in teams if main in t.get("chains", [])) or "无"))
    print("分工: 选型=主链裁决 | 执行=选中资源正文 | 复核=验收/反例核对（分开取用）")
    for m in methods:
        print("方法索引: " + m)
    for r in selected_resources(main, query):
        print("选中资源: " + r)
    for keys, gate in STAGE_GATES:
        if any(k in q for k in keys):
            print(gate)
    for r in cm16_resources(main, query):
        print("CM16资源: " + r)
    print("状态区分: 已登记=目录有条目; 可读=入口文件实读; 仅查阅=读了未执行; 实际执行=本命令/工具真跑; 未命中=触发词与规则均无; 缺资源=条目在但入口文件缺失")
    if main == "cine-motion-preview":
        print("模型文本: 本链只做动作预演，不进生成框、不调用视频生成额度；定妆与成片另行验收")
    if main in ("video-film", "media-replica", "ai-short-drama"):
        print("模型文本: 只送中文导演描述进生成框；任务号/额度/审核/工具/回执等技术与调度内容与模型文本完全分离，不送生成框；FACS仅后台转成可见变化")
    if main == "footage-edit":
        print("模型文本: 只改字幕不进导演描述流程，不进生成框")
    return 0


def main():
    ap = argparse.ArgumentParser(description="只读检索技能目录")
    ap.add_argument("terms", nargs="+", help="关键词，全部命中才返回")
    ap.add_argument("--all", action="store_true", help="查全量 8,960 条登记（默认只查已安装）")
    ap.add_argument("--routing", action="store_true", help="查逐条分团表 routing-catalog.tsv（含团/链/启用层级）")
    ap.add_argument("--team", default="", help="按团过滤，如 ai-film/ops-marketing（配合 --routing）")
    ap.add_argument("--activation", default="", help="按启用层级过滤，如 A-直接启用/D-候选线索（配合 --routing）")
    ap.add_argument("--status", default="", help="按状态过滤，如 实际跑通/已安装/已读/仅检索")
    ap.add_argument("--limit", type=int, default=10)
    ap.add_argument("--route", action="store_true", help="按需路由裁决：读 chains/chains.jsonl 与 teams/teams.json，输出唯一主链/辅链/排除/停点")
    ap.add_argument("--context", default="", help="上一任务语境一句话，短句靠上下文继承裁决")
    args = ap.parse_args()
    if args.route:
        return route(" ".join(args.terms), context=args.context)

    fname = "routing-catalog.tsv" if args.routing else "all-catalog.tsv" if args.all else "installed.tsv"
    path = os.path.join(BASE, "catalog", fname)
    rows = load(path)
    # 口语词到目录用词的同义扩展（组内任一命中即可）
    aliases = {
        "酥皮": ["酥皮", "拿破仑", "甜品", "微距", "菜品"],
        "端盘": ["端盘", "端持", "餐盘", "上菜", "动作"],
        "缺数": ["缺数", "缺失", "空值", "数据质量"],
        "海报": ["海报", "poster"],
        "门店": ["门店", "五家店", "五店", "经营"],
    }
    groups = [aliases.get(t, [t]) for t in args.terms]
    groups = [[t.lower() for t in g] for g in groups]
    hits = []
    for r in rows:
        if args.status and r.get("status") != args.status:
            continue
        if args.team and r.get("team") != args.team:
            continue
        if args.activation and r.get("activation") != args.activation:
            continue
        fields = {
            "name": (r.get("dir", "") + " " + r.get("name", "")).lower(),
            "intents": (r.get("intents") or "").lower(),
            "purpose": (r.get("purpose") or r.get("description") or "").lower(),
            "domain": (r.get("domain") or "").lower(),
            "rest": " ".join(str(v) for v in r.values()).lower(),
        }
        score = 0
        ok = True
        for group in groups:
            best = 0
            for t in group:
                if t in fields["name"]:
                    best = max(best, 5)
                elif t in fields["intents"]:
                    best = max(best, 3)
                elif t in fields["purpose"]:
                    best = max(best, 2)
                elif t in fields["domain"]:
                    best = max(best, 1)
                elif t in fields["rest"]:
                    best = max(best, 1)
            if best == 0:
                ok = False
                break
            score += best
        if ok:
            hits.append((score, r))
    # 相关度优先，同分实际跑通优先
    rank = {"实际跑通": 0, "已验证（样本级）": 1, "已安装": 2, "已安装（部分跑通）": 3, "已保存": 4, "已读": 5, "已安装（核销）": 6, "已安装（跑不通）": 7, "依赖外部服务": 8, "候选储备": 9, "候选待装": 10, "仅检索": 11, "候选重复降级": 12, "候选淘汰": 13, "账实不符（实物缺失）": 14}
    hits.sort(key=lambda x: (-x[0], rank.get(x[1].get("status", ""), 9), x[1].get("name", "")))
    hits = [r for _, r in hits]
    scope = "逐条分团表" if args.routing else "全量登记" if args.all else "已安装索引"
    print(f"命中 {len(hits)} 条（{scope}），显示前 {min(args.limit, len(hits))} 条")
    for r in hits[: args.limit]:
        loc = r.get("relative_path") or r.get("source") or "地址未登记"
        extra = f" | {r.get('team_name','')}/{r.get('chain','')} | {r.get('activation','')}" if r.get("team") else ""
        print(f"- [{r.get('status','')}] {r.get('name','')} | {r.get('kind','')} | {loc}{extra}")
        purpose = (r.get("purpose") or r.get("description") or "").strip()
        if purpose:
            print(f"  {purpose[:160]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
