# 🎉 Vault CLI - MVP 版本安装指南

## ✅ 已完成的功能

### Phase 1: MVP 基础功能
- ✅ 基础 CLI 框架 (click)
- ✅ YAML 配置文件支持
- ✅ Dry-run 全局开关
- ✅ Undo 日志生成器
- ✅ Undo 自动清理（30天）
- ✅ Git 备份管理器
- ✅ 交互式选择器（Git 风格）
- ✅ `vault stats` 命令
- ✅ `vault check` 命令
- ✅ `vault backup` 命令
- ✅ `vault undo --list/--clean` 命令

## 🚀 快速安装

### 方法1：自动安装（推荐）

```bash
# 1. 在你的 vault 中创建工具目录
cd /path/to/your/vault
mkdir -p _vaultcli
cd _vaultcli

# 2. 克隆项目
git clone https://github.com/macshion/vault-janitor.git .

# 3. 运行安装脚本
chmod +x install.sh
./install.sh
```

安装脚本会自动：
- ✅ 安装 Python 依赖 (click, pyyaml)
- ✅ 创建 `vault` 命令别名
- ✅ 复制配置文件模板

### 方法2：手动安装

```bash
# 1. 安装依赖
pip3 install click pyyaml

# 2. 设置别名（替换为实际路径）
echo 'alias vault="python3 /path/to/vault-janitor/vault.py"' >> ~/.zshrc
source ~/.zshrc
```

## 🧪 测试命令

```bash
# 查看帮助
vault --help

# 查看仓库统计
vault stats

# 检查仓库健康状态
vault check

# 列出可撤销的操作（目前为空）
vault undo --list

# 清理过期 undo 日志
vault undo --clean

# 创建 Git 备份（需要先初始化 Git 仓库）
vault backup

# 预览模式测试
vault stats --dry-run
```

## 📝 当前状态

### ✅ 可用功能
- 配置文件加载（vault.config.yaml）
- Git 状态检查
- Undo 日志管理（列出、清理）
- 目录结构检查
- 自动清理过期 undo 日志

### 🚧 待实现功能（下一步）
- `vault clean` - 清理空目录、重复文件、临时文件
- `vault clean -i` - 交互式清理
- `vault undo <file>` - 执行撤销操作
- `vault report` - 生成分析报告
- `vault organize` - 文档整理
- `vault assets migrate` - 资源迁移
- `vault rename` - 文件重命名
- `vault metadata` - 元数据管理
- `vault index` - 索引生成

## 🔧 配置

配置文件位于：`_vaultcli/vault.config.yaml`

关键配置项：
```yaml
global:
  dry_run: false              # 全局 dry-run 模式
  auto_backup: true           # 自动 Git 备份
  undo_retention_days: 30     # undo 日志保留天数

git:
  enabled: true
  remote_url: "git@github.com:username/vault.git"
  auto_push: true
```

## 🎯 下一步计划

1. **实现 vault clean 命令** - 清理功能是最常用的
2. **实现 vault undo 执行** - 完整的撤销机制
3. **集成现有脚本** - 整合 _scripts/ 中的脚本
4. **完善交互模式** - Git 风格的交互式选择

## 🐛 已知问题

- Git 集成需要仓库目录是 Git 仓库（当前显示"不是 Git 仓库"）
- 部分命令显示"正在开发中"
- 需要在 Obsidian 仓库根目录下运行

## 📞 反馈

如有问题或建议，请在使用时记录并反馈！

---

**版本**: v0.1.0 (MVP)  
**最后更新**: 2025-11-29
