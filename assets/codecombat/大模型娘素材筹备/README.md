# 大模型娘素材筹备包

2026-11-04。已收集来源与生成提示词；已完成[第一批三个ImageGen小样](小样/README.md)，尚未生成完整游戏动画或接入。

- [制作规格](../../../course-design/CodeCombat大模型娘素材策划与生成规格.md)
- [来源研究](../../../course-design/learning-records/2026-11-04-大模型娘角色网络素材来源.md)
- [提示词数据](imagegen-prompts.json)

2026-11-04补充：首发加入Grok娘，共七英雄；鲸鱼娘的伙伴为普通蓝色小鲸鱼用户，常备道具改为不锈钢盆（空盆/盛白饭/倒扣头盔），已加入独立提示词。

2026-11-04再次补充：Qwen娘加入首发，现为八位大模型娘；邪典奶龙（用户附图版本）加入独立彩蛋角色素材，伙伴/NPC与可选英雄定位待定。

## 使用顺序

1. 打开角色来源原页，选择具体参考图，记录作者、作品和许可。待核候选不能直接作为已复刻原角色。
2. 用内置 ImageGen 生成定型图，查看确认后再生成头像和单帧。每个asset是一项单独请求。
3. 真透明资产调用时设置 transparent_background=true。参考图先查看，再传实际图片引用；JSON中的ID只是依赖标记。
4. 动作图在相同角色母版上按方向分别生成，输出后裁切、统一锚点并打包。头像不承担角色动作母版的作用。
5. 先用鲸鱼娘14帧小样验证实际游戏，不把静态概念图当作48帧完整英雄。

## 提示词索引

| ID | 素材 | 优先级 | 类别 |
|---|---|---|---|
| hero-deepseek-sheet | DeepSeek鲸鱼娘定型图 | P0 | character_reference_sheet |
| hero-deepseek-portrait | DeepSeek鲸鱼娘头像 | P0 | portrait |
| hero-deepseek-idle-east | DeepSeek鲸鱼娘右向待机母帧 | P0 | game_sprite |
| hero-gpt-sheet | GPT白龙娘候选定型图 | P0 | character_reference_sheet |
| hero-gpt-portrait | GPT白龙娘候选头像 | P0 | portrait |
| hero-gpt-idle-east | GPT白龙娘候选右向待机母帧 | P1 | game_sprite |
| hero-claude-sheet | Claude娘候选定型图 | P0 | character_reference_sheet |
| hero-claude-portrait | Claude娘候选头像 | P0 | portrait |
| hero-claude-idle-east | Claude娘候选右向待机母帧 | P1 | game_sprite |
| hero-glm-sheet | GLM娘原创候选定型图 | P0 | character_reference_sheet |
| hero-glm-portrait | GLM娘原创候选头像 | P0 | portrait |
| hero-glm-idle-east | GLM娘原创候选右向待机母帧 | P1 | game_sprite |
| hero-kimi-sheet | Kimi娘候选定型图 | P0 | character_reference_sheet |
| hero-kimi-portrait | Kimi娘候选头像 | P0 | portrait |
| hero-kimi-idle-east | Kimi娘候选右向待机母帧 | P1 | game_sprite |
| hero-doubao-sheet | 豆包娘原创候选定型图 | P0 | character_reference_sheet |
| hero-doubao-portrait | 豆包娘原创候选头像 | P0 | portrait |
| hero-doubao-idle-east | 豆包娘原创候选右向待机母帧 | P1 | game_sprite |
| weapon-deepseek | 思维链三叉杖 | P1 | equipment_icon |
| weapon-gpt | 万用提示词法杖 | P1 | equipment_icon |
| weapon-claude | 钨立方锤 | P1 | equipment_icon |
| weapon-glm | 工具调用扳手 | P1 | equipment_icon |
| weapon-kimi | 上下文长卷轴 | P1 | equipment_icon |
| weapon-doubao | 语音铃铛锤 | P1 | equipment_icon |
| item-cache | 缓存护符 | P1 | item_icon |
| item-rice | 不锈钢盆白饭补给 | P1 | item_icon |
| monster-hallucination | 幻觉史莱姆 | P1 | monster_sprite |
| monster-repetition | 复读鹦鹉 | P2 | monster_sprite |
| monster-context | 上下文吞噬兽 | P1 | monster_sprite |
| monster-ratelimit | 限流螃蟹 | P1 | monster_sprite |
| monster-sycophancy | 讨好镜怪 | P2 | monster_sprite |
| monster-injection | 提示词注入拟态箱 | P2 | monster_sprite |
| monster-token | Token吞金兽 | P2 | monster_sprite |
| monster-loop | 死循环衔尾蛇 | P1 | monster_sprite |
| boss-overflow | 上下文溢出九头书龙 | P2 | boss_concept |
| bg-login | 上下文公会大厅 | P1 | ui_background |
| bg-loading | 地牢入口集结 | P0 | ui_background |
| bg-select | 八英雄与奶龙彩蛋展示室 | P1 | ui_background |
| bg-campaign | 算力群岛章节地图 | P2 | ui_background |
| floor-stone-a | 普通石板A | P0 | seamless_ground_texture |
| floor-stone-b | 普通石板B | P1 | seamless_ground_texture |
| floor-stone-c | 普通石板C | P1 | seamless_ground_texture |
| floor-cracked | 裂纹石板 | P1 | seamless_ground_texture |
| floor-path | 浅色路径板 | P1 | seamless_ground_texture |
| floor-edge | 暗色边缘板 | P1 | seamless_ground_texture |
| wall-horizontal | 水平墙 | P0 | modular_wall |
| wall-vertical | 纵向墙 | P1 | modular_wall |
| wall-outer | 外墙角 | P1 | modular_wall |
| wall-inner | 内墙角 | P1 | modular_wall |
| wall-pillar | 独立柱 | P1 | modular_wall |
| wall-end | 墙端盖 | P1 | modular_wall |
| wall-doorframe | 门框 | P1 | modular_wall |
| stairs-east | 向右楼梯 | P1 | dungeon_device |
| stairs-north | 向上楼梯 | P1 | dungeon_device |
| stairs-south | 向下楼梯 | P1 | dungeon_device |
| door-closed | 木门关闭且挡住通道 | P1 | dungeon_device |
| door-open | 木门完全打开且中央净空 | P1 | dungeon_device |
| door-broken | 木门已破碎仅剩少量低矮残片 | P1 | dungeon_device |
| spikes-up | 地刺尖刺明显竖直抬起 | P1 | dungeon_device |
| spikes-down | 地刺尖刺完全收起仅剩底座 | P1 | dungeon_device |
| beacon-off | 信标未点亮，无光 | P1 | dungeon_device |
| beacon-on | 信标点亮，蓝色晶体微光但不画地面光圈 | P1 | dungeon_device |
| portal-off | 法阵未激活，暗淡几何环纹 | P1 | dungeon_device |
| portal-on | 法阵激活，清楚发亮的环纹，外溢光克制 | P1 | dungeon_device |
| hero-grok-sheet | Grok娘候选定型图 | P0 | character_reference_sheet |
| hero-grok-portrait | Grok娘候选头像 | P0 | portrait |
| hero-grok-idle-east | Grok娘右向待机母帧 | P1 | game_sprite |
| weapon-grok | Grok黑金战斧候选 | P1 | equipment_icon |
| buddy-user-whale-idle | 用户小蓝鲸待机母版 | P0 | companion_sprite |
| buddy-user-whale-swim | 用户小蓝鲸游动姿态 | P1 | companion_sprite |
| buddy-user-whale-cheer | 用户小蓝鲸欢呼姿态 | P1 | companion_sprite |
| item-basin-empty | 鲸鱼娘不锈钢空盆 | P0 | item_icon |
| item-basin-helmet | 不锈钢盆倒扣头盔道具 | P0 | equipment_icon |
| hero-deepseek-basin-helmet | 鲸鱼娘扣盆头盔姿态 | P0 | game_sprite |
| scene-deepseek-user-whales-rice | 鲸鱼娘与用户小蓝鲸吃饭小景 | P1 | relationship_concept |
| hero-qwen-sheet | Qwen娘候选定型图 | P0 | character_reference_sheet |
| hero-qwen-portrait | Qwen娘候选头像 | P0 | portrait |
| hero-qwen-idle-east | Qwen娘右向待机母帧 | P1 | game_sprite |
| weapon-qwen | 千问折扇候选 | P1 | equipment_icon |
| guest-nailoong-sheet | 邪典奶龙定型图 | P0 | character_reference_sheet |
| guest-nailoong-portrait | 邪典奶龙头像 | P0 | portrait |
| guest-nailoong-idle-east | 邪典奶龙右向待机母帧 | P1 | guest_sprite |
| guest-nailoong-cheer | 邪典奶龙欢呼姿态 | P1 | guest_sprite |
| scene-nailoong-deepseek-meal | 邪典奶龙与鲸鱼娘聚餐小景 | P1 | relationship_concept |
| hero-gemini-sheet | Gemini娘正侧背定型图 | P0 | character_reference_sheet |
| hero-gemini-portrait | Gemini娘头像 | P0 | portrait |
| hero-gemini-idle-east | Gemini娘右向待机母帧 | P0 | game_sprite |
| weapon-gemini | Gemini星光法器候选 | P1 | equipment_icon |
| guest-nailoong-laugh | 邪典奶龙捧腹大笑 | P1 | guest_sprite |
| guest-nailoong-reading | 邪典奶龙平静看书 | P1 | guest_sprite |

## 动作扩展模板

先生成角色单个方向母帧，再以该图为编辑参考逐帧请求：

```text
保持参考图的脸、头身比、发型、饰件、衣服、武器、光源、透明背景、镜头和脚底位置。
只改变姿态：<方向：北/南/东/西>，<状态：待机/走路/施法/受击/倒下>，<第几帧及具体动作>。
单个人物，完整轮廓，无地台，无背景，无文字。切换方向时按真实结构画背面与握持关系。
```

北向必须制作背面参考。先定义移动4帧的接触—下沉—经过—抬起节奏；施法4帧定义蓄力—前挥—释放—收势。各帧单独质检再打包，透明单元建议256×256，脚底注册点目标(128,224)，以游戏中实测为准。

共 90 项静态母版/图标/环境提示词；不包含完整动作展开。首发动作另计九位大模型娘×48帧=432帧（奶龙若作为完整彩蛋英雄另加48帧），不能把本清单数量当作成品图片数量。


当前成品入口：[九位大模型娘与邪典奶龙形象](../英雄形象图/README.md)、[DeepSeek重点素材](../DeepSeek素材/README.md)。清单中的三视图、头像和动作规格仍分别验收，不能因已有单人形象就视为全部完成。


用户新增邪典奶龙捧腹大笑与看书参考已归档，增加两项待生成姿态提示词；未在本轮生成新图片。
