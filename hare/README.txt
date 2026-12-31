紫毫 Hare 对雾凇拼音（Rime Ice，GPL-3.0）的改动
==============================================

适用于紫毫 2.9.0 和 2.10.0，两个版本的改动文件相同。
上游版本：
  2.10.0  https://github.com/iDvel/rime-ice/tree/a324536f15d62f0f46315c4ee93f58d01d294342
  2.9.0   https://github.com/iDvel/rime-ice/tree/31ab2d1b4d0b12e94ec7346d9994998c4b02ff25
首次安装连不上对应的版本时，先用上游 2026.06.30 发行版（6810e8916d160498620a16fef2135956fecbd485），之后自动更新到上述版本。

本目录中的文件部署时放进上游的同一目录：与上游同名的会覆盖上游文件（default.yaml、
rime_ice.schema.yaml、rime_ice.dict.yaml、t9.schema.yaml、double_pinyin_flypy.schema.yaml、
symbols_caps_v.yaml、lua/force_gc.lua）；*.custom.yaml 以 Rime 补丁的形式叠加；
hare_spoken.dict.yaml、lua/hare_aux.lua 和 custom_phrase_double.txt 是紫毫加上的。
各文件开头的注释说明了改动。

自然码双拼使用上游的 double_pinyin.schema.yaml，微软双拼（2.10.0 起）使用上游的
double_pinyin_mspy.schema.yaml，拼写规则都不变。App 在设备上生成对应的 .custom.yaml，
让它们引用小鹤双拼方案里的引擎、符号、命令、英文和过滤器设置。

五笔 86 的拼音反查（2.10.0 起）从上游 31ab2d1 下载 cn_dicts/8105.dict.yaml 和
cn_dicts/41448.dict.yaml，只读取读音，文件内容不改动。

分发形式：
1. 紫毫 App 首次打开时从 GitHub 或镜像下载上述版本的雾凇拼音，叠加本目录文件后在设备上
   编译。词库挂载 cn_dicts/8105、hare_spoken、cn_dicts/base、ext、tencent、others；
   打开“生僻字”时再挂载 cn_dicts/41448。
2. 键盘扩展自带一份预编译数据，中文只含 cn_dicts/8105 单字表，供词库编译完成前或未开启
   “允许完全访问”时使用。编译方法：把上游仓库与本目录合并，rime_ice.dict.yaml 只保留
   cn_dicts/8105 一行，用 librime 部署。

雾凇拼音的许可证全文见上游仓库的 LICENSE（GPL-3.0）。
紫毫 App 的其他代码不包含雾凇拼音的代码，二者以独立作品的形式一起分发。
联系：support@hareime.com
