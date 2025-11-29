"""
通用工具函数
"""
import os
from pathlib import Path


def ensure_directory(dir_path: str) -> bool:
    """
    确保目录存在
    
    Args:
        dir_path: 目录路径
    
    Returns:
        是否成功创建或目录已存在
    """
    try:
        os.makedirs(dir_path, exist_ok=True)
        return True
    except Exception as e:
        print(f"❌ 无法创建目录 {dir_path}: {e}")
        return False


def safe_remove_file(file_path: str) -> bool:
    """
    安全删除文件
    
    Args:
        file_path: 文件路径
    
    Returns:
        是否成功删除
    """
    try:
        if os.path.exists(file_path):
            os.remove(file_path)
            return True
        return False
    except Exception as e:
        print(f"❌ 无法删除文件 {file_path}: {e}")
        return False


def safe_remove_directory(dir_path: str) -> bool:
    """
    安全删除空目录
    
    Args:
        dir_path: 目录路径
    
    Returns:
        是否成功删除
    """
    try:
        if os.path.exists(dir_path) and os.path.isdir(dir_path):
            os.rmdir(dir_path)
            return True
        return False
    except Exception as e:
        print(f"❌ 无法删除目录 {dir_path}: {e}")
        return False


def get_relative_path(path: str, base_path: str) -> str:
    """
    获取相对路径，处理异常情况
    
    Args:
        path: 文件路径
        base_path: 基础路径
    
    Returns:
        相对路径
    """
    try:
        return os.path.relpath(path, base_path)
    except ValueError:
        # 在 Windows 上，不同驱动器的路径无法计算相对路径
        return path


def is_safe_to_delete(path: str, vault_root: str) -> bool:
    """
    检查路径是否安全删除（避免删除重要目录）
    
    Args:
        path: 要检查的路径
        vault_root: Vault 根目录
    
    Returns:
        是否安全
    """
    # 确保路径在 vault 内
    try:
        rel_path = os.path.relpath(path, vault_root)
        if rel_path.startswith('..'):
            return False
    except ValueError:
        return False
    
    # 不允许删除特殊目录
    protected_dirs = ['_vaultcli', '_scripts', '.git', '.obsidian']
    path_parts = Path(path).parts
    
    for protected in protected_dirs:
        if protected in path_parts:
            return False
    
    return True
