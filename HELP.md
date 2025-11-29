```bash
vault --help        # 查看帮助
vault --version     # 查看版本
vault stats         # 查看仓库统计
vault check         # 检查仓库状态
vault backup        # 创建 Git 备份
vault undo --list   # 列出 undo 日志
vault undo --clean  # 清理过期日志
# 统计和检查
vault stats                    # 仓库统计 + 自动清理过期 undo
vault check                    # 健康检查

# 清理功能
vault --dry-run clean          # 清理预览
vault clean                    # 完整清理并生成 undo 日志
vault clean --empty-dirs       # 仅清理空目录
vault clean --temp-files       # 仅清理临时文件  
vault clean --short-files      # 仅清理过小文件
vault -i clean                 # 交互式清理

# Undo 管理
vault undo --list              # 列出可用日志
vault undo --clean             # 清理过期日志
vault undo <file>              # 执行撤销

# Git 备份
vault backup                   # 手动创建备份



```