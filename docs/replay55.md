# ForgeLab · 配套检查独立复现包

#嘉立创EDA AI生态热身赛

这是主产品中图纸与固件核对的一组离线练习。只含自制模拟材料的生成器和检查源码，不含桌面程序、真实工程、烧录文件或任何个人数据库。Windows 解压后在本目录打开终端，使用 Python 3.11 或更高版本。无需安装依赖。

```powershell
python -B -X utf8 judge.py --report result.json
```

结果文件名需未被占用。退出码 0 表示以下预期均通过。检查 result.json 的 reports、file_check 和 signal_checks。模拟样本没有固件执行能力。

|案例|应观察到的结果|
|---|---|
|T1|图纸 A 与包 A 一致，SDA 8 和 SCL 9|
|T2|图纸 B 与包 A 文件指纹匹配，但 SDA 10 与 8 冲突，SCL 均为 9|
|T2-recheck|换整包 B，SDA 均为 10，原报告保留|
|T3|同名文件被替换，文件不匹配，两线均未评估|
|T4|文件指纹匹配但缺可移植记录，配套关系未知，来源显示 mixed|

如需联网，先阅读 judge.py 的 prompt 与 src/help/summary.py。仅在决定付费向官方 DeepSeek 发送五条固定示例摘要后使用下列命令。使用进程环境 FORGELAB_DEEPSEEK_KEY 或已有 Windows 本机 ForgeLab 凭据，密钥不填在命令行、不入仓。实际模型名看返回字段。AI 的文字不得替代本地结论。

```powershell
python -B -X utf8 judge.py --deepseek --report ai-result.json
```

完整开发目录另有 --real 选项，使用已归档的嘉立创 EDA 网表和构建包。此独立练习包不含这些材料。