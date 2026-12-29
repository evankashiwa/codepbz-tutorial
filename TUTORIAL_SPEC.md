# CodePBZ 图解教程系列编写与资源规范（TUTORIAL_SPEC）

本规范定义 **CodePBZ（基于 UE 5.8 复刻《影之刃零》核心战斗与 3C 系统）** 全系列图解教程的统一工程结构、视觉标准、截图与录屏规范及验证流程。M1 及后续 M2、M3、M4、M5 等每个里程碑教程均须严格遵守本规范。

---

## 1. 仓库与目录规范

```text
codepbz-tutorial/
├── .github/workflows/pages.yml   # GitHub Pages 自动校验与部署工作流
├── .nojekyll                     # 禁用 Jekyll，保证静态路径与共享资源原样输出
├── README.md                     # 仓库总览（在线阅读入口、里程碑目录、离线阅读说明）
├── TUTORIAL_SPEC.md              # 本规范文件
├── index.html                    # 系列总览门户页（M1~M5 路线图与直达卡片）
├── shared/
│   ├── tutorial.css              # 统一视觉样式表（浅色研读版面 + 深色代码摘录）
│   └── tutorial.js               # 统一交互引擎（目录弹窗、Ctrl+K 检索、大图灯箱、多视频慢放控制、态切换器）
├── scripts/
│   ├── validate_site.py          # 全站死链、缺失媒体、锚点与体积预算校验脚本
│   └── capture_ue_editor_shots.py # UE 5.8 编辑器窗口自动化截图辅助脚本
├── m1/                           # Milestone 1：基础框架与武侠 3C 核心实现
│   ├── index.html
│   └── media/
└── m2/                           # Milestone 2+：按完全相同结构依次扩展
    ├── index.html
    └── media/
```

---

## 2. 页面结构与内容契约

每个里程碑目录 `<milestone>/index.html` 均使用相对路径引入 `../shared/tutorial.css` 与 `../shared/tutorial.js`，保证既可在 GitHub Pages（`/codepbz-tutorial/m1/`）在线访问，也可下载 ZIP 后在本地双击打开或用任意静态服务器预览。

### 2.1 必选章节骨架

1. **顶部粘性导航栏（`.bar`）**：系列主页返回面包屑、当前里程碑徽章（如 `M1`）、核心章节快速跳转、目录按钮与 `Ctrl+K` 检索按钮。
2. **导读区（`.intro` + `#overview`）**：概括本里程碑解决的核心玩法问题、1 帧/单次动作的数据执行流水线总图、核心实机封面图与靶场地图概览。
3. **插件专题（`#plugins`）**：列出本里程碑及前瞻预置的 UE 5.8 官方内置插件，逐项说明 **“干什么用 / UE 通用怎么用 / CodePBZ 具体怎么用”**，并附 UE `Plugins` / `Project Settings` 实拍截图。
4. **核心子系统拆解章节（`02 .. 0N`）**：按模块顺序拆解（架构图 + 公式/参数表 + 编辑器配置截图 + 实机/Debug 演示视频 + 可折叠 `C++` 源码摘录 `<details class="source">`）。涉及类继承、模块分层、Tick 顺序、分支路由或优先级栈时，须使用离线内联 SVG 架构图（`.board` + `.arch-svg`）准确表达拓扑关系，避免用线性卡片误导阅读。
5. **下一篇预告**：在最后一章末尾附简洁的下一里程碑预览提示框（面向读者的教程正文不放置内部构建命令、Debug HUD 使用规范或内部自动化验收清单）。

### 2.2 代码摘录与数据真实性规则

- 所有参数、曲线关键帧、Tag 名称、源码路径与行号均须来自对应版本 `CodePBZ` 的真实源文件与自动化验收 JSON 报告。
- `<details class="source">` 内展示精简且忠实于原文件的代码摘录，并注明相对于 `CodePBZ/UnrealProject/Source/` 的文件路径与精确行号区间。C++ 代码块使用 `<pre><code class="language-cpp">`，PowerShell / 命令行脚本使用 `<details class="source shell">` 与 `<pre><code class="language-ps1">`，由 `shared/tutorial.js` 提供零依赖离线语法高亮。

### 2.3 中文技术文案规范

- 教程面向国内 UE / 动作游戏开发者，必须使用地道、自然、易懂的中文游戏开发术语。
- **严禁直译英文代码标识符中的比喻名词**（例如不要把 `ActionsBucket` / `CombosBucket` 直译成“三桶”，可译为“常规起手 / 连段派生 / 高优打断三组规则”；不要把 `Ledger` 直译成“账本”，用“测试报告”或“实测数据”）。
- **严禁生造拗口词汇与堆砌空泛热词**（例如不用“双轨锁根”“锁根”“锁骨参数”“死锁”“防甩头”“物理隔离”“四相”“预握手”“底座”“地基”“闭环”“全链路”“沉淀”“收敛”“升格”“外设”等生硬或空洞说法，应改用“兼顾 Root Motion 与固定根骨骼位置的动画配置方案”“`ForceRootLock` 参数”“基础框架 / 共用基类”“完整流程”“避免镜头急转 / 抑制镜头抖动”“按状态拆分的独立动作库”“四阶段”“预判窗口”等朴实清晰的工程表达）。
- 可以保留英文原词或 C++ 标识符作为补充对照（如 `LazyYaw` 椭圆死区、Root Motion），但中文主句需通顺可读。
- **教程内容聚焦 UE 5.8 引擎机制、C++ 架构与官方内置插件**：不介绍 `UEFormat` 等项目级资产导入插件，也不涉及如何提取或导入原作游戏资产。
- **所有英文缩写、引擎专有名词与领域术语在每篇教程正文中首次出现时，必须用括号给出简明中文解释**（如 `3C（Character 角色、Control 操控、Camera 相机）`、`CMC（角色移动组件）`、`IMC（输入映射上下文）`、`GAS（虚幻技能系统）`、`ASC（技能系统组件）`、`ADR`、`FOV`、`HUD`、`CVar`、`PIE`、`IK`、`Montage`、`DataAsset` 等），同时可在章节导读末尾提供紧凑的常用缩写速查折叠表，降低阅读门槛。

---

## 3. 截图、Debug 绘制与视频录制规范

### 3.1 正常演示与 Debug HUD 规则

- **所有常规实机演示与封面截图必须关闭 Debug HUD**（`pbz.DebugHUD 0` 与 `pbz.DrawEnemyOverheadBars 0`），避免左上角大段调试文字遮挡画面。

### 3.2 3D Debug 绘制开启规则

当章节讲解底层空间判定、预测轨迹或物理探测逻辑时，**必须开启对应的 3D 世界空间 Debug 绘制并录制视频/截图**：
- **M1 运动匹配轨迹**：开启 `pbz.DrawTrajectoryDebug 1` 与 `a.AnimNode.PoseHistory.DebugDrawTrajectory 1`，清晰展示历史轨迹（青色）、未来预测轨迹与朝向箭头（金/黄色）。
- **M1 边缘防坠落与软碰撞**：开启 `pbz.DrawLedgeDebug 1` 与 `pbz.DrawSoftCollisionDebug 1`，清晰展示 3 射线悬崖探测扇面、悬崖法线、速度钳制切向矢量，以及 `pelvis / spine_03` 双球体软碰撞排斥矢量。
- **M1 索敌与相机求解**：开启 `pbz.DrawTargetingCameraDebug 1`，清晰展示 5 曲线软锁候选射线、硬锁目标圈、`130×90 cm` 地面投影 `LazyYaw` 椭圆死区及群战威胁重心连线。
- **M2+ 依此类推**：如 M2 子帧插值攻击判定须开启 `pbz.DrawMeleeSweeps 1`、M3 预判式拼刀须开启 `pbz.DrawDeflectDebug 1`、M4 霸体与斜坡处决须开启 `pbz.DrawHitReactDebug 1` / `pbz.DrawExecutionDebug 1`、M5 群战导演与对群清场须开启 `pbz.DrawAIDirectorDebug 1`、`pbz.DrawTargetingCameraDebug 1`（含非锁定群战重心与威胁权重连线）及 `pbz.DrawSimpleExecDebug 1`。

### 3.3 媒体编码与体积预算

- **网页视频**使用 H.264 MP4（`libx264 -profile:v high -pix_fmt yuv420p -crf 23 -movflags +faststart`），分辨率为 `1280×720`，帧率为 `30fps`。单个文件目标 **1.5–5 MB**，不得超过 10 MB。每段视频配 `poster` 封面图、多档慢放控件（`0.25×` / `0.5×` / `1×`）和关键时刻跳转按钮。
- **M1–M3** 保留无声视频（`-an`）。**M4 与 M5 的五段演示**保留实机音效和角色声音，使用 AAC 48 kHz 双声道，不加配乐或解说。视频默认开启声音，由读者手动播放，可随时静音或取消静音。播放另一段时，前一段自动暂停。
- **重新录制 M4 / M5 网页视频**时，在 CodePBZ 工程仓库根目录分别执行 `python Tools/build_m4_tutorial_video.py --stage web --engine "F:/Epic Games/UE_5.8"` 或 `python Tools/capture_m5_tutorial_web.py --engine "F:/Epic Games/UE_5.8"`，将引擎路径替换为本机安装目录。
- **截图**：UE 5.8 编辑器窗口实拍截图（`PNG` 或高质量 `JPG`），禁止用示意图替代真实的 UE 配置/编辑器面板截图；每张截图均须绑定 `.photo` 点击全尺寸放大灯箱。
- **动画通知截图**须在动画编辑器的时间轴上选中正文讲解的动画通知（`AnimNotify`）或区间状态通知（`AnimNotifyState`）。同一张图中要能看到高亮的通知、所在轨道，以及右侧 `Details`（细节）面板展开的关键参数和实际取值。可按分类过滤，避免搜索条件隐藏相关字段。同轨有多段同名通知时，图注须指明选中的是哪一段。

---

## 4. 校验与发布流水线

每次新增或更新里程碑教程后，合并或推送至 `main` 前须完成以下检查：

1. 运行 `python scripts/validate_site.py`，确认全站零死链、零缺失媒体、零无效锚点、零遗留占位符且所有媒体符合体积预算。
2. 在本地静态服务器下验证页面排版、灯箱缩放、视频倍速与时间点跳转、`Ctrl+K` 全文搜索与交互模拟器无控制台报错。逐段检查 M4 的音画同步、静音切换和跨视频播放时的自动暂停。
3. 在灯箱中逐张核对动画通知截图。按图注定位高亮项，确认 `Details` 面板中的参数名和数值清晰可读，与正文一致。若仅有轨道总览、右侧留白或选错通知，须重新截取。
4. 推送 `main` 后由 `.github/workflows/pages.yml` 自动校验并部署至 GitHub Pages。
