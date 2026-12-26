# Studio 48 · 工程核对与视频学习

在 E:\ForgeLab 双击 ForgeLab-Studio48.cmd。开发版依赖本机 Python、WebView2 和现有 Whisper base，视频入口另用系统 Python 3.14、imageio-ffmpeg 和独立目录 .forgelab-build/video48 下的 yt-dlp 2026.12.12。没有改动全局包。旧版本与新版各自保存项目，底层源码共用。

## 视频学习

首页「视频学习」独立于项目，也可在七步教程展开「工程、BOM、视频与识图」。两种入口均可选本机视频或粘贴有下载授权的 B 站 BV 号、完整链接，支持 ?p= 分 P。项目正文标准视频链接可自动提取，仍由用户点击下载。短链接请先展开。单集上限 60 分钟，下载合成文件限 800 MiB，本地视频限 1 GiB。下载目录在 dist/Studio-48/tutorials，不提取登录信息，不能代替平台授权。下载失败可以选本机文件。

同选 UTF-8 SRT 或 VTT 优先，其次是内嵌字幕，然后本机 Whisper 中文转写，长视频按两分钟处理。最多显示 1500 段，分段可能丢字。索引按路径、修改时间和大小在本机加密缓存，下载的视频和站点字幕本身未加密。命中旧缓存时无需重转。没有可靠语音时显示时间位置，不伪造讲解。

输入关键词或问题，点「筛选」或「让 AI 定位画面」。AI 定位先预览候选文字，确认才送 DeepSeek。工具只接受候选段号，取该段中间的本地画面。用户也可输入秒数预览。需要读图时点击「发当前帧给 DeepSeek 解读」。独立入口摘录关闭前请复制。项目内可把选中字幕、至多八段关键词匹配或画面观察加入补充，核对后再保存、预览和生成。没有自动上传整段视频。

实测 [电子通行证教程](https://www.bilibili.com/video/BV1Qp6hBuExb/) 时长约 30 分 32 秒，得到 514 段候选，26 段用于问题定位。原文把烧录识别为烧路，搜索保留原文并增加同音匹配。工具定位至 166.46 秒，画面显示烧录前准备。此视频与风扇无关，不用于风扇教程。风扇作者的 32.03 秒短片转写不可信，使用 4、16、28 秒三帧。单风扇静态画面无法证明转速、温度、供电或三路独立调节。

## 三路温控风扇

打开首页「工程、BOM 与视频」快照。作者原页 https://oshwhub.com/littlejerry/ch32v003-simple-3-way-independen 。通过点击结构化导入，可同选单板 .epro2 和同版 XLSX，均不超过 8 MiB。本机读取 .epru 的 PCB 与 SCH_PAGE，过滤封装库与符号文档。模型只收到脱敏摘要、公开摘录与观察，未发送整个工程。

1. 确认目标为 CH32V003F4P6 三路温控。板上连接器、线束和外设分开计数。风扇和 NTC 探头不由板端插座自动包含。
2. 真实 BOM 共 15 组 35 个位号，全部与 PCB 对应。35 个器件通过唯一 ID 关联原理图。PCB RESET、LED_12V、LED_3V3 对应原理图 R3、LED1、LED2。未做完整网表或机械校验。
3. 制板前仍要从对应版本人工预览板框、孔、铜层和开窗，确认工艺。未核 Gerber 或打样。
4. 暂缓冲突项采购。C2、C3 标 22 µF，但 [C49678](https://www.lcsc.com/product-detail/C49678.html) 是 100 nF。R1/R7–9、R2/R10–12、R4–6 分别标 4.7 kΩ、1 kΩ、27 kΩ，却共用 [C17544](https://www.lcsc.com/product-detail/C17544.html) 的 20 Ω 料号。RESET 标 0 Ω，料号 [C17936](https://www.lcsc.com/product-detail/C17936.html) 为 4.7 kΩ。它跨 NRST 与 GND，先向作者确认是否留空。规则仅内置这三种已查规格，不代表通用商城自动校验。
5. U3～U5 为两针、U6～U8 为四针。CN1 的板上网络是 3V3、GND、SWDIO。插针需核对间距、键位和外壳。按作者说明断电试装，留意 R7～R9 可能顶住 2510 底座。别把 XH2.54 套用到所有器件。
6. 作者提示倒灌风险，不同时连接调试器与 DC。先确认供电隔离。CH32FAN_Temp_ADJ.hex 是候选，核清板版和固件对应关系。没有烧录。
7. U3～U5 的网络分别为 ADC1～ADC3，U6～U8 的第 4 脚分别与 Q1～Q3 的第 3 脚同网。作者提到固件顺序更正，丝印未更新。每路分别记录传感器位置、程序通道、风扇位置和观测，不凭板上排列推断。

## 模型与测试

文字服务共十个。新增 OpenAI、Google Gemini、MiniMax 中国与硅基流动。按需填控制台模型 ID 和自己的密钥。只有 DeepSeek 官方完成在线验证，其他九个只验证了请求构造与界面入口。视频定位与识图固定 DeepSeek。官方协议见 [DeepSeek](https://api-docs.deepseek.com/zh-cn/guides/tool_calls/)、[OpenAI](https://developers.openai.com/api/reference/resources/chat/subresources/completions/methods/create)、[Gemini](https://ai.google.dev/gemini-api/docs/openai)、[MiniMax](https://platform.minimaxi.com/docs/api-reference/text-openai-api)、[硅基流动](https://docs.siliconflow.cn/docs/api/chat-completions-post)。[yt-dlp](https://github.com/yt-dlp/yt-dlp) 为独立下载依赖，外部分发前需核查 FFmpeg 等再分发条款。

复测以项目 Python 分别运行 unittest discover -s tests/providers、tests/acceptance、tests/ui，使用 node --check 校验前端脚本。隔离桌面窗口打开真实工程快照和本地视频缓存，自动点击七步并核对取帧。尚无真人验收或实板验证。
