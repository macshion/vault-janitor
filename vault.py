#!/usr/bin/env python3
"""
Vault CLI - Obsidian 仓库管理命令行工具

使用方法:
    vault stats                 # 查看仓库统计
    vault clean                 # 清理仓库
    vault clean -i              # 交互式清理
    vault undo <file>           # 撤销操作
    vault backup                # 创建 Git 备份
    vault report                # 生成分析报告
"""
import sys
import os

# 添加当前目录到 Python 路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import click
from config.settings import get_settings
from core.undo_manager import UndoManager
from core.git_manager import GitManager
from commands.clean import execute_clean
from commands.undo import execute_undo
from commands.report import execute_report


# 全局上下文对象
class Context:
    """命令上下文"""
    def __init__(self):
        self.settings = get_settings()
        self.dry_run = False
        self.yes = False
        self.force = False
        self.no_backup = False
        self.interactive = False


pass_context = click.make_pass_decorator(Context, ensure=True)


@click.group()
@click.option('--dry-run', '-d', is_flag=True, help='预览模式，不执行实际操作')
@click.option('--yes', '-y', is_flag=True, help='跳过所有确认提示')
@click.option('--force', '-f', is_flag=True, help='强制执行，覆盖冲突文件')
@click.option('--no-backup', is_flag=True, help='跳过 Git 自动备份')
@click.option('--interactive', '-i', is_flag=True, help='交互模式（Git 风格）')
@click.version_option(version='0.1.0', prog_name='vault')
@pass_context
def cli(ctx, dry_run, yes, force, no_backup, interactive):
    """Vault CLI - Obsidian 仓库管理工具"""
    ctx.dry_run = dry_run or ctx.settings.is_dry_run()
    ctx.yes = yes
    ctx.force = force
    ctx.no_backup = no_backup
    ctx.interactive = interactive
    
    if ctx.dry_run:
        click.secho("🔍 [DRY-RUN 模式] 所有操作仅预览，不会实际执行", fg='yellow')


@cli.command()
@pass_context
def stats(ctx):
    """查看仓库统计信息"""
    click.secho("📊 仓库统计信息", fg='blue', bold=True)
    
    # 自动清理过期 undo 日志
    if ctx.settings.should_auto_clean_undo():
        undo_mgr = UndoManager(
            ctx.settings.get_logs_dir(),
            ctx.settings.get_undo_retention_days()
        )
        
        click.echo("\n🧹 清理过期 undo 日志...")
        cleaned = undo_mgr.clean_expired_logs(dry_run=ctx.dry_run)
        
        if cleaned > 0:
            click.secho(f"✓ 清理了 {cleaned} 个过期日志（>{ctx.settings.get_undo_retention_days()}天）", fg='green')
        else:
            click.echo("✓ 没有过期日志需要清理")
    
    # 显示 Git 状态
    if ctx.settings.is_git_enabled():
        click.echo("\n📦 Git 状态:")
        git_mgr = GitManager(
            ctx.settings.vault_root,
            ctx.settings.get('git.remote_url'),
            ctx.settings.get('git.auto_push')
        )
        
        status = git_mgr.get_status()
        click.echo(f"  {status}")
    
    # 显示可用的 undo 日志
    undo_mgr = UndoManager(ctx.settings.get_logs_dir())
    logs = undo_mgr.list_undo_logs()
    
    click.echo(f"\n🔄 可用的 Undo 日志: {len(logs)} 个")
    if logs:
        click.echo("  (使用 'vault undo --list' 查看详情)")
    
    # TODO: 显示更多统计信息
    click.echo("\n✓ 统计完成")


@cli.command()
@pass_context
def backup(ctx):
    """创建 Git 备份（commit + push）"""
    if not ctx.settings.is_git_enabled():
        click.secho("❌ Git 集成已禁用", fg='red')
        return
    
    click.secho("📦 创建 Git 备份", fg='blue', bold=True)
    
    git_mgr = GitManager(
        ctx.settings.vault_root,
        ctx.settings.get('git.remote_url'),
        ctx.settings.get('git.auto_push')
    )
    
    if ctx.dry_run:
        click.secho("🔍 [DRY-RUN] 将创建 Git 备份", fg='yellow')
        click.echo(f"  远程仓库: {ctx.settings.get('git.remote_url')}")
        return
    
    success, message = git_mgr.create_backup("Manual backup")
    
    if success:
        click.secho(message, fg='green')
    else:
        click.secho(message, fg='red')
        sys.exit(1)


@cli.group()
def undo():
    """撤销操作管理"""
    pass


@undo.command('list')
@pass_context
def undo_list(ctx):
    """列出可用的 undo 日志"""
    undo_mgr = UndoManager(ctx.settings.get_logs_dir())
    logs = undo_mgr.list_undo_logs()
    
    if not logs:
        click.echo("📭 没有可用的 undo 日志")
        return
    
    click.secho(f"📜 可用的 Undo 日志 ({len(logs)} 个):\n", fg='blue', bold=True)
    
    for i, log in enumerate(logs, 1):
        click.echo(f"{i}. {log['filename']} ({log['time_str']})")
        click.echo(f"   命令: {log['command']}")
        click.echo(f"   操作: {log['summary']}")
        click.echo()
    
    click.echo("使用 'vault undo <文件名>' 撤销操作")


@undo.command('clean')
@pass_context
def undo_clean(ctx):
    """清理过期的 undo 日志"""
    undo_mgr = UndoManager(
        ctx.settings.get_logs_dir(),
        ctx.settings.get_undo_retention_days()
    )
    
    click.secho(f"🧹 清理过期 undo 日志（>{ctx.settings.get_undo_retention_days()}天）", fg='blue', bold=True)
    
    cleaned = undo_mgr.clean_expired_logs(dry_run=ctx.dry_run)
    
    if cleaned > 0:
        if ctx.dry_run:
            click.secho(f"[预览] 将清理 {cleaned} 个文件", fg='yellow')
        else:
            click.secho(f"✓ 已清理 {cleaned} 个文件", fg='green')
    else:
        click.echo("✓ 没有过期日志需要清理")


@cli.command()
@pass_context
@click.argument('log_file', required=False)
def undo(ctx, log_file):
    """
    撤销操作
    
    \b
    用法:
        vault undo <log_file>     # 撤销指定操作
        vault undo --list         # 列出可用日志
        vault undo --clean        # 清理过期日志
    """
    if log_file is None:
        click.echo("❌ 请指定 undo 日志文件")
        click.echo("使用 'vault undo --list' 查看可用日志")
        sys.exit(1)
    
    execute_undo(ctx, ctx.settings, log_file)


@cli.command()
@click.option('--empty-dirs', is_flag=True, help='仅清理空目录')
@click.option('--temp-files', is_flag=True, help='仅清理临时文件')
@click.option('--short-files', is_flag=True, help='仅清理过小文件')
@pass_context
def clean(ctx, empty_dirs, temp_files, short_files):
    """清理仓库（空目录、重复文件、临时文件）"""
    execute_clean(
        ctx,
        ctx.settings,
        interactive=ctx.interactive,
        empty_dirs_only=empty_dirs,
        temp_files_only=temp_files,
        short_files_only=short_files
    )


@cli.command()
@pass_context
def report(ctx):
    """生成仓库分析报告"""
    # TODO: 实现 report 逻辑
    click.secho("📊 生成分析报告（正在开发中）", fg='yellow')


@cli.command()
@pass_context
def check(ctx):
    """检查仓库健康状态"""
    click.secho("🔍 检查仓库健康状态", fg='blue', bold=True)
    
    # 检查目录结构
    click.echo("\n📁 检查目录结构...")
    vault_root = ctx.settings.vault_root
    folders = ctx.settings.get('folders', {})
    
    for name, path in folders.items():
        full_path = os.path.join(vault_root, path)
        if os.path.exists(full_path):
            click.secho(f"  ✓ {path}", fg='green')
        else:
            click.secho(f"  ✗ {path} (不存在)", fg='red')
    
    # 检查 Git 状态
    if ctx.settings.is_git_enabled():
        click.echo("\n📦 检查 Git 状态...")
        git_mgr = GitManager(
            vault_root,
            ctx.settings.get('git.remote_url'),
            ctx.settings.get('git.auto_push')
        )
        
        if git_mgr.is_git_repo():
            click.secho("  ✓ Git 仓库正常", fg='green')
            
            # 检查远程连接
            success, msg = git_mgr.check_remote_connection()
            if success:
                click.secho(f"  {msg}", fg='green')
            else:
                click.secho(f"  {msg}", fg='yellow')
        else:
            click.secho("  ✗ 不是 Git 仓库", fg='red')
    
    click.echo("\n✓ 检查完成")


@cli.command()
@click.option('--format', '-f', type=click.Choice(['markdown', 'json', 'both']), 
              default='markdown', help='报告输出格式')
@click.option('--open', '-o', is_flag=True, help='生成后打开报告')
@pass_context
def report(ctx, format, open):
    """生成 Vault 分析报告
    
    分析整个 Vault 的文件结构、内容统计、标签使用等信息，
    生成详细的分析报告。
    
    示例:
        vault report              # 生成 Markdown 报告
        vault report -f json      # 生成 JSON 报告
        vault report -f both -o   # 生成两种格式并打开
    """
    try:
        execute_report(ctx, output_format=format, open_after=open)
    except Exception as e:
        click.secho(f"✗ 生成报告失败: {e}", fg='red', err=True)
        if ctx.settings.get('global.debug'):
            raise
        sys.exit(1)


@cli.command()
def version():
    """显示版本信息"""
    click.echo("Vault CLI v0.1.0")
    click.echo("Obsidian 仓库管理命令行工具")
    click.echo("作者: macshion")


if __name__ == '__main__':
    cli()
