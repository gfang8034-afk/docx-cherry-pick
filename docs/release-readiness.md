# DSH插件交付与发布差距

2026-12-08 用户入口已改为现有桌面 desktop Profile，见项目 README。下文旧 web Profile 命令为历史研发隔离记录，不是当前用户安装或启动要求。

核查日期：2026-12-04。产品定位：DSH Bundle，经Cordis加载；GitHub是源码与版本载体。安装必须走DSH插件命令，不交付独立应用供用户手工启动。依据ADR-0001/0002及用户本日再次明确的约束。

## 架构对照

| 已确认设计 | 当前依据 | 结论 |
| --- | --- | --- |
| DSH Bundle + Cordis接入 | package.json的dsh.bundle、cordis.patch.yml、src/plugin/index.js的apply/inject | 已落地，限已验证Web宿主 |
| 处理在本机，不部署远程服务 | engine/bridge启动本机worker；plugin/routes使用宿主webServer | 已落地 |
| plugin/core/engine/storage/shared/ui职责分离 | 实际模块和边界测试；architecture.md | 已落地 |
| Diff与目标Word分离、持久计划和结果 | core/service及storage；真实Word/DSH验证 | 已落地，支持范围受限 |
| 原HTML预演 | src/ui/preview-template.html及内嵌同步校验 | 已落地 |
| DSH插件命令安装、移除、重装 | 真实tarball与GitHub固定提交均通过完整流程 | 本机rc.6通过，跨版本升级仍未验证 |

核心可独立测试是内部工程边界，不表示产品改为独立应用。Skill可选，不替代DSH Bundle。

## 安装入口与市场含义

官方支持`dsh plugin --profile <name> add <spec>`；spec可为npm包、Git来源、本地包等。Git来源目标命令为：

```powershell
dsh plugin --profile web add github:gfang8034-afk/docx-cherry-pick#c022f5df00bf921a959c14d3d29276fd767e5ac6
```

该固定来源已通过本机rc.6安装、启动、真实Word执行、下载与移除重装，见installation-validation.md；仍要求本机已有引擎依赖，不代表干净机器免配置。应固定验证提交而非漂移分支。JS可直接加载，没有必须增加构建脚本的理由；后续打包worker若引入安装构建，另验pnpm许可与离线产物。

DSH官方文档当前描述的是可配置的插件索引/发现机制，并不随宿主附带唯一索引源。社区市场是不同索引维护方。应先交付可安装Bundle，再确定收录目标；不能把GitHub push说成市场上架，也不能承诺任意第三方市场会自动收录。

## 距离可交付还差什么

| 项目 | 当前问题 | 完成判据 |
| --- | --- | --- |
| 安装验收（部分完成） | tarball与GitHub来源的实际安装/运行/移除/重装通过；跨版本更新未验 | 补跨版本更新/禁用、干净机器验收 |
| 本机引擎依赖（阻塞） | 处理仍依赖已有Python/lxml/pywin32；默认不加载示例，缺Python也能加载插件，但不能处理 | 插件管理所需运行时/依赖，检测Word/系统；无需用户clone/pip/跑脚本。打包方式待实验 |
| 数据生命周期（部分完成） | 默认改为Profile/data/docx-cherry-pick；移除保留、重装可读通过；旧开发数据自动迁移未做 | 补跨版本升级与迁移验证；数据不随插件移除而删除 |
| 宿主兼容（阻塞） | 仅DSH Web 0.1.0-rc.6；engines.dsh排除0.2；依赖webServer及旧客户端加载方式 | 确定首发DSH版本/平台并实测；仅支持Web就明确标识，Desktop不能未经验证声称支持 |
| 元数据/索引（收录阻塞） | private=true；名称仍含demo，缺description/repository/homepage/author/license等发布信息 | 官方参考索引生成器能列出版本；补齐展示和来源信息，许可证由作者选定，建立版本/tag；npm路线还需允许公开发布 |
| 用户可用性与范围 | 取消/阶段查询仅后端、环境异常提示不足；复杂结构未支持 | 暴露必要状态/错误/取消入口，明确首版支持矩阵；无需承诺先支持全部24项才能试验发布，但不能伪称全部支持 |
| 市场收录 | 尚未选择索引维护方、未提交或验证索引 | 满足选定市场规范并确认实际可见，条目安装指向经验证版本 |

`private:true`不等于不能通过Git安装；它明确阻止npm公开发布，也会被官方参考索引生成器过滤。因此不能只把它改成false就宣布插件已经发布。本文不自动修改兼容范围、包名或许可证以伪造就绪。

## 下一轮工程顺序

1. 已完成隔离DSH命令的tarball与Git来源安装、移除重装验收，不依赖源码开发链接。
2. 已修正默认数据目录和示例初始化；接下来做引擎环境检测、运行时交付及旧数据迁移。
3. 固定目标宿主版本，完成安装→启动→真实迁移→更新→移除验收。
4. 整理正式manifest、版本、许可证与用户文档，再提交选定索引。

## 官方依据

- [Bundle打包与安装](https://github.com/deepseek-ai/deepseek-harness/blob/master/docs/user/develop/basic/publish.md)：dsh.bundle与Profile区别、dsh plugin add/remove、Git/npm/tarball安装和构建许可。
- [插件索引/发现](https://github.com/deepseek-ai/deepseek-harness/blob/master/docs/user/guide/plugin-market.md)：可配置索引源、市场条目与正常安装流程。
- [参考索引生成器](https://github.com/deepseek-ai/deepseek-harness/blob/master/apps/plugin-market-generator/README.zh.md)：Git/npm来源、private过滤、版本与展示元数据。
