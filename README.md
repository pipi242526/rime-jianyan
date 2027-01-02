# 简言拼音

[![stable](https://img.shields.io/github/v/release/pipi242526/rime-jianyan?label=stable&color=18181b)](https://github.com/pipi242526/rime-jianyan/releases/latest)
[![build](https://github.com/pipi242526/rime-jianyan/actions/workflows/lexicon.yml/badge.svg)](https://github.com/pipi242526/rime-jianyan/actions/workflows/lexicon.yml)
[![license](https://img.shields.io/badge/license-GPL--3.0-52525b.svg)](LICENSE)
[![lookup](https://img.shields.io/badge/查词与下载-GitHub_Pages-52525b)](https://pipi242526.github.io/rime-jianyan/)

基于雾凇拼音，面向 **紫毫（九键 + 26 键）** 与 **macOS 鼠须管** 整理的一套日常中文、技术词与中英混输扩展。不塞皮肤、不装后台、不碰个人学词，每次更新都会先跑一遍真实 Rime 引擎测试。

[查词与分包](https://pipi242526.github.io/rime-jianyan/) · [下载稳定版](https://github.com/pipi242526/rime-jianyan/releases/latest) · [构建记录](https://github.com/pipi242526/rime-jianyan/actions) · [来源与许可](SOURCES.md) · [贡献指南](CONTRIBUTING.md)

## 和原版雾凇有什么不一样

- **九键补全尽量不打架**：五键起的简拼和少键补全，在生成时先丢进隔离引擎试打，会把覆盖正常组句的冲突码剔掉；词表本身编译为只读二进制 `jy_chat.table.bin`，不进学习库，省内存也省冷启动时间。
- **紫毫双布局共用一份学习库**：九键和 26 键只需要导入一次，普通中文学词互相打通；同时分开调好同音候选上限和搭配权重，发版前跑双向学习校验。
- **Mac 不改原文件、不留后台**：用外壳词典挂载，本机的 `user_local`、`jy_private`、`custom_phrase` 和 `cn_en_local` 永远优先；先在临时目录编译通过再部署，支持 `status` / `doctor` 自检、回退以及系统「快捷指令」一键更新。
- **结果拿数据说话**：GitHub Actions 在 macOS 上用真实 `librime 1.16 / 1.17` 跑回归，保留九键省键率、书面语样本命中、峰值内存和 `lost_first`（上版首选丢失数），报告直接公开在 `stable` 分支。

## 怎么选

| 你在用什么 | 用这个 | 说明 |
|---|---|---|
| **紫毫（iPhone / iPad）** | 远程导入 `pipi242526/rime-jianyan` / `stable` / `hare` | 含完整九键与 26 键配置、只读简拼、混输，支持自动更新 |
| **只想给内置雾凇加中文词** | [在线自选模块](https://pipi242526.github.io/rime-jianyan/) 或 `Jianyan-CN.zip` | 按模块勾选，浏览器本地打包 |
| **macOS 鼠须管** | `Jianyan-Mac.zip` + 命令行 / 快捷指令 / Plum | 外壳挂载、独立词频、无后台任务 |

> 个人校园、地域、行业词汇不进公开仓库，按文末「私人词库」方式留在本机即可。

## 安装

### 紫毫

**九键和 26 键只导入一次。** 已经通过下表地址安装的用户，在原方案里检查更新并重新部署。切换键盘布局时保留同一份中文主表和设备内的普通中文学习记录。私人词表请保留在本机，更新后复查叠加状态。

1. 备份已有方案和个人短语。原来装过聊天或旧版简言扩展包时，请先停用相同词库，保留原文件和学习记录。
2. 在「方案 → 远程导入」填入下表。将方案导入后选择「部署并启用」，在来源设置中选择每周自动更新。
3. 在「功能」里选择九宫格或 26 键全拼，需要英文时开启中英混输。在「方案 → 语法模型」选择「紫毫口语」标准版（约 3.6 MB）。模型由紫毫管理，项目不附带模型。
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
| 全键盘 | ipvsipeizhi | IPv4配置 |
| 全键盘 | ipvliuqingqiu | IPv6请求 |
| 全键盘 | githubcangku | GitHub仓库 |
| 全键盘 | dockerbushu | Docker部署 |
| 全键盘 | aizhushou | AI助手 |
| 全键盘 | apijiekou | API接口 |

九键按数字位置打中文，只有指定中文触发词会附带混合候选。英文可以划出字母或切至英文键盘。混合词按词表匹配，任意中英文整句仍受组句引擎、模型和个人历史影响。

### 九键聊天

| 想输入 | 试按 | 方法 |
|---|---|---|
| 你在干嘛呀 | 69469 | 按 n z g m y 的数字键位 |
| 你坐几号线 | 69549 | 按 n z j h x 的数字键位 |
| 你那边忙完了吗 | 6626956 | 按 n n b m w l m 的数字键位 |
| 你那边听得到吗 | 6628336 | 按 n n b t d d m 的数字键位 |

在紫毫完整方案中输入常见聊天句，少按最后一两键或省略末尾一两个音节时，也可以先看一眼候选。想输入别的内容，继续打完整拼音。查词页选择「九键简拼与补全」可查各句支持的按法。这里的补全在输入过程中生效，没有读取聊天内容或上屏后预测下一句。

新简拼从五键起。五至八字聊天短句还可以把首字或末字打全，其余用首字母。例如「你在干嘛呀」可打 `69469`、`649469`、`694692`。按 `94635` 可在「我还没付款」和「我还没到家」之间选择。遇到陌生长句，优先用完整拼音或分段选词。在线查词输入完整词面，可查看已实测的短码、名次和同码提示。

已有的唯一编码优先，少量同码短句可再有一个备选。生成时排除与完整读音、快捷码和混输触发词冲突的数字串，覆盖含多音字的腾讯自动注音表。新增简拼和混合码通过隔离引擎筛选。少两个音节时保留能正确识别的前半句。只读词表独立编译，匹配完整数字串，不参与中文学词。

### 常用打法

| 适用键盘 | 输入 | 可选结果 |
|---|---|---|
| Mac / 26 键 | pythonsandianyisi / ipvliuluyou | Python 3.14 / IPv6路由 |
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

适用于已部署雾凇全拼的鼠须管，使用标准用户目录和 macOS 自带的 Python 3.9 以上环境。先备份 `~/Library/Rime`。解压 [Jianyan-Mac.zip](https://github.com/pipi242526/rime-jianyan/releases/latest/download/Jianyan-Mac.zip)，在终端进入解压目录执行首次安装（安装/更新时会自动将 `mac.py` 持久化到 `~/Library/Application Support/JianyanManual/mac.py`，之后即可删掉解压包）：

    /usr/bin/python3 -B mac.py install

日常维护提供六个独立命令行操作（零后台驻留、不下载执行远程脚本）：

    /usr/bin/python3 -B "$HOME/Library/Application Support/JianyanManual/mac.py" status
    /usr/bin/python3 -B "$HOME/Library/Application Support/JianyanManual/mac.py" doctor
    /usr/bin/python3 -B "$HOME/Library/Application Support/JianyanManual/mac.py" update
    /usr/bin/python3 -B "$HOME/Library/Application Support/JianyanManual/mac.py" check
    /usr/bin/python3 -B "$HOME/Library/Application Support/JianyanManual/mac.py" rollback

`doctor` 只读核对词典、挂载、混输文件、翻译器顺序及安装时记录的内容摘要。个人词库仅检查本地文件与挂载，输出不展示私人词条。更新前请关注真实错误，修改时间变化本身不会触发重新部署提示。`check` 从安装包执行时验证待装数据，从持久化目录执行时隔离编译现用词表。`status` 手动查询本机版本、远程稳定版和最近备份。旧版安装器没有记录版本时显示未记录。

#### 使用 macOS「快捷指令」一键更新（推荐）

1. 打开系统自带 **「快捷指令」** App，新建并命名为 **「简言输入法更新」**。
2. 添加 **「运行 Shell 脚本」** 动作，填入以下命令，并确保 **取消勾选「以管理员身份运行」**：

    /usr/bin/python3 -B "$HOME/Library/Application Support/JianyanManual/mac.py" update

3. 在下方添加 **「显示通知」** 动作，正文保持绑定 **`Shell 脚本结果`**，标题可填 `简言输入法更新`。
4. 启动方式（macOS 26）：开启详细信息里的 **「在“聚焦”中显示」** 后按 `⌘ + Space` 输入名称即可运行；也可在菜单栏选 **「文件 → 添加到程序坞」**，或通过控制中心添加。

- 每次手动更新先读取 `stable/VERSION`，固定本次标签，下载对应版本的三份公共数据和清单，检查 SHA-256 并按个人词表去重。更新器程序需从新版 Mac 包手动安装，远端脚本不会自动执行。
- 个人短语、本地混输码和 `user_local` / `jy_private` 词条优先。已有拼写策略会保留。旧 Ninan、AIME 同名扩展挂载由简言接管，原词表文件保留。
- 安装前会在临时目录隔离编译，安装后等待鼠须管编译表与验证版一致。备份位于 `~/Library/Application Support/JianyanManual/backups`。回退前会核对本地文件，发现改动时停止覆盖。

**旧版迁移**　曾经运行旧版定时安装器的用户可先执行以下命令，仅卸载简言自己的后台任务，保留已安装词库和历史备份。已经移除的设备可跳过此步。

    launchctl bootout "gui/$(id -u)/org.rime.jianyan.update"
    mv "$HOME/Library/LaunchAgents/org.rime.jianyan.update.plist" "$HOME/Library/Application Support/Jianyan/retired.plist"

### 可选的 Plum 配方

已安装 [Plum 2 / rime-cli](https://github.com/rime/plum) 时，可以在新版 Mac 包的解压目录内使用下列两条命令。配方只把四份公共文件提取到独立工作区，第二步再按本机雾凇底库与个人自定义去重安装。请保留 @stable 分支名。

    rime install --workspace "$HOME/Library/Caches/JianyanPlum" pipi242526/rime-jianyan@stable
    /usr/bin/python3 -B mac.py install "$HOME/Library/Caches/JianyanPlum/src/mac"

### 词表和隐私

- 紫毫共用一张中文表，九键单独挂载数字快捷码和完整码排序，允许生成最多三个整句候选（取决于引擎版本）。26 键独立处理拼写、缩写与混合前缀。桌面词表按雾凇重新生成，九键降权仅用于单独发布的纯中文扩展包。移动端中英混输按完整英文输入匹配，桌面沿用雾凇英文补全和个人配置。
- 紫毫的两个布局分别使用不同的拼写索引，都指向设备内的 rime_ice 学习库。普通中文选词可以互相学习。固定快捷码、词表候选和学习记录是不同数据。实际继承还取决于紫毫是否在更新时保留原用户目录。同一设备请优先原地更新并保留原方案备份。
- Mac 继续使用自己的本地学习库。简言没有跨设备学词同步功能。已有的个人同步设置由用户管理。构建时只使用公开词库与测试输入。自动化测试在一次性目录内验证双向学习、重启和旧版学习库兼容性，仅将检查结果写入报告。
- 发布范围限定为生成的公开词库、说明、安装器和测试结果。学习库、个人短语、系统配置、同步目录和语法模型均排除在发布范围外。


### 紫毫口语参数

在同一份方案内分别设置九键和全拼，保留应用写入的模型名称。九键只在数字键下启用专用简拼、聊天补全和快捷码。Mac 包只含桌面数据及手动安装器，继续使用本地的语法模型与个人设置。

| 设置 | 九键 | 26 键全拼 |
|---|---:|---:|
| 同音候选上限 | 3 | 2 |
| 整句候选上限 | 3 | 3 |
| 整句截断阈值 | 0.20 | 0.20 |
| 搭配长度 | 2 至 6 | 2 至 6 |
| 搭配评分 | -24 | -22 |
| 非搭配评分 | -16 | -12 |
| 弱搭配评分 | -100 | -100 |
| 句尾评分 | -25 | -25 |
| 上下文建议 | 开启 | 开启 |

参数适用于加载本方案的布局。改选其他模型时，仍会使用本方案的参数。九键配置位于 `data/t9.custom.yaml`，全拼补丁位于 `data/full.patch.yaml`，打包时合并进紫毫配置。词表、个人短语及学词仍各自管理。

## 更新与测试

[分平台回归](https://github.com/pipi242526/rime-jianyan/blob/stable/tests.json) · [资源测量](https://github.com/pipi242526/rime-jianyan/blob/stable/performance.json)

测试分别对照上版的 Mac、26 键与九键候选。资源报告记录 macOS 实际编译及逐键试打进程的耗时、峰值常驻内存和编译后二进制体积。两个紫毫布局共用一次部署，体积和编译用时只计一次。iPhone 真机表现须另测。

- main 存放源文件。GitHub Actions 每日检查上游，每周对变更的来源重新构建，支持手动触发。stable 只存放通过测试的版本。出错时检查 Actions，历史稳定版本保留在 Releases。
- 词库按词面去重，口语、专业词和地名采用不同权重。保留原有拼音与九键快捷码，动态热词按月衰减，消失超过三个月移出动态表。经过人工筛选的固定种子保留。可在 data/exclude.txt 中逐行排除误收词条。
- 每次构建比较最新雾凇五份中文表与紫毫底库（含口语表）。comparison.json 仅记录词面数量，data/bridge.tsv 控制手选补词。data/protected.tsv 维护聊天词的读音和最低词频。tests.json 的 checks 记录聊天、技术缩写、拼写纠错、前缀和型号的逐键结果。previous 记录上一版在同一组用例上的成绩。对照上一稳定版时，常用话和快捷码不允许原首选丢失，五千高频词和两千聊天样本分别容许至多五个和三个原首选变化。
- 执行原生 Rime 候选回归、逐键试打、Mac 备份恢复演练、格式和压缩包检查。tests.json 中的三项数组分别表示样本数、首选命中、前八命中。prefix 表示测试串数、首选变化数、短码变化数。样本可能重叠。holdout 为另列的 100 条日常长句，stress 为 900 条组合句。混输测试使用本项目支持的词表样本，初版筛除了车牌等无关缩写。swipe 测的是字母进入九键引擎后的结果。测试没有模拟触屏、实际耗电或个人学习历史。
- 为保持兼容性，雾凇基础方案、Hare 改动与执行脚本使用校验锁定的版本。最新雾凇扩展、Ninan、万象、白霜、AIME、Essay 和 Linguist 独立取数。重大上游格式、许可和引擎变化需要人工处理。仓库无活动过久时 GitHub 可能暂停排程，可手动重启。
- 构建需 macOS、Python 3.12、Node.js、gh 和 Xcode 命令行工具。在独立环境安装 requirements.txt，运行 `bash scripts/verify.sh`。这与 CI 使用同一入口，含模型、候选、打包与发布预演。详见 [贡献指南](CONTRIBUTING.md)。

### 如何核验上游变化

1. 如 Actions 提示固定文件校验不符，保持现有 stable。核对 scripts/sources.py 中的官方下载地址、版本、发布记录与许可。对紫毫无版本号的 hare.zip，先在隔离目录检查压缩包文件列表，对照旧配置审阅 YAML、Lua 和词表差异。使用 `shasum -a 256 文件名` 核对新文件，能取得官方摘要时一并核对。
2. 只在确认来源和改动后更新 pins 中对应的摘要，移走构建缓存中同名的旧文件，完整运行构建、测试和打包，再手动触发工作流。不要根据报错自动接受新摘要。
3. Ninan 增量、英文或混输条数变化超过 20% 时，先核实来源、去重效果和差异。确认后可在 Actions 手动运行时选中 `allow_large_delta`，只豁免本次条数波动。紫毫口语标准版必须通过校验和实测。摘要变化时停止发布，保留已验证的稳定版。只有可选万象对照模型的摘要变化允许定时任务跳过，手动构建需显式选择 `allow_model_drift`。此时更新记录会标注缺项。

### 测试口径

- `hare_chat.current.t9.effort` 分列纯简拼、场景简拼、首字打全和末字打全。top 三项为首选、前三和前八。只对全码能进前八的用例估算综合省键率。每句先试短码，前八无目标就逐键退格再打全码。点选计一次，展开第 4–8 位另计一次。负值表示多花操作，未考虑用户主动分段。无模型首选成功样本节省的键数另列。
- 查词页的名次来自干净的紫毫口语测试环境，对全部公开聊天码直接查询。另有抽样逐键核对。个人学词会改变排名。`performance.json` 中 spoken 使用同一设备、同一模型、同一组 22 句逐键测量，记录三轮的中位数。不同机器的绝对值不宜直接比较。

- `tests.json` 中 `hare_chat` 是「紫毫口语」标准版的专项结果。current 和 previous 使用 librime 1.17 分别运行本版和上版，compat 使用 1.16 检查本版。测试模拟应用写入的语法配置，先核对模型加载日志和两套编译后的参数。模型在隔离流程中下载校验，不会进入发布包。
- 场景评测含 120 句自编用例和 780 句分组组合用例。unseen 单列初次调参时没有使用的 200 句，之后作为固定回归集。`formal` 单列 40 条书面语、职场、合同、技术架构、财经与学术句（位于 `tests/formal.txt`），作为防口语过拟合护栏。另测 100 条日常长句和 100 条综合场景。stress 单列 900 条重复句式组合。测试结果受样本分布影响。segments 在临时副本中逐键输入并确认前半句，再测试后半句的 80 组候选。不同布局之间不复用这个临时学习库。
- 对照上版检查所有 4,680 个一至四键数字串。经核对的自动组句差异编码列在 `tests/reviewed-short.txt`。新增变化或受保护快捷码丢失首选会停止发布。lost_first 计数旧版命中但新版未命中首选的用例，和净增量分开统计。
- `phone` 和 `wanxiang` 对照未加载模型和加载万象 LTS 的九键表现。`wanxiang_reference` 单独使用 `tests/wanxiang-t9.yaml` 的历史参考参数。模型切换、触摸纠错、iPhone 资源占用与键盘重载需在设备上复核。
- `conversation` 单列简拼、少按键、少音节及语气词测试。initial_only 从聊天抽样里去掉已有快捷词，仍会与公开聊天语料重叠。tone 是功能检查。scenes 采用未参与生成的 100 个聊天、出行、学习、工作、开发用例，另测首字母和少按一键。keystrokes 只算首选命中的简拼样本。lost_first 单列上版首选丢失数。prefix_unrelated 表示扣除按设计命中新简拼与补全后的其他首选变化数。
- `conversation.bare117` 和 `lts117` 对照新版引擎无模型与有模型的候选。带 step 的组逐键输入。stress 为模板组合，同类句式会放大分词影响，和日常长句分开解读。
- 中英混输表使用字母编码，产品名称中的数字保留在候选里。checks 下的 number_keys 逐键测试数字读法。独立英文词典由 melt_eng 派生拼写，九键数字快捷码只在九键生效。发布前将快捷码和紫毫中文主表、雾凇两版 base、紫毫口语表及纯中文增量逐项检查。
- Mac 安装器只编辑标准双空格缩进的 patch 块，保留其他顶层键、已有个人混输和拼写设置。遇到冲突或无法安全判断的格式会停止。根据现有配置完成隔离编译后，检查中文主词典和反查词典是否一致。已安装旧版的用户需使用新版 Mac 包内的安装脚本一次，之后可继续手动更新。

## 私人词库

个人词表与快捷码放在仓库以外。紫毫可在当前方案的「自定义词库」中叠加本地词典。若已使用个人九键短语文件，先合并并检查同码，再部署。Mac 可沿用本机词典外壳挂载的私人表。公共更新不分发私人词库，changes.tsv 只列新增项，移除项仅提供数量。旧版公开历史仍然可查。

### 更新后快速验收

1. 更新前备份方案、私人文件和学习记录。选两个本地词与一个自设快捷码做对照，记录原有候选与排名，不发到公开 Issue。
2. 在同一个远程方案内检查更新。部署后分别试打九键 `69469`、`94635` 和全拼 `mcpgongju`、`apichaoshi`，再检查原有私人词和短语。
3. 选用一个普通中文词练习三次，切换布局、重开键盘后复查。若私人词未出现，先确认附加词库仍启用，保留已有个人文件，勿清除学词。
4. 异常时暂停自动更新，切回方案备份。Mac 可在本机执行 `doctor`，需要时执行 `rollback`。回退前会校验备份和当前文件，检测到本地改动会停下。

## 开源协议与署名

- **本仓库协议**：构建脚本、配置补丁、测试集与整合产物按 [GPL-3.0](LICENSE) 发布。
- **上游署名与许可**：各上游词库保留原有版权和许可（全文见 `licenses/`），来源仓库、提交 SHA、下载链接及改动范围见 [SOURCES.md](SOURCES.md) 与稳定版的 `sources.json`。二次分发时请一并保留这些署名和许可文件。
- **关系说明**：本项目基于 [雾凇拼音](https://github.com/iDvel/rime-ice) 与 [紫毫公开配置](https://hareime.com/rime-ice) 独立维护，不代表雾凇、紫毫、万象、Ninan、AIME 或白霜作者的立场，也不存在隶属或背书关系。
- **隐私边界**：仓库、Issue 和 PR 只讨论公开词条与工具问题，请勿贴出个人词库、私密短语、`userdb`、`installation.yaml` 或包含用户名的本地路径。提交方式见 [CONTRIBUTING.md](CONTRIBUTING.md)。
