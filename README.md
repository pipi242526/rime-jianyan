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

适用于已部署雾凇全拼的鼠须管，使用标准用户目录和 macOS 可用的 Python 3.9 以上环境。先备份 ~/Library/Rime。解压 [Mac 包](https://github.com/pipi242526/rime-jianyan/releases/latest/download/Jianyan-Mac.zip)，保留整个文件夹。

- 双击「安装简言.command」安装下载包里的词库，支持离线安装。
- 以后双击「更新简言.command」从 stable 拉取三份数据并校验。安装器只在手动操作时运行，不注册定时任务。
- 手动更新器只下载清单和数据文件，不下载执行远程脚本。更新器自身升级时需换用新版 Mac 包。
- 个人短语、本地混输码和 user_local 词条优先。已有拼写策略会保留。旧 Ninan、AIME 同名扩展挂载由简言接管，原词表文件保留。
- 安装前会在临时目录编译，安装后等待鼠须管编译表与验证版一致。备份位于 ~/Library/Application Support/JianyanManual/backups。回退前会核对本地文件，发现改动时停止覆盖。

也可以在解压目录内按需使用命令行。四个操作相互独立。

    /usr/bin/python3 -B mac.py check
    /usr/bin/python3 -B mac.py install
    /usr/bin/python3 -B mac.py update
    /usr/bin/python3 -B mac.py rollback

**旧版迁移**　曾经运行旧版定时安装器的用户可先执行以下命令，仅卸载简言自己的后台任务，保留已安装词库和历史备份。已经移除的设备可跳过此步。

    launchctl bootout "gui/$(id -u)/org.rime.jianyan.update"
    mv "$HOME/Library/LaunchAgents/org.rime.jianyan.update.plist" "$HOME/Library/Application Support/Jianyan/retired.plist"

### 可选的 Plum 配方

已安装 [Plum 2 / rime-cli](https://github.com/rime/plum) 时，可以在新版 Mac 包的解压目录内使用下列两条命令。配方只把四份公共文件提取到独立工作区，第二步再按本机雾凇底库与个人自定义去重安装。请保留 @stable 分支名。

    rime install --workspace "$HOME/Library/Caches/JianyanPlum" pipi242526/rime-jianyan@stable
    /usr/bin/python3 -B mac.py install "$HOME/Library/Caches/JianyanPlum/src/mac"

### 词表和隐私

- 紫毫共用一张中文表，九键单独挂载 446 个数字快捷码和完整码排序。26 键独立处理拼写、缩写与混合前缀。桌面词表按雾凇重新生成，九键降权仅用于单独发布的纯中文扩展包。移动端中英混输按完整英文输入匹配，桌面沿用雾凇英文补全和个人配置。
- 紫毫的两个布局分别使用不同的拼写索引，都指向设备内的 rime_ice 学习库。普通中文选词可以互相学习。固定快捷码、词表候选和学习记录是不同数据。实际继承还取决于紫毫是否在更新时保留原用户目录。同一设备请优先原地更新并保留原方案备份。
- Mac 继续使用自己的本地学习库。简言没有跨设备学词同步功能。已有的个人同步设置由用户管理。构建时只使用公开词库与测试输入。自动化测试在一次性目录内验证双向学习、重启和旧版学习库兼容性，仅将检查结果写入报告。
- 发布范围限定为生成的公开词库、说明、安装器和测试结果。学习库、个人短语、系统配置、同步目录和语法模型均排除在发布范围外。


## 更新与测试

[分平台回归](https://github.com/pipi242526/rime-jianyan/blob/stable/tests.json) · [资源测量](https://github.com/pipi242526/rime-jianyan/blob/stable/performance.json)

测试分别对照上版的 Mac、26 键与九键候选。资源报告记录 macOS 实际编译及逐键试打进程的耗时、峰值常驻内存和编译后二进制体积。两个紫毫布局共用一次部署，体积和编译用时只计一次。iPhone 真机表现须另测。

- main 存放源文件。GitHub Actions 每日检查上游，每周对变更的来源重新构建，支持手动触发。stable 只存放通过测试的版本。出错时检查 Actions，历史稳定版本保留在 Releases。
- 词库按词面去重，口语、专业词和地名采用不同权重。保留原有拼音与九键快捷码，动态热词按月衰减，消失超过三个月移出动态表。经过人工筛选的固定种子保留。可在 data/exclude.txt 中逐行排除误收词条。
- 每次构建比较最新雾凇五份中文表与紫毫底库（含口语表）。comparison.json 仅记录词面数量，data/bridge.tsv 控制手选补词。data/protected.tsv 维护聊天词的读音和最低词频。tests.json 的 checks 记录聊天、技术缩写、拼写纠错、前缀和型号的逐键结果。previous 记录上一版在同一组用例上的成绩。对照上一稳定版时，常用话和快捷码不允许原首选丢失，五千高频词和两千聊天样本分别容许至多五个和三个原首选变化。
- 执行原生 Rime 候选回归、逐键试打、Mac 备份恢复演练、格式和压缩包检查。tests.json 中的三项数组分别表示样本数、首选命中、前八命中。prefix 表示测试串数、首选变化数、短码变化数。样本可能重叠。holdout 为另列的 100 条日常长句，stress 为 900 条组合句。混输测试使用本项目支持的词表样本，初版筛除了车牌等无关缩写。swipe 测的是字母进入九键引擎后的结果。测试没有模拟触屏、实际耗电或个人学习历史。
- 为保持兼容性，雾凇基础方案、Hare 改动与执行脚本使用校验锁定的版本。最新雾凇扩展、Ninan、万象、白霜、AIME、Essay 和 Linguist 独立取数。日本邮便按月检查。重大上游格式、许可和引擎变化需要人工处理。仓库无活动过久时 GitHub 可能暂停排程，可手动重启。
- 构建要求 macOS、Python 3.12、Node.js、gh、Xcode 命令行工具。安装 requirements.txt 后依次运行 `python3 scripts/sources.py`、`python3 scripts/sources.py fetch`、`python3 scripts/build.py`、`python3 scripts/test.py`、`python3 scripts/package.py`。仅构建过程使用联网和临时编译目录。产物在 out 和 build/release，个人用户目录不会进入打包路径。

## 项目边界

基于 [雾凇拼音](https://github.com/iDvel/rime-ice) 和 [紫毫公开配置](https://hareime.com/rime-ice) 的独立项目。原始来源、许可证和修改说明见 [SOURCES.md](SOURCES.md)。不要提交个人词库、私密短语、用户数据库或账号信息。
