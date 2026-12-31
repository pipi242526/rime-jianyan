# 简言拼音 · Jianyan

面向紫毫九宫格、26 键全拼和 macOS 鼠须管的雾凇扩展。中文点按优先，支持中英混合候选和独立英文词表。共享词库在 GitHub 构建，设备保留个人学习记录。

[查词与分包](https://pipi242526.github.io/rime-jianyan/) · [下载稳定版](https://github.com/pipi242526/rime-jianyan/releases/latest) · [更新检查](https://github.com/pipi242526/rime-jianyan/actions) · [数据来源](SOURCES.md) · [测试报告](https://github.com/pipi242526/rime-jianyan/blob/stable/tests.json)

## 安装

### 紫毫

1. 备份已有方案和个人短语。原来装过聊天、京都或简言扩展包时，请先停用相同词库，保留原文件和学习记录。
2. 在「方案 → 远程导入」填入下表。将方案导入后选择「部署并启用」，在来源设置中选择每周自动更新。
3. 在「功能」里选择九宫格或 26 键全拼，需要英文时开启中英混输。万象语法模型仍在紫毫中管理，项目不附带模型。
4. 在备忘录按下表逐个试打。若远程方案与当前版本不兼容，切回内置雾凇拼音，按需要叠加 Jianyan-CN.zip。

| 项目 | 填写内容 |
|---|---|
| GitHub 仓库 | `pipi242526/rime-jianyan` |
| 分支 | `stable` |
| 配置目录 | `hare` |

[紫毫官方使用指南](https://hareime.com/guide) 说明了 GitHub 方案的导入和更新。自定义词库 ZIP 用于手动安装，单独导入 ZIP 没有配置远程跟踪。不同版本下的学习继承、切换布局和自动下载须以设备实测为准。首次切换前请保留内置雾凇。要回退，可重新导入指定历史版本的完整方案，先关自动更新。

### 怎么输入

| 键盘 | 按键或输入 | 预期候选 |
|---|---|---|
| 九键点按 | 9935 | 我知道了 |
| 九键点按 | 929326 | 我不知道 |
| 九键点按 | 749697 | 人工智能助手、AI助手 |
| 九键点按 | 749699 | 人工智能咨询、AI咨询 |
| 九键点按 | 32462226458 | 代码仓库、GitHub仓库 |
| 九键点按 | 98942692646462 | 无线网密码、Wi-Fi密码 |
| 九键划出字母 | chatgpt | ChatGPT |
| 全键盘 | githubcangku | GitHub仓库 |
| 全键盘 | dockerbushu | Docker部署 |
| 全键盘 | aizhushou | AI助手 |
| 全键盘 | apijiekou | API接口 |

九键按数字位置打中文，只有指定中文触发词会附带混合候选。英文可以划出字母或切至英文键盘。混合词按词表匹配，任意中英文整句仍受组句引擎、模型和个人历史影响。

### 常用打法

| 适用键盘 | 输入 | 可选结果 |
|---|---|---|
| 九键 | 92692 / 7484226 / 94267447426 | 早呀 / 睡饱 / 小时前 |
| 九键 | 按「可灵四点零」的拼音键位 | 中文在前，随后可选可灵4.0 |
| 26 键、Mac | mcp / llm / sql | MCP / LLM / SQL |
| 26 键、Mac | githubcang / dockerbu / macosxi | GitHub仓库 / Docker部署 / macOS系统 |
| 26 键、Mac | jintain / xuwxi | 今天 / 学习 |
| 字母输入 | xiaomisuqi / kelingsidianling | 小米SU7 / 可灵4.0 |
| 字母输入 | gptsidianyi / gptfourpointone | GPT-4.1 |
| 字母输入 | macosershiliu / ios er liu（连打） | macOS 26 / iOS 26 |

全键盘只为指定混输词增加较长的前缀。技术缩写完整输入才优先，继续输入可匹配更长的词。数字型号的字母编码支持逐位读法、两位数的中文读法和小数点。九键点按保留中文优先，纯中文 ZIP 仅含词表，九键专用同码排序、混输与纠错随完整方案提供。

### Mac

适用于已安装鼠须管和雾凇全拼的标准 macOS 用户目录。需要系统可用的 Python 3.9 或更高版本。先备份 `~/Library/Rime`。下载 [Mac 包](https://github.com/pipi242526/rime-jianyan/releases/latest/download/Jianyan-Mac.zip)，解压后在该目录运行以下命令。安装前可查看 `mac.py`。

```bash
/usr/bin/python3 mac.py check
/usr/bin/python3 mac.py install
```

check 从 stable 下载数据到临时目录，验证后用鼠须管试编译。install 添加独立词库、生成或调整本地词典挂载、保留 rime_ice 学习库，备份后重新部署，并安装当前用户的定时任务。既有 Ninan 和 AIME 同名增量挂载会被替代，原文件留在原地。冲突的自定义设置会中止安装。更新只下载三份数据和摘要，不拉取可执行脚本。Mac 不需克隆仓库或登录 GitHub。下载失败不改配置。每小时短暂检查一次，仅在距上次成功检查超过七天且设备处于空闲时联网。

```bash
/usr/bin/python3 "$HOME/Library/Application Support/Jianyan/update.py" pause
/usr/bin/python3 "$HOME/Library/Application Support/Jianyan/update.py" rollback
```

pause 暂停自动更新，rollback 暂停并回退最近一次词库变更。安装后的本地改动会阻止自动回退，备份保存在 `~/Library/Application Support/Jianyan/backups`。重新使用 install 可恢复自动更新。日志在同目录的 update.log。

从首版升级时，重新运行一次新版 Mac 包的 install 才会加入独立缩写表和本地冲突过滤。以后由本机更新器拉取数据。现有的个人短语和本地混输编码会保留，公共增量会避开这些编码及 user_local 中的同名中文词。已有拼写规则时沿用原规则。用户学习、外观、模型、同步设置和其他自定义文件无需上传。

## 更新与测试

- main 存放源文件。GitHub Actions 每日检查上游，每周对变更的来源重新构建，支持手动触发。stable 只存放通过测试的版本。出错时检查 Actions，历史稳定版本保留在 Releases。
- 词库按词面去重，口语、专业词和地名采用不同权重。保留原有拼音与九键快捷码，动态热词按月衰减，消失超过三个月移出动态表。经过人工筛选的固定种子保留。可在 data/exclude.txt 中逐行排除误收词条。
- 每次构建比较最新雾凇五份中文表与紫毫底库（含口语表）。comparison.json 仅记录词面数量，data/bridge.tsv 控制手选补词。data/protected.tsv 维护聊天词的读音和最低词频。tests.json 的 checks 记录聊天、技术缩写、拼写纠错、前缀和型号的逐键结果。previous 记录上一版在同一组用例上的成绩。对照上一稳定版时，常用话和快捷码不允许原首选丢失，五千高频词和两千聊天样本分别容许至多五个和三个原首选变化。
- 执行原生 Rime 候选回归、逐键试打、Mac 备份恢复演练、格式和压缩包检查。tests.json 中的三项数组分别表示样本数、首选命中、前八命中。prefix 表示测试串数、首选变化数、短码变化数。样本可能重叠。holdout 为另列的 100 条日常长句，stress 为 900 条组合句。混输测试使用本项目支持的词表样本，初版筛除了车牌等无关缩写。swipe 测的是字母进入九键引擎后的结果。测试没有模拟触屏、实际耗电或个人学习历史。
- 为保持兼容性，雾凇基础方案、Hare 改动与执行脚本使用校验锁定的版本。最新雾凇扩展、Ninan、万象、白霜、AIME、Essay 和 Linguist 独立取数。日本邮便按月检查。重大上游格式、许可和引擎变化需要人工处理。仓库无活动过久时 GitHub 可能暂停排程，可手动重启。
- 构建要求 macOS、Python 3.12、Node.js、gh、Xcode 命令行工具。安装 requirements.txt 后依次运行 `python3 scripts/sources.py`、`python3 scripts/sources.py fetch`、`python3 scripts/build.py`、`python3 scripts/test.py`、`python3 scripts/package.py`。仅构建过程使用联网和临时编译目录。产物在 out 和 build/release，个人用户目录不会进入打包路径。

## 项目边界

基于 [雾凇拼音](https://github.com/iDvel/rime-ice) 和 [紫毫公开配置](https://hareime.com/rime-ice) 的独立项目。原始来源、许可证和修改说明见 [SOURCES.md](SOURCES.md)。不要提交个人词库、私密短语、用户数据库或账号信息。
