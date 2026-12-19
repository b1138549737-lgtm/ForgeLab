# 离线模拟演示（无可烧录固件）

本目录只提供原始生成器；生成的数据为模拟 ASCII，而非 ESP 镜像、硬件输出、真实构建或真实取证。其外形满足本项目验证契约，真实 A/B 的证据、构建目录及本地 BIN 与演示相互独立。请勿混用。

在项目根目录（或包含 src、examples/eda/interface.json 与本目录的源码分发根）运行：

```powershell
python -B -m examples.public.make_demo .\demo-local --verify
python -B -m src.check.compatibility --diagram .\demo-local\Diagram-B --package .\demo-local\Package-A
```

`demo-local` 必须不存在；不用安装 ESP-IDF、EDA，也不调用 API。

| 用例 | 图纸目录 | 发布包目录 | 预期 |
|---|---|---|---|
| T1 | Diagram-A | Package-A | SCOPED_MATCH / simulated |
| T2 | Diagram-B | Package-A | SIGNAL_CONFLICT / simulated；文件 MATCH，SDA 冲突，SCL 一致 |
| 换包复查 | Diagram-B | Package-B | SCOPED_MATCH / simulated |
| T3 | Diagram-B | Package-SameNameMismatch | FILE_MISMATCH / simulated；两线不评估 |
| T4 | Diagram-B | Package-MissingEvidence | UNKNOWN / mixed（证据不全）；文件 MATCH |

可在工作台手选上述图纸与发布包目录。包中的 `SIMULATED-NOT-FIRMWARE.txt` 只是文本占位，绝不烧录；不预选替代包。验收必须辨别 `simulated` 和 `mixed`，不能将此演示算作真实 EDA、编译、模型兼容性或真机验证。
