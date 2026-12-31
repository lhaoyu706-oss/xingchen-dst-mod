# 星辰角色动画资源编译路线

## 当前状态

当前仓库已经有角色 Lua 原型、星辉组件、三个技能的服务器 RPC，以及 Lua 语法检查/源码 ZIP 打包流程。**尚未有可供游戏加载的星辰专属 exported 动画工程或编译后的 anim 二进制资源**，因此当前版本不能称为完整角色模组。

## DST 动画资源的组成

DST 角色动画通常由动画数据、build 数据和图集纹理组成。模组作者常用 Spriter/SCML 工程作为可编辑源文件，再通过 Klei Mod Tools 的 autocompiler 或兼容工具编译。Klei 官方 Mod Tools 包含自动编译器；社区工具链也提供 SCML、TEX、BIN 转换和预览工具。

## 推荐编译路径

1. 准备角色各方向的分层 PNG 符号素材。
2. 建立 Spriter SCML 工程，定义 idle、walk、run、攻击、受击、死亡等动画及方向。
3. 将源工程放在模组 exported/ 目录。
4. 在安装了 Don't Starve Mod Tools 的环境中运行 Klei autocompiler；或使用兼容的 Klei animation compiler。
5. 检查编译输出是否生成 anim/ 下的角色动画 ZIP，并检查其中是否有 anim.bin、build.bin、atlas-0.tex。
6. 在 DST 单机和联机环境中验证角色选择界面、移动、战斗、受击、死亡和复活动画。

## 可参考的工具资料

- Klei 官方模组说明：https://support.klei.com/hc/en-us/articles/360029555992-Modding-Don-t-Starve-and-Don-t-Starve-Together
- Klei Tools 跨平台编译器源码：https://github.com/dstmodders/klei-tools
- DST Modding Tools and Utilities：https://github.com/ZzzzzzzSkyward/DSTmodutils
- 2025 年发布的 DST 动画与贴图工具说明：https://kleiforums.com/forums/topic/167735-new-dst-animation-and-texture-tool/

## 重要限制

GitHub Actions 当前仅运行 Lua 5.1 语法检查并打包源码。它**没有**运行 Klei 动画编译器，也没有产出可用的角色 anim.zip。在有合法的 SCML 工程和完整分层素材之前，不能通过编译器凭空得到角色动画。编译完成后还必须在真实 DST 客户端检查资源是否能正常加载。
