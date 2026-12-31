# CodePBZ 图解教程系列（UE 5.8）

**[在线交互阅读（GitHub Pages）](https://evankashiwa.github.io/codepbz-tutorial/)** · **[M1：基础框架与武侠 3C](https://evankashiwa.github.io/codepbz-tutorial/m1/)** · **[M2：战斗框架、杀气机制与双武器连招](https://evankashiwa.github.io/codepbz-tutorial/m2/)** · **[M3：预判式拼刀、弹反与鬼步绕背](https://evankashiwa.github.io/codepbz-tutorial/m3/)** · **[M4：受击反馈、霸体对抗与斜坡同步处决](https://evankashiwa.github.io/codepbz-tutorial/m4/)** · **[M5：状态树 AI、进攻令牌导演与群战清场](https://evankashiwa.github.io/codepbz-tutorial/m5/)** · **[M6：双快捷栏喝药、影之武装与两列战斗 HUD](https://evankashiwa.github.io/codepbz-tutorial/m6/)** · **[B站 M1 视频教程](https://www.bilibili.com/video/BV1YkULzzEby/)** · **[B站 M2 视频教程](https://www.bilibili.com/video/BV1LvUfzPEYv/)** · **[B站 M3 视频教程](https://www.bilibili.com/video/BV1fWSMzaEB4/)** · **[B站 M4 视频教程](https://www.bilibili.com/video/BV1Hp2WzBEzh/)** · **[B站 M5 视频教程](https://www.bilibili.com/video/BV17E26zLEfS/)**

本仓库存放基于 **Unreal Engine 5.8** 复刻《影之刃零》（`ProjectPBZ`）核心玩法与战斗系统的**系列图解教程**。所有里程碑教程遵循同一套结构规范、可视化设计、UE 编辑器配置实拍与 3D Debug 演示标准（详见 [`TUTORIAL_SPEC.md`](TUTORIAL_SPEC.md)）。

---

## 系列目录

| 里程碑 | 专题标题 | 核心覆盖内容 | 状态 | 在线入口 |
| :--- | :--- | :--- | :---: | :--- |
| **M0 + M1** | 基础框架与武侠 3C 核心实现 | 引擎插件总览、ADR-03 根运动与防模型偏移方案、高速转向移动曲线、7 种优先级朝向模式、双球体软碰撞、三射线防坠落、18 组 Motion Matching（动作匹配）库 + Chooser 路由、分级预输入缓冲、5 曲线软锁与 Tag 优先级相机栈（含 3C：角色/操控/相机全套解析） | **已发布** | [进入 M1 图解](https://evankashiwa.github.io/codepbz-tutorial/m1/) · [B站视频](https://www.bilibili.com/video/BV1YkULzzEby/) |
| **M2** | 战斗框架、杀气机制与双武器连招 | GAS 杀气机制与扣血扣杀气结算、四阶段 Montage 通知状态机、帧间 4–8 段双刃扫掠判定、双武器 50 招式（149 个命中判定段）派生与易武、空中 0.08×→5.0× 重力下砸、背挂收拔与 20 链纯 C++ Verlet/PBD 布料长发物理，以及 M2 同步完成的 3C 优化（`Orientation/StrideWarping`、距离匹配急停、90°/180° 转向分流与跑动分层拔刀） | **已发布** | [进入 M2 图解](https://evankashiwa.github.io/codepbz-tutorial/m2/) · [B站视频](https://www.bilibili.com/video/BV1LvUfzPEYv/) |
| **M3** | 预判式拼刀、弹反与鬼步绕背 | `240 ms` 预判窗口与接触确认两阶段协议、红蓝眼多层次预警光效、30 Hz 逻辑帧精防与快按衰减、四段连拼（`LP1_1..4`）与 `-160 cm` 重挡附加位移、蓝眼自动鬼步与红眼双分支（长枪兵双人夺枪 `TakeSpear` / 关刀兵通用绕背 `UPBZBehindWarp`）、敌我共用防御组件的枪兵自动防反，以及顿帧、7 档火星点光、`Niagara` 刀光丝带、径向模糊与 265 段避重音效/左右马达震动反馈 | **已发布** | [进入 M3 图解](https://evankashiwa.github.io/codepbz-tutorial/m3/) · [B站视频](https://www.bilibili.com/video/BV1fWSMzaEB4/) |
| **M4** | 受击反馈、行动韧性与双人时间轴坡度处决 | `UPBZSlomoSubsystem` 双栈时间缩放与 `Slomo_Hit_New` 负值回弹、无缩放副 Tick 与 `FAnimNode_PBZHitTremble`（7 部位回弹 + 15 骨根级 `CounterScale`）、玩家/NPC 双分支行动韧性池与鬼步 4 秒禁止反制、三种受击脱身机制（普通受击闪避、倒地或起身时的四向翻滚、天赋触发的破防后撤）与 9 个脱身蒙太奇、分难度处决血线、5 套双人独立对位时间轴（`UPBZExecutionWarp` + `Rate` 分步变速 + UE 5.8 长帧/淡出修复）、待死免死与末击 `+1000` 回气、`21°` 斜坡 `MeshZ` 贴地（60 fps 测试误差约 `3.99 cm`）、`EndShock (500 cm)`、动态战线处决运镜、2×2 SubUV 暗血贴花与 109 段分层音频 | **已发布** | [进入 M4 图解](https://evankashiwa.github.io/codepbz-tutorial/m4/) · [B站视频](https://www.bilibili.com/video/BV1Hp2WzBEzh/) |
| **M5** | 状态树 AI、进攻令牌导演、心理张力与对群清场 | 原生编译 `UStateTree`（`ST_PBZ_SpearMan_Combat`）四态决策、`UPBZAITacticPoolDataAsset` 按权重随机选招与连续受击防反曲线、`TwoWayBlend` 四向步法与 4 向通用闪步、`UPBZCombatDirectorSubsystem` 唯一进攻令牌 `3:1` 竞标与破防当帧收权、`360–430 cm` 外圈分散站位、6 维度 20 项事件权重的 `TensionMeter` 六档心理张力、威胁优先（`Lock / Threat / Token`）群战弹簧构图相机、纯 C++ `CommonUI` 战斗界面，以及主角 `SimpleExecution` 前后双球分类与唐刀/双刀 9 套 360° 清场 | **已发布** | [进入 M5 图解](https://evankashiwa.github.io/codepbz-tutorial/m5/) · [B站视频](https://www.bilibili.com/video/BV17E26zLEfS/) |
| **M6** | 双快捷栏喝药、影之武装与两列战斗 HUD | 双快捷栏四款药品（`R`/`T`：药葫芦低血 `≤20%` 追加疗、悲鸣药增伤、沸酒散高速回气与持防抑制、不尽水空瓶击杀回充）、`0.7372 s` 常态与 `0.2411 s` 受击翻滚原子扣次、站立 `IdleOverride` 与移动 `LeftArmOverride` 上身遮罩切换、角色 `UpperBody` 体表采样药效；独立于杀气的暗源 `SpiritShadow (4→6)` 资源与 `CharacterState.InCombat` 战中双槽锁定（`[巨凶斧, 铁狂拳套]`、`0.25 s` 切武弧与破防 0 耗影杀处决）；巨凶斧 `0.4×` 变速蓄力（`hand_r` 蓝/红升档闪光、`SprintCharge → SprintRelease2 @ 1.6 s`、`Release3` 慢放震地）、铁狂拳套左右臂配对挂接（`lowerarm_l/r`）三态蓄力（`Lv0` 跳帧近战、`Lv1`/`Lv2` 互斥 `(1500,80,80)` 穿透拳风、`FistFocus` 拳意与 `360° GuardPoint` 招架返 `+1` 暗源）；两列 CommonUI 战斗 HUD、破防交互提示与 `UPBZM6PrewarmSubsystem` 开局资源预热 | **已发布** | [进入 M6 图解](https://evankashiwa.github.io/codepbz-tutorial/m6/) |

---

<details>
<summary>离线阅读与本地预览说明</summary>

1. 克隆或下载本仓库 ZIP：[`codepbz-tutorial-main.zip`](https://github.com/evankashiwa/codepbz-tutorial/archive/refs/heads/main.zip)。
2. 保留根目录下的 `shared/`、各里程碑目录（如 `m1/`）及配套 `media/` 资源。
3. 在仓库根目录运行轻量静态服务器并用 Chrome / Edge 打开：

```bash
python -m http.server 8080
# 打开 http://localhost:8080/m1/
```

> 说明：由于教程内的演示视频与跨文件共享脚本采用相对路径加载，通过本地 HTTP 服务打开可以获得最佳播放与检索体验。

</details>
