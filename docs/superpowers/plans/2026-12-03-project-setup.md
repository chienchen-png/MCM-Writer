# mcm-project 环境与部署实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.
>
> 当前环境未提供上述执行技能。本会话直接执行本计划，不增加任务 Skill，不创建额外智能体或提交远程变更。

**Goal:** 将环境检查和项目部署、资料迁移统一到 mcm-project，保持五个 Skill。

**Architecture:** workspace.py 保留原命令，新增 doctor 与 import。环境探测和文件导入分别由包内辅助模块执行，Skill 提供统一的两任务入口。

**Tech Stack:** Python 3.9+ 标准库、可选 MCP Python SDK、现有原子写入与进程锁、unittest。

**Spec:** 用户本轮要求与前一轮已确认的检查、部署范围，以单一 mcm-project 承担。

## Global Constraints

- 不新增 mcm-setup，保留现有五个 Skill 与初始化入口。
- 检查默认只读，不安装依赖、不改全局配置、不启动未选择的 MCP 服务。
- MCP 配置、启动器、握手与工具发现分别报告，不保存凭据或执行文献查询。
- 资料导入使用明确的来源和目标映射，默认预览，显式 --apply 才复制。
- 不移动来源、不覆盖冲突文件，不导入配置、凭据和开发缓存，不写插件缓存。
- 旧项目状态格式、已有 init/adopt/resource/bind/library 命令保持兼容。

## Review Focus

- 缺少 Python 外部工具时能列明缺项，其他任务仍可继续。
- CLI 输出不包含 MCP 环境变量、HTTP 头、令牌、完整启动参数。
- 路径越界、符号链接、来源包含目标、重复映射均在复制前发现。
- 同哈希文件跳过，存在异内容冲突时整单拒绝，来源变动时停止该次复制。
- 有效检查能在安装缓存内执行，原工程资料不被改动。

## Tasks

- [x] 环境检查。doctor 已接入，覆盖缺失工具、超时、脱敏、MCP 状态区别、实际 SDK 握手和 Windows 进程树超时清理。最小 LaTeX 模板实测编译通过。
- [x] 资料部署。import 已接入，预览、重复导入、整单冲突、路径边界、符号链接、来源变化、文件与父目录映射冲突及原子发布失败测试通过。
- [x] Skill 与说明。mcm-project 统一两任务，README 保留五模块并同步部署提示词与命令。未新增 Skill，未恢复验证维护章节。
- [x] 交付。52 项完整回归通过，含 17 项环境与导入测试。mcm-project 官方格式检查通过，实机与缓存包的环境检查、默认编译、资料导入及来源独立运行已执行。已刷新 502 件文件清单与 ZIP，真实状态见安装验收.json 和验收记录.md。
