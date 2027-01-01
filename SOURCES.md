# 简言拼音 · 数据来源与再利用

项目源代码按 GPL-3.0 发布。分发时保留各个上游的署名、许可和声明。每个稳定版的 sources.json 记录依赖的提交、下载地址及文件摘要，包含构建工具的版本。构建工具、用户输入数据和语法模型不随词库分发。表格经筛选、去重、拼音与词频转换，再按平台分流。本项目与紫毫和上游作者无隶属关系。

- [雾凇拼音](https://github.com/iDvel/rime-ice/tree/31ab2d1b4d0b12e94ec7346d9994998c4b02ff25) 及 [Hare 改动](https://hareime.com/rime-ice) 按 GPL-3.0 发布。保留中文、英文、九键、Lua、符号表及 OpenCC 所需资源。简言调整了方案名称、方案列表、词典挂载、九键混输和快捷词。上游配置与代码包固定校验，另外跟踪最新 ext、en_ext 和 cn_en 的增量。
- [Ninan](https://github.com/2ouf3i/rime-hotwords-dict) 的拼音主表与自动注音表按 GPL-3.0 提供。聊天表、日常短语的改动和 Apache-2.0 署名见种子文件与 licenses。原始声明包含 Tatoeba、THUOCL、jieba 等贡献来源，详见 [NOTICE](https://github.com/2ouf3i/rime-hotwords-dict/blob/main/NOTICE.md)。没有移植 Ninan 专用算法。
- [紫毫口语标准版](https://hareime.com/credits) 来源为万象 LTS，采用 LCCC 对话语料筛选，许可和修改说明见[紫毫官方说明](https://hareime.com/downloads/grammar/README.txt)。只在隔离测试中加载。官方 HTTPS 下载内容的 SHA-256 与说明中的值不同。多次独立获取的 3,821,612 字节文件一致，项目按实测内容锁定 `1bd3db7b8fd2dc89f8f51c391265b370da12b5aef575d60596ce5eedfce4a4bf`，该摘要只标识测试样本，未由上游确认。对于无版本号的测试用语法模型（`wanxiang-hare.gram` 与 `wanxiang-lts-zh-hans.gram`），定时任务检测到摘要漂移时会发出告警并仅跳过对应模型评估，避免阻塞正式词库发布；手动触发工作流时默认仍严格校验，可在核实来源后按需勾选 `allow_model_drift`。用户在紫毫内自行选择模型。
- [万象 LTS 简体语言模型](https://github.com/amzxyz/rime-wanxiang-data/releases/tag/LTS) 只在隔离测试中加载，来源与 SHA-256 记录于 sources.json。发布包仅提供汇总测试结果。
- [万象拼音](https://github.com/amzxyz/rime-wanxiang) 的基础、多音及混输表按 CC BY 4.0 署名。使用词频参考及精选词条，移除声调，转成雾凇兼容码。
- [AIME / ZOOL · Luo Lei 及贡献者](https://github.com/zoolapp/aime-dicts) 的 AI 与开发、公司与产品、互联网三表按 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 署名。筛选、合并并转换为多类简言扩展。
- [白霜拼音](https://github.com/gaboolic/rime-frost) 的 exthot 网络词表按 GPL-3.0 使用。精选表单独维护，新增的动态热词以月份标记增减。
- [Rime Essay](https://github.com/rime/rime-essay) 提供词频参考，遵循其 LGPL-3.0 许可。只用于对部分已收录的词条调整权重。
- [GitHub Linguist](https://github.com/github-linguist/linguist) 中的编程语言标准名称按 MIT 许可筛选使用，版权归 GitHub, Inc. 所有。
- [简言初始参考版本](https://github.com/2ouf3i/rime-hotwords-dict/tree/a262ba97684659a8b3b8788da83c4b9dbcd2124f/dict)、[AIME 初始版](https://github.com/zoolapp/aime-dicts/tree/6dc3b90e9936c6d87ea9c9297565f42c6b98f7c1/feeds)、[白霜初始版](https://github.com/gaboolic/rime-frost/blob/018656a2cc99f580acb108d0d1c7e7f742766a7e/cn_dicts_cell/exthot.dict.yaml)。初始版词条保留在 `data/seed`，另含简言编写的通用表达和快捷码。
- [鼠须管](https://github.com/rime/squirrel) 与 [librime](https://github.com/rime/librime) 仅用于本地或 CI 编译验证。另以校验锁定的 [librime 1.17.0](https://github.com/rime/librime/releases/tag/1.17.0) 在独立目录部署和试打。九键聊天数字编码由 Ninan 公开口语表和项目自编问句生成，采用原词读音并过滤冲突。构建依赖仅保留 `pypinyin`，详见 `requirements.txt`。

CC BY 4.0 免责声明：本项目仅对万象拼音与 AIME 等 CC BY 4.0 上游词条做筛选、去重、读音与格式转换，并按原许可保留署名；上述改动不代表原作者对本项目的认可或背书。

rime-selected 的第三方表未随包发布。已采用雾凇包含的现代汉语与技术词汇，并由上述来源补充。
