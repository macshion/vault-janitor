"""
Undo 日志管理器
"""
import os
import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Any, Optional


class UndoManager:
    """Undo 日志管理器"""
    
    def __init__(self, logs_dir: str, retention_days: int = 30):
        """
        初始化 Undo 管理器
        
        Args:
            logs_dir: 日志目录
            retention_days: 日志保留天数
        """
        self.logs_dir = logs_dir
        self.retention_days = retention_days
        self._ensure_logs_dir()
    
    def _ensure_logs_dir(self):
        """确保日志目录存在"""
        os.makedirs(self.logs_dir, exist_ok=True)
    
    def create_undo_log(self, command: str, operations: Dict[str, List[Dict]]) -> str:
        """
        创建 undo 日志
        
        Args:
            command: 执行的命令
            operations: 操作记录，格式：
                {
                    "move": [{"from": "...", "to": "..."}],
                    "rename": [{"from": "...", "to": "..."}],
                    "delete": [{"path": "...", "type": "file/directory"}]
                }
        
        Returns:
            undo 日志文件路径
        """
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        filename = f"undo_{command.replace(' ', '_')}_{timestamp}.json"
        filepath = os.path.join(self.logs_dir, filename)
        
        undo_data = {
            "timestamp": datetime.now().isoformat(),
            "command": command,
            "operations": operations
        }
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(undo_data, f, ensure_ascii=False, indent=2)
        
        return filepath
    
    def list_undo_logs(self) -> List[Dict[str, Any]]:
        """
        列出所有可用的 undo 日志
        
        Returns:
            undo 日志列表，每项包含: filename, path, timestamp, command, summary
        """
        logs = []
        
        if not os.path.exists(self.logs_dir):
            return logs
        
        for filename in os.listdir(self.logs_dir):
            if not filename.startswith('undo_') or not filename.endswith('.json'):
                continue
            
            filepath = os.path.join(self.logs_dir, filename)
            
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                # 计算操作摘要
                ops = data.get('operations', {})
                summary = []
                
                if 'move' in ops and ops['move']:
                    summary.append(f"移动 {len(ops['move'])} 个文件")
                if 'rename' in ops and ops['rename']:
                    summary.append(f"重命名 {len(ops['rename'])} 个文件")
                if 'delete' in ops and ops['delete']:
                    summary.append(f"删除 {len(ops['delete'])} 项")
                
                # 计算时间差
                timestamp = datetime.fromisoformat(data['timestamp'])
                time_diff = datetime.now() - timestamp
                
                if time_diff.days == 0:
                    time_str = "今天"
                elif time_diff.days == 1:
                    time_str = "1天前"
                else:
                    time_str = f"{time_diff.days}天前"
                
                logs.append({
                    'filename': filename,
                    'path': filepath,
                    'timestamp': data['timestamp'],
                    'command': data['command'],
                    'summary': ', '.join(summary) if summary else '无操作',
                    'time_str': time_str,
                    'days_old': time_diff.days
                })
            
            except Exception as e:
                print(f"⚠️  无法读取 undo 日志 {filename}: {e}")
                continue
        
        # 按时间倒序排列
        logs.sort(key=lambda x: x['timestamp'], reverse=True)
        
        return logs
    
    def clean_expired_logs(self, dry_run: bool = False) -> int:
        """
        清理过期的 undo 日志
        
        Args:
            dry_run: 是否为预览模式
        
        Returns:
            清理的文件数量
        """
        if not os.path.exists(self.logs_dir):
            return 0
        
        cutoff_date = datetime.now() - timedelta(days=self.retention_days)
        cleaned_count = 0
        
        for filename in os.listdir(self.logs_dir):
            if not filename.startswith('undo_') or not filename.endswith('.json'):
                continue
            
            filepath = os.path.join(self.logs_dir, filename)
            
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                timestamp = datetime.fromisoformat(data['timestamp'])
                
                if timestamp < cutoff_date:
                    if dry_run:
                        print(f"  [预览] 将删除: {filename} ({data['command']})")
                    else:
                        os.remove(filepath)
                        print(f"  ✓ 已删除: {filename}")
                    
                    cleaned_count += 1
            
            except Exception as e:
                print(f"⚠️  处理文件 {filename} 时出错: {e}")
                continue
        
        return cleaned_count
    
    def load_undo_log(self, filepath: str) -> Optional[Dict[str, Any]]:
        """
        加载 undo 日志
        
        Args:
            filepath: 日志文件路径
        
        Returns:
            日志数据，如果失败返回 None
        """
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            print(f"❌ 无法加载 undo 日志: {e}")
            return None
