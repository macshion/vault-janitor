"""
配置文件加载和管理
"""
import os
import yaml
from pathlib import Path
from typing import Dict, Any, Optional


class Settings:
    """配置管理类"""
    
    def __init__(self, config_path: Optional[str] = None):
        """
        初始化配置
        
        Args:
            config_path: 配置文件路径，默认为 vault.config.yaml
        """
        self.vault_root = self._find_vault_root()
        
        if config_path is None:
            config_path = os.path.join(self.vault_root, '_vaultcli', 'vault.config.yaml')
        
        self.config_path = config_path
        self.config = self._load_config()
    
    def _find_vault_root(self) -> str:
        """查找 vault 根目录（包含 _vaultcli 的目录）"""
        current = Path.cwd()
        
        # 向上查找包含 _vaultcli 的目录
        while current != current.parent:
            if (current / '_vaultcli').exists():
                return str(current)
            current = current.parent
        
        # 如果没找到，返回当前目录
        return str(Path.cwd())
    
    def _load_config(self) -> Dict[str, Any]:
        """加载配置文件"""
        if not os.path.exists(self.config_path):
            print(f"⚠️  配置文件不存在: {self.config_path}")
            print("   使用默认配置")
            return self._default_config()
        
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
                return config or {}
        except Exception as e:
            print(f"❌ 加载配置文件失败: {e}")
            print("   使用默认配置")
            return self._default_config()
    
    def _default_config(self) -> Dict[str, Any]:
        """默认配置"""
        return {
            'global': {
                'dry_run': False,
                'auto_backup': True,
                'generate_undo_log': True,
                'undo_retention_days': 30,
                'auto_clean_undo': True
            },
            'git': {
                'enabled': True,
                'remote_url': 'git@github.com:username/vault.git',
                'auto_push': True,
                'commit_message_prefix': 'Auto backup before'
            },
            'vault_root': '.',
            'logs_dir': '_z_logs',
            'scripts_dir': '_scripts',
            'folders': {
                'inbox': '01_Inbox',
                'sidebusiness': '02_SideBusiness',
                'knowledge': '03_Knowledge',
                'projects': '04_Projects',
                'content': '05_Content',
                'ideas': '06_IdeaVault',
                'assets': 'assets'
            },
            'clean': {
                'remove_empty_dirs': True,
                'min_file_size': 50,
                'backup_before_delete': True,
                'delete_extensions': [
                    '.DS_Store', '.gdoc', '.gsheet', 
                    '.icloud', '.swp', '.tmp', '.bak'
                ]
            }
        }
    
    def get(self, key_path: str, default=None):
        """
        获取配置值（支持点号分隔的路径）
        
        Args:
            key_path: 配置键路径，如 'global.dry_run'
            default: 默认值
            
        Returns:
            配置值
        """
        keys = key_path.split('.')
        value = self.config
        
        for key in keys:
            if isinstance(value, dict) and key in value:
                value = value[key]
            else:
                return default
        
        return value
    
    def get_logs_dir(self) -> str:
        """获取日志目录的绝对路径"""
        logs_dir = self.get('logs_dir', '_z_logs')
        return os.path.join(self.vault_root, logs_dir)
    
    def get_scripts_dir(self) -> str:
        """获取脚本目录的绝对路径"""
        scripts_dir = self.get('scripts_dir', '_scripts')
        return os.path.join(self.vault_root, scripts_dir)
    
    def is_dry_run(self) -> bool:
        """是否为 dry-run 模式"""
        return self.get('global.dry_run', False)
    
    def is_auto_backup_enabled(self) -> bool:
        """是否启用自动备份"""
        return self.get('global.auto_backup', True)
    
    def is_git_enabled(self) -> bool:
        """是否启用 Git 集成"""
        return self.get('git.enabled', True)
    
    def get_undo_retention_days(self) -> int:
        """获取 undo 日志保留天数"""
        return self.get('global.undo_retention_days', 30)
    
    def should_auto_clean_undo(self) -> bool:
        """是否自动清理过期 undo 日志"""
        return self.get('global.auto_clean_undo', True)


# 全局配置实例
_settings = None


def get_settings(config_path: Optional[str] = None) -> Settings:
    """获取全局配置实例"""
    global _settings
    if _settings is None:
        _settings = Settings(config_path)
    return _settings
