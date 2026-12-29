# Studio 107 本地发布验收

只对本仓库刚刚自行构建的可信 Windows 产物运行。脚本会执行安装器的 `--verify`，禁止用于下载或导入的程序。先完成 build.ps1 和 installer.ps1，验收时暂停重新构建。需 Python 3.11 或更高版本，使用标准库。

在仓库根目录选择一种模式运行。普通模式不验证签名。

```powershell
python -B -X utf8 tools/studio64/release107.py
```

如已对主程序和安装器签名，改用以下命令。主程序应先签名再制包，安装器在制包后签名。脚本只调用系统 Get-AuthenticodeSignature 检查两者的状态和证书，不创建签名、不读取私钥。系统信任策略可能涉及联网验证。Valid 不表示已核实特定发布者。

```powershell
python -B -X utf8 tools/studio64/release107.py --require-signature
```

## 判定与复验

1. 从根目录 VERSION 与 PREVIEW 读取版本，核对对应 dist/Studio预览号/ForgeLab 下的版本文件、程序及许可声明。
2. 流式逐字节比较 ZIP 与暂存目录中的全部文件，拒绝缺失、额外、重名、异常路径和链接。检查当前 C# 编译器使用的带长度前缀的 ZIP 字节是否存在于安装器内。此项不解析完整 PE 资源表，也不证明程序可信。
3. 如要求验签，先验证两个程序。运行安装器自检，每次外部命令限时 180 秒。再核对 SHA256 与暂存目录，捕获验收期间的产物变化。
4. 退出码 0 表示通过。在 dist/Studio107（随 PREVIEW 变化）写入 SHA256SUMS.json，仅含版本、文件数、验签状态、自检结果，以及两个程序和 ZIP 的固定文件名与 SHA256。主程序位于 ForgeLab 子目录。相同清单可重复验收，已有不同清单则失败。先将旧版完整产物和清单另行归档，再重新构建。失败时旧清单只对应旧产物。

自检不进行真实安装，不覆盖独立电脑安装、WebView2 启动、升级、卸载、许可与隐私审查。清单本身未经签名，不用于证明来源。

## 独立回归

```powershell
python -B -X utf8 -m unittest discover -s tests/environment -p test_release107.py
```

临时 ZIP 和目录真实读写，外部命令全部模拟。覆盖版本不符、内容与文件集变化、旧安装器、超时、签名检查、运行中变更、清单隐私与禁止覆盖。模拟通过不能替代实包验收。
