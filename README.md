<p align="center">
  <img src="docs/assets/forgelab.svg" width="100%" alt="ForgeLab · 芯片到排线接口的走线示意">
</p>

<h1 align="center">ForgeLab · 开源硬件复刻助手</h1>

<p align="center">
  把作者的说明、嘉立创 EDA 工程、采购清单和固件串起来。<br>
  <strong>知道该买什么、焊在哪里、下一步怎么查。</strong>
</p>

<p align="center">
  <a href="#在板上看懂电路">看演示</a>　·　
  <a href="#一分钟离线体验">离线体验</a>　·　
  <a href="#启动桌面端">启动桌面端</a>　·　
  <a href="#跟着做一次">跟着做一次</a>　·　
  <a href="#目标验收表">目标验收表</a>　·　
  <a href="https://github.com/b1138549737-lgtm/ForgeLab/commits/main/">开发记录</a>
</p>

<p align="center">Windows · 0.3.0 源码预览　｜　<a href="https://oshwhub.com/activities/ai-hardware-tool-ecosystem">工具生态赛道</a> · #嘉立创EDA AI生态热身赛</p>

## 在板上看懂电路

下面是 ForgeLab 读取 [kakaka 的 3Plus 宏键盘](https://oshwhub.com/kakaka/3Plus) 主板后截取的桌面界面。试着从整块板找到排线接口，再跟着一条走线看它通向哪里。

![ForgeLab 深色演示模式，宏键盘的接口和芯片悬在对应焊盘上方](docs/assets/assembly.png)

**看装配层次**　分开显示裸板、低矮器件、芯片和接口。焊盘位置来自 PCB，器件高度和装配顺序为示意。

| **追电源** · 四步循环演示 | **看引脚** · 真实 STEP 模型 |
| :---: | :---: |
| ![从输入储能到反馈分压，逐段高亮升压电路](docs/assets/power.gif) | ![透视 FPC1 的外壳，查看焊盘与引脚选择器](docs/assets/pin.png) |
| 从 FPC1 的 1 脚追溯升压电路，观察每一步涉及的器件。 | 透过外壳看焊盘。这里有 10 个触点和 2 个固定脚，别把它当成 12 芯接口。 |

动图由四张操作截图顺序播放。想看清走线？[放大电源路径](docs/assets/power.gif) · [放大接口细节](docs/assets/pin.png) · [查看网络追踪实测](docs/Studio72.md)

## 文件校验通过，为什么屏幕还是黑的？

假设你拿到了 B 版板子和一份完整的 A 版固件包。包里的文件一个字节也没坏，可图纸上屏幕的数据线接在 **GPIO10**，固件构建时用的却是 **GPIO8**。

ForgeLab 分开核对两件事。先看文件和构建清单是否相符，再看清单里的引脚和图纸能否对上。缺少构建记录时，它会告诉你还需要向作者索取什么。**单凭一个 BIN 文件，无法确认它适配哪块板。**

## 一分钟离线体验

有 Python 和仓库源码就能运行。无需安装第三方包、登录 EDA、连接硬件或配置模型。首次获取源码可用 Git，也可以下载仓库 ZIP 后在解压目录打开 PowerShell。

```powershell
git clone https://github.com/b1138549737-lgtm/ForgeLab.git
cd ForgeLab
```

在仓库根目录运行以下命令。再次运行时请换一个未占用的报告文件名。

```powershell
python -B -X utf8 judge.py --report result.json
```

| 案例 | 改变了什么 | 预期结果 |
| :--- | :--- | :--- |
| T1 | A 版图纸配 A 版整包 | `SCOPED_MATCH` · 文件、SDA 和 SCL 均一致 |
| T2 | 换成 B 版图纸，保留 A 版整包 | `SIGNAL_CONFLICT` · 文件通过，SDA 为 10 对 8 |
| T2-recheck | 保留 B 版图纸，换成 B 版整包 | `SCOPED_MATCH` · 两条线重新一致 |
| T3 | 仅替换同名 BIN | `FILE_MISMATCH` · 停止推断引脚 |
| T4 | 缺少构建记录 | `UNKNOWN` · 提示补件 |

这些是运行时构造的测试输入，不含可烧录固件。`result.json` 保留判定依据。检查范围仅限示例指定的两条信号，不能证明整机能点亮。 [复现说明](docs/replay55.md) · [判定代码](src/check/compatibility.py)

## 启动桌面端

在 Windows 上准备 Python、WebView2 和可联网安装依赖的环境。开发机使用 Python 3.14.2。在仓库根目录执行，已有专用 `.venv` 时跳过第一行。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r src/agent_lab/requirements.txt
.\ForgeLab.cmd
```

首次启动会看到空白工作区。粘贴立创开源硬件平台的项目链接，先对照作者原文检查版本和缺失附件，再按需要补充资料。重开时从本地工作区继续。

| 手里有什么 | 在「工程核对」里怎么做 | 能得到什么 |
| :--- | :--- | :--- |
| 项目链接 | 先看作者说明，确认主板名称和版本 | 资料目录与待确认项。链接本身无法确定焊点 |
| 嘉立创 EDA 专业版工程 | 在桌面专业版双击目标 PCB，看到铜线后选「读取已打开的 PCB」，核对窗口和板名 | 按位号对照板图、原理图和可用的单板 BOM |
| 标准版 PCB 源文件 | 选「标准版 PCB JSON」，需要时再补同版 BOM | 二维焊盘定位。单个 JSON 不包含独立 BOM 或真实 STEP |

<details>
<summary><strong>可选配置 · 专业版 CLI、真实三维模型与 AI 助手</strong></summary>

- **专业版**　让启动 ForgeLab 的终端能在 PATH 找到 `lceda-pro.exe`。切换工程或修改设计后重新读取。不要仅凭相同的 PCB 页面名称选择会话。
- **三维装配**　源码环境还需要 Node.js 和 npm。按下方命令准备本地 STEP 解码器，再在板图选择位号，进入「3D 装配」读取真实 STEP。模型中缺件或重名时，回到二维焊盘核对。[模型匹配条件](docs/Studio67.md)
- **AI 助手**　按需配置自己的模型凭据。下方实测使用 DeepSeek 官方 API，调用可能产生费用。发送前核对摘要和图片预览。请勿把密钥、工作区数据库、私人照片或烧录备份提交到仓库。

```powershell
npm.cmd install --prefix .forgelab-build/cad67 --ignore-scripts --no-audit --no-fund occt-import-js@0.0.23
```

</details>

## 跟着做一次

### 3Plus 宏键盘 · 从一份采购清单追到一个焊盘

复制 [3Plus 项目链接](https://oshwhub.com/kakaka/3Plus) 到工作区。这个项目有主板和显示板，**两块板上都有 FPC1**。先选板，再说位号。

| 复刻阶段 | 你要做的事 | 什么时候继续 |
| :--- | :--- | :--- |
| 01　了解项目 | 找到作者的主板、显示板和排线说明 | 能说清自己要做的版本 |
| 02　工程核对 | 在专业版选中 `pcb_main`，回到向导读取 | 工程名、PCB 页和目标板相符 |
| 03　PCB 打样 | 对照板框、开槽和作者的制板说明 | 制板文件来自同一版，未确认前先不下单 |
| 04　元件采购 | 分板查看 BOM，核对两个 FPC1 的型号、安装面和排线 | 同名位号没有被当成同一种料合并 |
| 05　焊接装配 | 搜索主板 FPC1，放大焊盘，对照 1 脚标记 | 能在板图与实物上辨认同一端 |
| 06　固件烧录 | 对照主控、板版和作者发布说明 | 能确认固件配套，写入前另行备份和确认 |
| 07　通电验收 | 按作者说明逐项检查显示和按键，记录异常 | 实际观察结果与预期逐项对照 |

在焊接装配阶段，打开助手，试试连续问两个问题。

> 主板 FPC1 的电源从哪里来？
>
> 那第 6 脚 MOSI 信号到哪里去？

![ForgeLab 焊接向导和三维板图并排显示，FPC1 第 6 脚的 MOSI 分支已高亮](docs/assets/mosi.png)

图中橙色是顶层，青色是底层，粉色标出过孔。沿着 MOSI 网络，可以看到 **18 段走线、3 个过孔**，以及同网的其他接口。

在本次主板工程中，第 6 脚所在网络还连到 **U3 的 21 脚**。可以切换网络查看高亮的走线、过孔和焊盘。助手负责解释，板图上的位置由本机工程数据决定。物理脚号不能直接当作 GPIO 编号，动画播放顺序也不能证明信号方向。

**本次工程读取**　51 个位号 · 26 组 BOM · 49 个位号可关联三维模型。没有匹配的两个位号仍需回看二维板图。[三维读取记录](docs/Studio67.md) · [网络追踪记录](docs/Studio72.md)

### 电源模块 · 同样叫 C2，哪个焊盘是输出？

在两份不同的工程中，输出网络分别落在 [MT3608 升压板](https://oshwhub.com/gezhe7/mt3608-mini-boost-12v) 的 **C2.2** 和 [MP1584 降压板](https://oshwhub.com/pezer/12-5v-jiang-ya-mo-kuai) 的 **C2.1**。照搬上一个项目的脚号就会选错位置。

用「输出不正常，能用万用表模拟排查供电结构吗？」开始，先选稳压器，再录入模拟输入和输出。也可以用 [AMS1117 标准版工程](https://oshwhub.com/zzh335200/asm1117) 体验二维定位。[查看三份工程的测点、首次失败与回归记录](docs/Studio74.md)

> [!IMPORTANT]
> 以上是工程文件复核和模拟排查。尚未完成真人从采购到实物通电的全流程验收。AI 建议、三维预览和模拟读数都不能替代实物检查。

## 目标验收表

| 目标 | 验证方法 | 当前结果与限制 |
| :--- | :--- | :--- |
| 从零散资料整理复刻步骤 | [三位作者的纯链接测试](docs/Workspace56.md) | 早期测试 21 步中 10 步有引用，资料不足时需要补件 |
| 识别拿错固件包并引导复查 | [离线案例](#一分钟离线体验) | 5 项可运行，覆盖一致、冲突、换包恢复、文件替换和缺证据 |
| 串联嘉立创 EDA、采购与焊接 | [分体键盘配置记录](docs/development.md) | 切换主控位置会更新 0 Ω 用量和装配分组，其他工程需另验 |
| 按真实板图解释电路 | [3Plus 路径复核](docs/Studio72.md) | 已核对支持的几何，复杂铺铜和内层等未确认部分不补画 |
| 根据反馈缩小故障范围 | [三种电源结构](docs/Studio74.md) | 已验证模拟读数与测点定位，未验证真实故障维修 |

## 开发与反馈

[复刻流程](docs/replication-flow.md) · [工程结构](docs/development.md) · [桌面工作台](docs/Studio64.md) · [提交历史](https://github.com/b1138549737-lgtm/ForgeLab/commits/main/) · [反馈问题](https://github.com/b1138549737-lgtm/ForgeLab/issues)

遇到问题时，请附上**公开项目链接、板版、所在步骤、预期与实际结果**，并注明使用标准版还是专业版。请先移除截图中的账号和私人路径。

仓库提供源代码与离线案例。第三方工程、作者图片、固件和本机实测数据库未随仓库分发，依赖这些资料的测试需另备输入。引用的项目资料请遵守原作者的授权条件。
