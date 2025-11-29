"""
Undo 命令实现
"""
import os
import shutil
import click
from typing import Dict, Optional
from core.undo_manager import UndoManager


def execute_undo(ctx, settings, log_file: str):
    """
    执行撤销操作
    
    Args:
        ctx: Click 上下文
        settings: 配置对象
        log_file: undo 日志文件路径
    """
    click.secho(f"🔄 撤销操作", fg='blue', bold=True)
    
    # 加载 undo 日志
    undo_mgr = UndoManager(settings.get_logs_dir())
    
    # 如果只提供文件名，尝试在日志目录中查找
    if not os.path.exists(log_file):
        potential_path = os.path.join(settings.get_logs_dir(), log_file)
        if os.path.exists(potential_path):
            log_file = potential_path
        else:
            click.secho(f"❌ 找不到 undo 日志文件: {log_file}", fg='red')
            click.echo("使用 'vault undo --list' 查看可用日志")
            return
    
    undo_data = undo_mgr.load_undo_log(log_file)
    
    if not undo_data:
        return
    
    # 显示undo信息
    click.echo(f"\n📋 Undo 日志信息:")
    click.echo(f"  时间: {undo_data['timestamp']}")
    click.echo(f"  命令: {undo_data['command']}")
    
    operations = undo_data.get('operations', {})
    
    # 统计操作数量
    move_count = len(operations.get('move', []))
    rename_count = len(operations.get('rename', []))
    delete_count = len(operations.get('delete', []))
    
    click.echo(f"\n将要执行的操作:")
    if move_count > 0:
        click.echo(f"  - 恢复移动: {move_count} 个文件")
    if rename_count > 0:
        click.echo(f"  - 恢复重命名: {rename_count} 个文件")
    if delete_count > 0:
        click.secho(f"  - ⚠️  已删除的文件无法恢复: {delete_count} 项", fg='yellow')
    
    # 确认
    if not ctx.dry_run and not ctx.yes:
        if not click.confirm('\n是否继续?', default=False):
            click.echo("已取消撤销")
            return
    
    # 执行撤销
    if ctx.dry_run:
        _preview_undo(operations, settings.vault_root)
    else:
        _execute_undo_operations(operations, settings.vault_root, ctx.force)
    
    if ctx.dry_run:
        click.secho("\n🔍 [DRY-RUN] 预览完成", fg='yellow')
    else:
        click.secho("\n✅ 撤销完成！", fg='green')
        click.echo(f"\n⚠️  注意: 已删除的 {delete_count} 项文件/目录无法恢复")


def _preview_undo(operations: Dict, vault_root: str):
    """预览撤销操作"""
    click.echo("\n🔍 [DRY-RUN] 将执行以下操作:\n")
    
    # 预览移动撤销
    for move in operations.get('move', []):
        from_path = move['from']
        to_path = move['to']
        click.echo(f"  移动回: {to_path} -> {from_path}")
    
    # 预览重命名撤销
    for rename in operations.get('rename', []):
        from_path = rename['from']
        to_path = rename['to']
        click.echo(f"  重命名回: {to_path} -> {from_path}")
    
    # 预览删除（无法恢复）
    for delete in operations.get('delete', []):
        path = delete['path']
        dtype = delete['type']
        click.secho(f"  [无法恢复] {dtype}: {path}", fg='red')


def _execute_undo_operations(operations: Dict, vault_root: str, force: bool = False):
    """执行撤销操作"""
    click.echo("\n🔄 执行撤销操作...")
    
    success_count = 0
    skip_count = 0
    error_count = 0
    
    # 撤销移动操作（移回原位置）
    for move in operations.get('move', []):
        from_path = move['from']  # 原始位置
        to_path = move['to']      # 当前位置
        
        result = _undo_move(to_path, from_path, force)
        if result == 'success':
            success_count += 1
        elif result == 'skip':
            skip_count += 1
        else:
            error_count += 1
    
    # 撤销重命名操作（改回原名）
    for rename in operations.get('rename', []):
        from_path = rename['from']  # 原始名称
        to_path = rename['to']      # 当前名称
        
        result = _undo_move(to_path, from_path, force)
        if result == 'success':
            success_count += 1
        elif result == 'skip':
            skip_count += 1
        else:
            error_count += 1
    
    # 汇总
    click.echo(f"\n📊 操作结果:")
    click.secho(f"  ✓ 成功: {success_count}", fg='green')
    if skip_count > 0:
        click.secho(f"  ○ 跳过: {skip_count}", fg='yellow')
    if error_count > 0:
        click.secho(f"  ✗ 失败: {error_count}", fg='red')


def _undo_move(current_path: str, original_path: str, force: bool) -> str:
    """
    撤销移动/重命名操作
    
    Returns:
        'success', 'skip', 'error'
    """
    # 检查当前文件是否存在
    if not os.path.exists(current_path):
        click.secho(f"  ✗ 文件不存在: {os.path.basename(current_path)}", fg='red')
        return 'error'
    
    # 检查目标位置是否已存在文件
    if os.path.exists(original_path):
        if not force:
            click.secho(f"  ○ 跳过（目标已存在）: {os.path.basename(original_path)}", fg='yellow')
            return 'skip'
        else:
            # 强制模式：备份现有文件
            backup_path = original_path + '.backup'
            try:
                shutil.move(original_path, backup_path)
                click.echo(f"  ℹ️  备份现有文件: {os.path.basename(original_path)} -> {os.path.basename(backup_path)}")
            except Exception as e:
                click.secho(f"  ✗ 备份失败: {e}", fg='red')
                return 'error'
    
    # 确保目标目录存在
    target_dir = os.path.dirname(original_path)
    os.makedirs(target_dir, exist_ok=True)
    
    # 移动文件回原位置
    try:
        shutil.move(current_path, original_path)
        click.secho(f"  ✓ 恢复: {os.path.basename(current_path)} -> {os.path.basename(original_path)}", fg='green')
        return 'success'
    except Exception as e:
        click.secho(f"  ✗ 失败: {e}", fg='red')
        return 'error'
