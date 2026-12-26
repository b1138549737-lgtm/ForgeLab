# ForgeLab · Pydantic AI 与 OpenCode Go 兼容性实测

本次是独立命令行实验，未修改 Windows 0.1.12 的模型请求流程。所有测试均使用当前工作树。实验模块依赖尚未独立提交的 ForgeLab 源文件，请勿只复制实验目录。

本文记录早期静态版。当前命令行会调查关联公开仓库、附件及动态页面，见 [P0 更新](agent-p0.md)。

## 验证方法

Windows、Python 3.14.2、pydantic-ai-slim 2.83.0、OpenAI SDK 3.74.1、httpx2 2.18.1。在 Go 的 OpenAI 兼容端点使用 deepseek-v4.1-flash，关闭思考，禁用 SDK 自动重试。Pydantic AI 生成工具定义、执行本地工具、处理类型验证和重试。httpx2 的 MockTransport 作为适配器把请求交给项目现有 _request，通过真实 TLS 发往 Go。仅离线测试替换 _request。SDK 接收占位密钥，实际密钥只在原有传输层鉴权。未改变系统 Python。

1. 随机值验证使用本地工具生成 12 位十六进制随机串并返回固定数量 7。模型事前无随机值。第一次调用 read_fixture，第二次通过 finish 提交，两个字段完全一致。两次 HTTP 200。证明该组合可使用工具并返回受类型约束的结果。未验证流式、视觉、多模型或服务端原生 JSON Schema。
2. 仅从搜索结果中取 URL，排除仓库已有记录。首批 4 个链接，后续 3 个新链接。无专用文档、预整理 BOM 或按项目编写的规则。第二批已调整读完正文的策略，不能当作相同条件的单次盲测。三个机械键盘项目令样本偏向键盘。
3. 受控工具只从用户指定的一页立创公开 HTML 构建目录，模型按编号读取正文 P、表格 T 和资源描述 R。正文限 26000 字符，单次最多五段。静态页面可能漏掉动态区块。模型看到的是脱敏线索，不能浏览任意 URL，无法证实附件内容、视频或真实下载状态。
4. 首轮 Muse Cube 漏读 P6。增加覆盖检查后，模型提前完成时可要求重读。第二次发现六层板、芯片纠错、屏幕和打印信息。AirCube 虽已读取原文，但安装与软件要点仍被挤出。最终回归让同一 Agent 分两次独立调查采购加工与制作流程。每次最多 6 个模型请求，整个项目设置 240 秒等待上限。两次调查可能重复或互相矛盾，未做自动合并下单。
5. 判断引用所属资料段是否真的读过，短摘录是否在段中，是否仅为空表占位。随后对可读摘要再拦截命令、烧录动作和引用难以证明的参数。引文匹配不等于语义正确，可能漏报和误拦。输出只供复核，不能直接用于接线、烧录或采购。

## 最终回归（不是新增盲测样本）

|公开项目|秒|请求|引用匹配条数|保守筛选后|对照重点|
|---|---:|---:|---:|---:|---|
|[AirCube](https://oshwhub.com/wandaeda/aircube)|40.91|6|22|6|主板需 30 PIN，外壳随屏幕变化。捕获烧录命令，限制展示。|
|[Muse Cube](https://oshwhub.com/dydcyy/mp3-based-on-stm32)|35.08|6|24|19|识别 TPS22918 纠错及紧固件。装配顺序提到制作面板，任务中未保留 0.8 mm 面板规格。|
|[STM32 机械臂](https://oshwhub.com/35.41/ji-yu-stm32-de-ji-xie-bi)|21.31|4|18|15|识别排针方向与螺丝。作者描述自己画封装，模型推断复刻者必须重画板，缺乏证据。|
|[EPD4.2](https://oshwhub.com/bitshen/4-2inchedp)|31.32|4|22|14|识别 WF42 屏幕及天气服务依赖。未检查 GitHub 源码。|
|[PH60](https://oshwhub.com/alt0191/ph60-rev2_multi)|28.86|4|24|23|识别立创工程仅占位，需找作者生产资料。多次重复相同提醒。|
|[QMK 87](https://oshwhub.com/yzh5256/project_zujzfrhe)|21.98|4|24|13|识别定位板、外壳和固件线索。静态附件空表不能说明作者没有上传。|
|[Cherish-75](https://oshwhub.com/caiyahoho/Cherish-75)|25.86|4|24|17|识别定位板选项和磁铁尺寸。把支持焊接或热插拔误读成轴座须同时满足二者。|

全部 14 个调查回合均返回结构化结果。32 次 HTTP 200，返回的模型标识一致，接口累计报告 94987 tokens。墙钟时间中位数 28.86 秒，包含页面读取和两次调查，不含环境启动。两轮合计 161 条候选，3 条未通过引文检查，余 158 条中 107 条通过第二层过滤。含重复和部分错误，不是准确率。AirCube、Muse Cube 的制作轮有未读表，采购轮读过。无预先标注的标准答案。没有测试真人复刻或硬件。

## 本地复测

在 ForgeLab 根目录的 PowerShell 中，使用已建立的独立环境。仅对明确允许提交给 Go 的公开页面运行。命令行的联网测试直接读取当前剪贴板中的 Go 密钥，其他测试不需要密钥。网络命令可能计入订阅用量。默认不启动浏览器、不下载附件、不操作硬件。

```powershell
$py = '.\.forgelab-build\agent020\Scripts\python.exe'
$env:PYDANTIC_AI_NO_BANNER='1'
$env:PYDANTIC_AI_NO_VERSION_CHECK='1'
& $py -B -X utf8 -m unittest src.agent_lab.test_lab
# 以下两条联网
& $py -B -X utf8 -m src.agent_lab.go
& $py -B -X utf8 -m src.agent_lab.trial --confirm-public-go https://oshwhub.com/wandaeda/aircube | Set-Content -Encoding utf8 .forgelab-build/agent020/new-run.jsonl
& $py -B -X utf8 -m src.agent_lab.review .forgelab-build/agent020/new-run.jsonl .forgelab-build/agent020/new-review.txt
```

实验依赖见 src/agent_lab/requirements.txt。本机记录位于 .forgelab-build/agent020 的 blind.jsonl、second.jsonl、split.jsonl。原始模型输出可能包含错误指令，仅供研发审计。对外不公开。后续优先做逐项证据、同版去重和受控的二级资源读取。