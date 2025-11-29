"""
Clean 命令实现
"""
import os
import click
from typing import Optional
from core.cleaner import VaultCleaner
from core.undo_manager import UndoManager
from core.git_manager import GitManager
from core.interactive import interactive_select


def execute_clean(
    ctx,
    settings,
    interactive: bool = False,
    empty_dirs_only: bool = False,
    temp_files_only: bool = False,
    short_files_only: bool = False
):
    """
    执行清理操作
    
    Args:
        ctx: Click 上下文
        settings: 配置对象
        interactive: 是否交互模式
        empty_dirs_only: 仅清理空目录
        temp_files_only: 仅清理临时文件
        short_files_only: 仅清理短文件
    """
    click.secho("🧹 开始清理仓库", fg='blue', bold=True)
    
    # 创建清理器
    cleaner = VaultCleaner(
        settings.vault_root,
        settings.get('clean', {})
    )
    
    # 扫描需要清理的项目
    click.echo("\n📊 扫描仓库...")
    
    scan_all = not (empty_dirs_only or temp_files_only or short_files_only)
    
    if scan_all or empty_dirs_only:
        click.echo("  扫描空目录...")
        empty_dirs = cleaner.scan_empty_directories()
        click.echo(f"  找到 {len(empty_dirs)} 个空目录")
    else:
        empty_dirs = []
    
    if scan_all or temp_files_only:
        click.echo("  扫描临时文件...")
        temp_files = cleaner.scan_temp_files()
        click.echo(f"  找到 {len(temp_files)} 个临时文件")
    else:
        temp_files = []
    
    if scan_all or short_files_only:
        min_size = settings.get('clean.min_file_size', 50)
        click.echo(f"  扫描过小文件（<{min_size} bytes）...")
        short_files = cleaner.scan_short_files(min_size)
        click.echo(f"  找到 {len(short_files)} 个过小文件")
    else:
        short_files = []
    
    # 检查是否有需要清理的内容
    total_items = len(empty_dirs) + len(temp_files) + len(short_files)
    
    if total_items == 0:
        click.secho("\n✓ 仓库很干净，没有需要清理的内容", fg='green')
        return
    
    # 交互模式或普通模式
    if interactive:
        selected_items = _interactive_clean(empty_dirs, temp_files, short_files)
        if selected_items is None:
            click.echo("\n已取消清理")
            return
        
        selected_dirs, selected_temp, selected_short = selected_items
    else:
        # 显示清理计划
        _show_clean_plan(empty_dirs, temp_files, short_files, ctx.dry_run)
        
        # 确认（除非使用 --yes）
        if not ctx.dry_run and not ctx.yes:
            if not click.confirm('\n是否继续?', default=False):
                click.echo("已取消清理")
                return
        
        selected_dirs = empty_dirs
        selected_temp = temp_files
        selected_short = short_files
    
    # Git 备份
    if not ctx.no_backup and not ctx.dry_run and settings.is_auto_backup_enabled():
        click.echo("\n📦 创建 Git 备份...")
        git_mgr = GitManager(
            settings.vault_root,
            settings.get('git.remote_url'),
            settings.get('git.auto_push')
        )
        
        success, message = git_mgr.create_backup(
            settings.get('git.commit_message_prefix', 'Auto backup before') + ': vault clean'
        )
        
        if success:
            click.secho(message, fg='green')
        else:
            click.secho(message, fg='yellow')
    
    # 执行清理
    click.echo("\n🗑️  执行清理...")
    
    deleted_dirs_paths = []
    deleted_files_paths = []
    
    # 删除空目录
    if selected_dirs:
        click.echo(f"\n清理空目录 ({len(selected_dirs)} 个)...")
        count = cleaner.delete_empty_directories(selected_dirs, ctx.dry_run)
        if not ctx.dry_run:
            deleted_dirs_paths = selected_dirs[:count]
    
    # 删除临时文件
    if selected_temp:
        click.echo(f"\n清理临时文件 ({len(selected_temp)} 个)...")
        count = cleaner.delete_temp_files(selected_temp, ctx.dry_run)
        if not ctx.dry_run:
            deleted_files_paths.extend([f['path'] for f in selected_temp[:count]])
    
    # 删除短文件（需要确认）
    if selected_short:
        click.secho(f"\n⚠️  警告: 将删除 {len(selected_short)} 个过小文件", fg='yellow')
        if ctx.dry_run or ctx.yes or click.confirm('确认删除这些文件?', default=False):
            count = cleaner.delete_temp_files(selected_short, ctx.dry_run)
            if not ctx.dry_run:
                deleted_files_paths.extend([f['path'] for f in selected_short[:count]])
        else:
            click.echo("跳过删除短文件")
    
    # 生成 undo 日志
    if not ctx.dry_run and settings.get('global.generate_undo_log'):
        undo_mgr = UndoManager(settings.get_logs_dir())
        undo_operations = cleaner.create_undo_log_data(
            deleted_dirs_paths,
            deleted_files_paths
        )
        
        undo_file = undo_mgr.create_undo_log('clean', undo_operations)
        click.echo(f"\n🔄 Undo 日志: {os.path.basename(undo_file)}")
    
    # 完成
    total_deleted = len(deleted_dirs_paths) + len(deleted_files_paths)
    
    if ctx.dry_run:
        click.secho(f"\n🔍 [DRY-RUN] 预计将清理 {total_deleted} 项", fg='yellow')
    else:
        click.secho(f"\n✅ 清理完成！共清理 {total_deleted} 项", fg='green')


def _show_clean_plan(empty_dirs, temp_files, short_files, dry_run):
    """显示清理计划"""
    mode = "[DRY-RUN] " if dry_run else ""
    click.echo(f"\n{mode}将要执行以下操作:\n")
    
    if empty_dirs:
        click.secho(f"📁 删除空目录 ({len(empty_dirs)} 个):", fg='cyan')
        for d in empty_dirs[:5]:
            click.echo(f"  - {os.path.basename(d)}")
        if len(empty_dirs) > 5:
            click.echo(f"  ... 还有 {len(empty_dirs) - 5} 个")
    
    if temp_files:
        click.secho(f"\n🗑️  删除临时文件 ({len(temp_files)} 个):", fg='cyan')
        file_groups = {}
        for f in temp_files:
            ext = f['ext'] or f['name']
            file_groups[ext] = file_groups.get(ext, 0) + 1
        
        for ext, count in sorted(file_groups.items()):
            click.echo(f"  - {ext}: {count} 个")
    
    if short_files:
        click.secho(f"\n📄 删除过小文件 ({len(short_files)} 个):", fg='yellow')
        for f in short_files[:5]:
            click.echo(f"  - {f['display']}")
        if len(short_files) > 5:
            click.echo(f"  ... 还有 {len(short_files) - 5} 个")


def _interactive_clean(empty_dirs, temp_files, short_files):
    """交互式清理"""
    click.secho("\n🔧 交互式清理模式", fg='blue', bold=True)
    
    selected_dirs = []
    selected_temp = []
    selected_short = []
    
    # 选择空目录
    if empty_dirs:
        items = [{
            'path': d,
            'display': os.path.basename(d)
        } for d in empty_dirs]
        
        selected = interactive_select(items, f"空目录 ({len(empty_dirs)} 个)", auto_select_all=True)
        if selected is not None:
            selected_dirs = [item['path'] for item in selected]
    
    # 选择临时文件
    if temp_files:
        selected = interactive_select(temp_files, f"临时文件 ({len(temp_files)} 个)", auto_select_all=True)
        if selected is not None:
            selected_temp = selected
    
    # 选择短文件
    if short_files:
        selected = interactive_select(short_files, f"过小文件 ({len(short_files)} 个)", auto_select_all=False)
        if selected is not None:
            selected_short = selected
    
    total = len(selected_dirs) + len(selected_temp) + len(selected_short)
    
    if total == 0:
        return None
    
    return selected_dirs, selected_temp, selected_short
