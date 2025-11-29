"""
Git 备份管理器
"""
import os
import subprocess
from datetime import datetime
from typing import Optional, Tuple


class GitManager:
    """Git 备份管理器"""
    
    def __init__(self, vault_root: str, remote_url: str, auto_push: bool = True):
        """
        初始化 Git 管理器
        
        Args:
            vault_root: Vault 根目录
            remote_url: Git 远程仓库 URL
            auto_push: 是否自动推送到远程
        """
        self.vault_root = vault_root
        self.remote_url = remote_url
        self.auto_push = auto_push
    
    def _run_git_command(self, args: list) -> Tuple[bool, str, str]:
        """
        执行 git 命令
        
        Args:
            args: git 命令参数列表
        
        Returns:
            (成功, 标准输出, 标准错误)
        """
        try:
            result = subprocess.run(
                ['git'] + args,
                cwd=self.vault_root,
                capture_output=True,
                text=True,
                timeout=30
            )
            
            success = result.returncode == 0
            return success, result.stdout, result.stderr
        
        except subprocess.TimeoutExpired:
            return False, "", "Git 命令超时"
        except Exception as e:
            return False, "", str(e)
    
    def is_git_repo(self) -> bool:
        """检查是否为 Git 仓库"""
        success, _, _ = self._run_git_command(['rev-parse', '--git-dir'])
        return success
    
    def has_uncommitted_changes(self) -> bool:
        """检查是否有未提交的更改"""
        success, stdout, _ = self._run_git_command(['status', '--porcelain'])
        if not success:
            return False
        return len(stdout.strip()) > 0
    
    def create_backup(self, message_prefix: str = "Auto backup before") -> Tuple[bool, str]:
        """
        创建 Git 备份（commit + push）
        
        Args:
            message_prefix: 提交消息前缀
        
        Returns:
            (成功, 消息)
        """
        if not self.is_git_repo():
            return False, "❌ 当前目录不是 Git 仓库"
        
        # 检查是否有更改
        if not self.has_uncommitted_changes():
            return True, "✓ 没有需要备份的更改"
        
        # 添加所有更改
        success, _, stderr = self._run_git_command(['add', '-A'])
        if not success:
            return False, f"❌ Git add 失败: {stderr}"
        
        # 创建提交
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        commit_message = f"{message_prefix}: {timestamp}"
        
        success, _, stderr = self._run_git_command(['commit', '-m', commit_message])
        if not success:
            return False, f"❌ Git commit 失败: {stderr}"
        
        result_msg = f"✓ 创建备份提交: \"{commit_message}\""
        
        # 推送到远程
        if self.auto_push:
            print("  推送到远程仓库...")
            success, stdout, stderr = self._run_git_command(['push'])
            
            if success:
                result_msg += f"\n✓ 推送到远程: {self.remote_url}"
            else:
                # 推送失败不算致命错误，本地已经有备份了
                result_msg += f"\n⚠️  推送失败: {stderr.strip()}"
                result_msg += "\n  (本地已创建备份提交)"
        
        return True, result_msg
    
    def get_status(self) -> str:
        """获取 Git 状态信息"""
        if not self.is_git_repo():
            return "❌ 不是 Git 仓库"
        
        # 获取当前分支
        success, branch, _ = self._run_git_command(['branch', '--show-current'])
        branch = branch.strip() if success else "unknown"
        
        # 获取状态
        success, status, _ = self._run_git_command(['status', '--short'])
        
        if not success:
            return f"当前分支: {branch}\n状态: 无法获取"
        
        status_lines = status.strip().split('\n') if status.strip() else []
        file_count = len([l for l in status_lines if l.strip()])
        
        if file_count == 0:
            status_msg = "✓ 工作树干净"
        else:
            status_msg = f"⚠️  {file_count} 个文件有更改"
        
        return f"当前分支: {branch}\n{status_msg}"
    
    def check_remote_connection(self) -> Tuple[bool, str]:
        """检查远程连接"""
        success, stdout, stderr = self._run_git_command(['ls-remote', '--heads', self.remote_url])
        
        if success:
            return True, f"✓ 远程仓库连接正常: {self.remote_url}"
        else:
            return False, f"❌ 无法连接到远程仓库: {stderr.strip()}"
