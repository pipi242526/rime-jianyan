# 贡献指南

感谢参与改进 **简言拼音（rime-jianyan）**。本项目遵循「克制、低内存、防撞码、不碰个人数据」的原则，所有变更须经真实 Rime 引擎回归测试后才会进入 `stable`。

## 隐私红线（请务必遵守）

提交 Issue 或 Pull Request 前，请确认**不包含**以下内容：
- 个人 `userdb` / `*.userdb.txt` / `user.yaml` / `installation.yaml`
- 个人短语文件（`custom_phrase*.txt`）、私人地名/单位/姓名/联系方式
- 本机完整 `~/Library/Rime` 目录、同步目录路径或日志

个人场景词（校园、特定城市、专有业务术语等）请保存在仓库外的本机私人词库（如 Mac 的 `user_local.dict.yaml` / `jy_private.dict.yaml` 或紫毫「自定义词库」）。

## 常见贡献方式

- **排除误收词条**：在 `data/exclude.txt` 逐行追加需要移除的词面。
- **修正读音 / 保护常用聊天词权重**：在 `data/protected.tsv` 按 `词条<Tab>带空格拼音<Tab>最低权重` 维护。
- **补充通用跨端词或中英混输词**：在 `data/bridge.tsv`、`data/mixed.tsv` 或 `data/themes.txt` 添加确有普遍价值的公开词条。
- **反馈撞码 / 错音 / 退化**：使用 Issue 模板「词条 / 编码 / 回归反馈」提交复现按键与预期候选。
- **报告安装 / 更新 / 跨端问题**：使用 Issue 模板「安装 / 更新 / 跨端问题反馈」；Mac 用户建议先运行 `/usr/bin/python3 -B "$HOME/Library/Application Support/JianyanManual/mac.py" doctor` 并附上输出（已隐藏本机用户名路径）。

## 本地校验与提交流程

1. 修改 Python 脚本后先运行语法检查：
   ```bash
   python3 -m py_compile scripts/*.py
   ```
2. 完整构建与真实引擎回归（需 macOS、Python 3.12、Node.js、`gh`、Xcode CLT）：
   ```bash
   python3 -m pip install -r requirements.txt
   bash scripts/verify.sh
   ```
3. 禁止在未人工核验来源与 SHA-256 的情况下自动更新 `scripts/sources.py` 中的 `pins`。
4. 提交内容与派生发布均须遵守 [GPL-3.0](LICENSE) 并保留 [SOURCES.md](SOURCES.md) 及 `licenses/` 中的上游署名。


## 验收约定

本地先用 `git fetch origin stable` 获取对照版本，确保 gh 已经可以读取公开来源。使用项目专用的构建目录，核验流程会重建 out。只在临时数据目录中运行引擎，不导出个人词。修改混输时要覆盖英文表与混输表两条输入路径。提交新接入的简拼规则时请附公开测试例、同码正常词对照与受影响的旧首选数量。回归集保留在 tests，构建脚本不从回归句子生成词条。
