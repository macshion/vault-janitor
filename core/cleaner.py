"""
仓库清理工具
"""
import os
from pathlib import Path
from typing import List, Dict, Set, Tuple, Optional


class VaultCleaner:
    """Vault 清理工具"""
    
    def __init__(self, vault_root: str, config: dict):
        """
        初始化清理器
        
        Args:
            vault_root: Vault 根目录
            config: 清理配置
        """
        self.vault_root = vault_root
        self.config = config
        self.empty_dirs: List[str] = []
        self.temp_files: List[Dict[str, str]] = []
        self.duplicate_files: List[Dict[str, any]] = []
        self.short_files: List[Dict[str, any]] = []
    
    def scan_empty_directories(self) -> List[str]:
        """
        扫描空目录
        
        Returns:
            空目录路径列表
        """
        empty_dirs = []
        
        for root, dirs, files in os.walk(self.vault_root, topdown=False):
            # 跳过隐藏目录和特殊目录
            if any(part.startswith('.') or part.startswith('_') for part in Path(root).parts):
                continue
            
            # 检查目录是否为空（没有文件，没有非空子目录）
            if not files and not dirs:
                empty_dirs.append(root)
            elif not files:
                # 检查所有子目录是否都在 empty_dirs 中
                all_subdirs_empty = all(
                    os.path.join(root, d) in empty_dirs for d in dirs
                )
                if all_subdirs_empty:
                    empty_dirs.append(root)
        
        self.empty_dirs = sorted(empty_dirs)
        return self.empty_dirs
    
    def scan_temp_files(self) -> List[Dict[str, str]]:
        """
        扫描临时文件（根据配置的扩展名）
        
        Returns:
            临时文件列表，每项包含 path, name, ext, size
        """
        delete_extensions = self.config.get('delete_extensions', [])
        temp_files = []
        
        for root, _, files in os.walk(self.vault_root):
            # 跳过特殊目录
            if any(part.startswith('_') for part in Path(root).parts):
                continue
            
            for filename in files:
                ext = os.path.splitext(filename)[1].lower()
                
                if ext in delete_extensions or filename in delete_extensions:
                    filepath = os.path.join(root, filename)
                    
                    try:
                        size = os.path.getsize(filepath)
                        temp_files.append({
                            'path': filepath,
                            'name': filename,
                            'ext': ext,
                            'size': size,
                            'display': f"{filename} ({self._format_size(size)})"
                        })
                    except OSError:
                        continue
        
        self.temp_files = sorted(temp_files, key=lambda x: x['name'])
        return self.temp_files
    
    def scan_short_files(self, min_size: int = 50) -> List[Dict[str, any]]:
        """
        扫描过小的 Markdown 文件
        
        Args:
            min_size: 最小文件大小（字节）
        
        Returns:
            短文件列表
        """
        short_files = []
        
        for root, _, files in os.walk(self.vault_root):
            # 跳过特殊目录
            if any(part.startswith('_') for part in Path(root).parts):
                continue
            
            for filename in files:
                if not filename.endswith('.md'):
                    continue
                
                filepath = os.path.join(root, filename)
                
                try:
                    size = os.path.getsize(filepath)
                    
                    if size < min_size:
                        short_files.append({
                            'path': filepath,
                            'name': filename,
                            'size': size,
                            'display': f"{filename} ({size} bytes)"
                        })
                except OSError:
                    continue
        
        self.short_files = sorted(short_files, key=lambda x: x['size'])
        return self.short_files
    
    def _format_size(self, size: int) -> str:
        """格式化文件大小"""
        if size < 1024:
            return f"{size} B"
        elif size < 1024 * 1024:
            return f"{size / 1024:.1f} KB"
        else:
            return f"{size / (1024 * 1024):.1f} MB"
    
    def delete_empty_directories(self, dirs: List[str], dry_run: bool = False) -> int:
        """
        删除空目录
        
        Args:
            dirs: 要删除的目录列表
            dry_run: 是否为预览模式
        
        Returns:
            删除的目录数量
        """
        deleted = 0
        
        # 安全检查：不允许删除特殊目录
        protected_dirs = {'_vaultcli', '_scripts', '.git', '.obsidian', '_z_logs'}
        
        for dir_path in sorted(dirs, reverse=True):  # 从深到浅删除
            if not os.path.exists(dir_path):
                continue
            
            # 检查是否为受保护目录
            dir_name = os.path.basename(dir_path)
            if dir_name in protected_dirs:
                print(f"  ⚠️  跳过受保护目录: {os.path.relpath(dir_path, self.vault_root)}")
                continue
            
            # 检查路径是否在 vault 内
            try:
                rel_path = os.path.relpath(dir_path, self.vault_root)
                if rel_path.startswith('..'):
                    print(f"  ⚠️  跳过 vault 外的目录: {dir_path}")
                    continue
            except ValueError:
                print(f"  ⚠️  跳过无效路径: {dir_path}")
                continue
            
            if dry_run:
                print(f"  [预览] 将删除目录: {os.path.relpath(dir_path, self.vault_root)}")
                deleted += 1
            else:
                try:
                    os.rmdir(dir_path)
                    print(f"  ✓ 已删除: {os.path.relpath(dir_path, self.vault_root)}")
                    deleted += 1
                except OSError as e:
                    print(f"  ✗ 删除失败: {os.path.relpath(dir_path, self.vault_root)} - {e}")
        
        return deleted
    
    def delete_temp_files(self, files: List[Dict[str, str]], dry_run: bool = False) -> int:
        """
        删除临时文件
        
        Args:
            files: 要删除的文件列表
            dry_run: 是否为预览模式
        
        Returns:
            删除的文件数量
        """
        deleted = 0
        
        for file_info in files:
            filepath = file_info['path']
            
            if not os.path.exists(filepath):
                continue
            
            # 检查路径是否在 vault 内
            try:
                rel_path = os.path.relpath(filepath, self.vault_root)
                if rel_path.startswith('..'):
                    print(f"  ⚠️  跳过 vault 外的文件: {filepath}")
                    continue
            except ValueError:
                print(f"  ⚠️  跳过无效路径: {filepath}")
                continue
            
            if dry_run:
                print(f"  [预览] 将删除: {os.path.relpath(filepath, self.vault_root)}")
                deleted += 1
            else:
                try:
                    os.remove(filepath)
                    print(f"  ✓ 已删除: {os.path.relpath(filepath, self.vault_root)}")
                    deleted += 1
                except OSError as e:
                    print(f"  ✗ 删除失败: {os.path.relpath(filepath, self.vault_root)} - {e}")
        
        return deleted
    
    def get_operations_summary(self) -> Dict[str, List]:
        """
        获取所有操作的摘要
        
        Returns:
            操作摘要字典
        """
        return {
            'empty_dirs': [os.path.relpath(d, self.vault_root) for d in self.empty_dirs],
            'temp_files': [os.path.relpath(f['path'], self.vault_root) for f in self.temp_files],
            'short_files': [os.path.relpath(f['path'], self.vault_root) for f in self.short_files]
        }
    
    def create_undo_log_data(self, deleted_dirs: List[str], deleted_files: List[str]) -> Dict:
        """
        创建 undo 日志数据
        
        Args:
            deleted_dirs: 已删除的目录列表
            deleted_files: 已删除的文件列表
        
        Returns:
            undo 操作数据
        """
        operations = {
            'move': [],
            'rename': [],
            'delete': []
        }
        
        # 记录删除的目录
        for dir_path in deleted_dirs:
            operations['delete'].append({
                'path': dir_path,
                'type': 'directory'
            })
        
        # 记录删除的文件
        for file_path in deleted_files:
            operations['delete'].append({
                'path': file_path,
                'type': 'file'
            })
        
        return operations
