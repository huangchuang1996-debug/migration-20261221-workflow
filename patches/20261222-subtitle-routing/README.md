# 补丁 20261222 字幕路由 + 目录回填

裁决（GPT/deepseek/克劳德/gork/964305465 探讨）：纯字幕修正归 footage-edit，
subtitle-motion 只管卡点/标题字/价格牌动效，media-replica 管复刻复合任务。

## 应用
1. 备份后用本目录 search_catalog.py 覆盖
   ~/workspace/custom-skills/kavi-all-workbench/scripts/search_catalog.py
2. 用本目录 all-catalog.tsv 覆盖
   ~/workspace/custom-skills/kavi-all-workbench/catalog/all-catalog.tsv
   （回填 37 条登记，9270 行。）
2b. 用本目录 routing-catalog.tsv 覆盖
   ~/workspace/custom-skills/kavi-all-workbench/catalog/routing-catalog.tsv
   （包内 9270 行版；已重跑 build_routing 变 9233 的靠这步恢复。
   不要再重跑 build_routing.py——重建会丢 110 行人工链对齐。）
3. 验证：
   - 把这个视频字幕改一下 → footage-edit
   - 字幕跟着说话一个个蹦出来 → subtitle-motion
   - 复刻这个视频并改字幕 → media-replica（辅链 footage-edit）
   - 做一张菜品GIF → dish-gif；查真人带货探店视频提示词 → short-video-marketing
