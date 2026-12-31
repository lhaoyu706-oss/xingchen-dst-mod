# 星辰角色动画资源编译路线

## 当前状态

仓库包含角色 Lua 原型、星辉组件、三个技能的服务器 RPC，以及 GitHub Actions 自动检查和打包流程。角色拥有 8 个独立 SVG 图层、SCML 工程和六类基础动画时间轴（`idle_loop`、`walk_loop`、`run_loop`、`attack`、`hit`、`death`）。这些时间轴目前仍属初始动画原型，动作幅度、朝向覆盖和逐帧表现尚未达到发布验收标准。

当前 `scripts/prefabs/xingchen.lua` 的 `common_postinit` 明确执行 `inst.AnimState:SetBuild("wilson")`，因此角色实际使用 Wilson 原版 build 与标准玩家动画 bank；虽然 `anim/xingchen.zip` 被声明为资源，但并未通过 `SetBuild("xingchen")` 启用。这样可避免尚未完成符号映射的自制 build 导致人物缺失或装备错位。角色专属 build 的符号映射仍是未完成工作，不能把仓库中存在编译档案误认为游戏已经使用该 build。CI 的成功仅验证脚本、素材栅格化、SCML 编译和 ZIP 结构，不代表游戏内动画正确。

## 源工程目录约定

将可编辑 Spriter 工程放在 `exported/xingchen/`。当前仓库采用以下分层结构：

```
exported/xingchen/
  xingchen.scml
  symbols/
    body.svg
    face.svg
    hair_back.svg
    hair_front.svg
    cape_back.svg
    arm_near.svg
    arm_far.svg
    legs.svg
```

SCML 内引用的文件路径必须相对于 SCML 工程正确；文件名大小写必须与 Git 仓库一致。不要只提交 SCML 而漏掉它引用的 PNG。

## 美术规格建议

- 角色方向：至少正面、背面、侧面；最终需按 DST 角色动画约定补齐方向/朝向。
- 关键帧动画：idle、walk、run、攻击、受击、死亡；之后再补施法、胜利等专属动作。
- 图层从后到前：后发、披风后片、身体/腿、手臂、头脸、前发、法杖与星辉特效。
- 所有部件使用透明背景 PNG，统一画布/像素密度，锚点放在关节旋转中心；不要把整个人物合成一张静态图再假装是分层工程。
- 角色比例、线条粗细、光照方向和调色板应在所有动作中保持一致。

## 编译步骤

1. 在 Spriter 中建立并保存 SCML 工程及其引用的符号 PNG。
2. 将工程完整提交到 `exported/xingchen/`。
3. 推送到 GitHub；Actions 会先检查 Lua，再检测 SCML 并尝试编译。
4. 检查 Actions 日志和 ZIP artifact；确认 `anim/` 中存在编译结果，并检查是否包含 `anim.bin`、`build.bin`、`atlas-0.tex` 等运行时资源。
5. 在 DST 单机和联机环境中验证角色选择界面、移动、战斗、受击、死亡和复活动画。

## 工具资料

- [Klei 官方模组说明](https://support.klei.com/hc/en-us/articles/360029555992-Modding-Don-t-Starve-and-Don-t-Starve-Together)
- [dstmodders/klei-tools](https://github.com/dstmodders/klei-tools)：Linux/macOS 兼容编译器。
- [Docker 镜像及实际调用方式](https://hub.docker.com/r/dstmodders/klei-tools)：提供 `latest` 镜像和 SCML 工具路径。
- [Spriter SCML 格式参考](https://www.brashmonkey.com/ScmlDocs/ScmlReference.html)

## 限制与验收

GitHub Actions 的成功只代表当前流水线执行成功。若没有 SCML 工程，动画编译会跳过；即使编译命令退出成功，也必须检查生成文件并在真实 DST 客户端加载测试。当前仓库已加入八个独立透明图层（后发、披风、腿部、躯干、远侧手臂、脸部、前发、近侧手臂）及六类基础动作时间轴；当前仍需检查编译结果并在游戏内验证，因此不能称为可发布的完整角色模组。
