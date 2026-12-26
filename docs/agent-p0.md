# ForgeLab P0 · 从单个项目链接到复刻准备

本轮用 OpenCode Go 的 deepseek-v4.1-flash，按仓库记录筛选未测过的项目。只给命令行 Agent 输入网址，未粘贴项目说明或整理附件。下面是人工核过重点的摘要。尚未合入 0.1.12 桌面程序。没有采购、运行外部程序、制板、接线或烧录。

## 七个项目

|项目|耗时|读到的仓库树／文件|复刻前优先解决|
|---|---:|---:|---|
|[热敏打印机 V3](https://oshwhub.com/blueskyer/re-min-da-yin-jiv3-0)|28.44 秒|0／0|静态正文提到原理图和 PCB 更新不同步，需取得原作者的采购表与更正说明。|
|[esplay](https://oshwhub.com/tianle130/esplay)|36.86 秒|2／5|对比改版和上游模块，先确认 PSRAM 方案与固件适配。|
|[小智通用外壳](https://oshwhub.com/eda_ksjuqhzy/project_guvlqtsy)|39.32 秒|1／1|原文两处空间尺寸相互矛盾，先核对板框和孔位再打印。|
|[静石桌面时钟](https://oshwhub.com/zhushengji/jing-shi-_-zhuo-mian-shi-zhong)|32.79 秒|1／2|面板完成度未确认，测试固件和正式候选分开。|
|[RP2040 Minimal](https://oshwhub.com/embeddedboys/rp2040_minimal)|44.86 秒|1／6|原项目仓库返回 404，读到的是参考仓库。不能按参考板采购。|
|[XT60 功率计](https://oshwhub.com/zeruns/xt60-power-meter-esp32)|44.48 秒|1／7|三份 BOM 和三个生产包均分开，核对 V1 和 V2。|
|[OV-Card](https://oshwhub.com/no_chicken/mo-neng-ka-pian-OV-Card)|28.95 秒|1／2|区分屏幕版和低功耗版，目录中不同固件不得混用。|

## 示例一 · XT60 功率计

[立创原文](https://oshwhub.com/zeruns/xt60-power-meter-esp32) · [作者仓库](https://github.com/zeruns/xt60-power-meter)。本次仓库树标识为 `161421d77af17fc8a6ec20393fa58db7964c6e6c`。这里是资料准备方案，不能证明生产文件与表格属于同次发布，也不构成带电测试指导。

1. **先选上板**。V1 使用分立方案，V2 表中 U10 是 TPS2116DRLR。两版上板都列出 ESP32-S3-WROOM-1-N16R8。选择一个版本，再配下板。不要把两张上板表一起买。
2. **找制板资料**。作者仓库 `05-生产文件/01-PCB` 中，上板 V1.1、V2.1 压缩包分别可见 18 个文件，下板 2026-09-22 包可见 15 个。核对钻孔、板框、制板说明和贴片资料的板版。下板 BOM 工作表日期为 09-15，生产包为 09-22，日期不一致须确认修订内容。未做电气审查。
3. **整理采购**。从 [下板表](../dist/XT60-parts/F4-1.csv) 加 [上板 V1](../dist/XT60-parts/F5-1.csv) 或 [上板 V2](../dist/XT60-parts/F6-1.csv) 开始。下板有 XT60PW-M、XT60PW-F 各 1 件及 BTC-1842-BT01 共 5 件。表内数量来自原始单板用量，不含备料与额外结构件。要核对屏幕、触控、排线、电池及配套件是否另需购买。
4. **准备外壳**。人工复查同一目录树，`05-生产文件/03-外壳3D打印文件` 有上盖、中框、底盖及合并打印文件。分件与合并文件择一核对，不能重复计量。核对屏幕窗口、螺母和螺丝规格再加工。仅见文件路径，未查模型几何。
5. **装配前检查**。先对照作者装配图确认中框、上下板和底盖方向，核清电池固定与绝缘空间。手头证据无法核对全部装配图，缺图时不要凭摘要安装。
6. **软件与验收**。Agent 只列出构建资料缺口。人工随后核对 `02-Software/XT60-Power-Meter-Firmware/docs/build_and_flash.md`，作者区分首次完整写入与后续 OTA，并给出 ESP-IDF 和网页工具路线。先核对目标板、固件发布版本及构建产物。未验证可用的预编译包、实际写入或校准结果。此项目涉及高电流，不适合新手单凭本报告通电。

## 示例二 · 小智外壳

[项目介绍](https://oshwhub.com/eda_ksjuqhzy/project_guvlqtsy) · [软件仓库](https://github.com/78/xiaozhi-esp32)

- 先确认 M001、手头的方形板和屏幕。作者说明中出现约 40.3×42.5 mm 和 60×35 mm 两组空间尺寸，向作者确认各自适用版本。软件仓库无法证明壳体兼容。
- 作者资料提到横置 1.54 寸 SPI 屏、至少 6 cm 排线、线路板用 2.0×6 螺丝 4 颗、外壳用 2.5×8 螺丝 4 颗。按自己的板厚和孔位复核。
- 整理前后盖、耳朵、脚垫和按键。关注壳体与柔性件材料差异。镜片要另行确认定制尺寸。没有实际打开这些模型，打印前先试配。
- 软件仅作分支参考。先确定所选板型是否有对应发布固件，需要编译时再核对对应发行版环境。外壳项目本身没有提供完整主板采购依据。

## 示例三 · esplay

[项目介绍](https://oshwhub.com/tianle130/esplay) · [基础固件](https://github.com/pebri86/esplay-base-firmware) · [模拟器仓库](https://github.com/pebri86/esplay-retro-emulation)

立创页面的 4.0 改版提到外接 PSRAM，上游模拟器说明指向 WROVER 方案。先确认改版验证结果、内存配置、按键和接口差异，再确定匹配固件。不要据上游仓库推断改版实测通过。外壳、完整 BOM 和改版固件仍要补齐。

## 如何理解数据

- 两批 4+3 个新项目，共 57 次模型 HTTP 200，中位耗时 36.86 秒。目录和文件按各项目内缓存去重，23 次文件读取包含 README、文本、ZIP 与工作簿。目录只能证明路径，ZIP 只检查目录、限定说明与表格，未执行包内程序。7 个目录来自 6 个项目。部分项目仅有参考仓库。
- 立创动态区 0/7。首个项目渲染结果没有有效正文，另 4 个浏览请求受限，第二批 2 个进入冷却。本轮页面材料来自静态部分，不能推断没有附件。后续独立测试用受控延迟加载样例验证 DOM 读取，并用 OV-Card 的 GitHub 公开介绍页验证真实渲染。未绕过登录或访问限制。
- 盲测后修复价格公式影响数量的误判，另排除非物料优惠券行。修复后按同一文件标识重新导出，未向模型重发纠正后的表格。工具补充 ZIP 必读说明读取，另用 AirCube 公开 Gerber 样例验证。三张采购表和上述人工核对均属于后处理。
- 仍缺少视频内容、站内受限下载、图纸与模型几何对照。没有标准答案，未评测实际采购准确率。受限页面应允许导入用户自行获得且同意分析的材料。

## 开发复测

原有 246 项测试 245 通过、1 跳过。独立环境的 17 项离线测试通过，包含 Edge 无账号动态页面样例、文件编号越界、ZIP 路径与表格回归。现有桌面程序未重新打包。

在 ForgeLab 根目录运行。最后一条会读取剪贴板中的 Go 密钥，对指定项目、关联公开 GitHub 和文件进行联网调查。仅在接受模型请求和公开内容发送时使用。结果含未经人工复核的模型文本。实验目录 p0first.jsonl、p0next.jsonl 为本轮记录，位于 .forgelab-build/agent020，勿公开。

```powershell
$py = '.\.forgelab-build\agent020\Scripts\python.exe'
$env:PYDANTIC_AI_NO_BANNER = '1'
$env:PYDANTIC_AI_NO_VERSION_CHECK = '1'
& $py -B -X utf8 -m unittest src.agent_lab.test_lab src.agent_lab.test_p0
& $py -B -X utf8 -m src.agent_lab.trial --confirm-public-go https://oshwhub.com/zeruns/xt60-power-meter-esp32
```
