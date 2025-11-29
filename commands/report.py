#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
生成 Vault 分析报告
"""

import os
import json
import re
import click
from datetime import datetime
from pathlib import Path
from collections import defaultdict, Counter


def execute_report(ctx, output_format='markdown', open_after=False):
    """
    生成 Vault 分析报告
    
    Args:
        ctx: Click Context 对象
        output_format: 输出格式 ('markdown', 'json', 'both')
        open_after: 是否在生成后打开报告
    """
    settings = ctx.settings
    vault_root = settings.vault_root
    logs_dir = os.path.join(vault_root, '_z_logs')
    
    # 确保日志目录存在
    os.makedirs(logs_dir, exist_ok=True)
    
    click.echo("📊 开始分析 Vault...")
    click.echo(f"仓库路径: {vault_root}")
    
    # 创建分析器
    analyzer = VaultAnalyzer(vault_root, logs_dir)
    
    # 执行分析
    analyzer.analyze_directory_structure()
    report = analyzer.generate_report()
    
    # 保存报告
    report_files = analyzer.save_report(report, output_format)
    
    # 打印摘要
    analyzer.print_summary(report)
    
    click.echo(f"\n✅ 报告已生成:")
    for file_path in report_files:
        click.echo(f"  {file_path}")
    
    # 打开报告
    if open_after and report_files:
        import subprocess
        try:
            subprocess.run(['open', report_files[0]])
            click.echo(f"\n📖 已打开报告: {report_files[0]}")
        except Exception as e:
            click.echo(f"⚠️  无法打开报告: {e}", err=True)
    
    return report_files


class VaultAnalyzer:
    """Vault 分析器"""
    
    def __init__(self, vault_root, logs_dir):
        self.vault_root = vault_root
        self.logs_dir = logs_dir
        
        self.stats = {
            'total_files': 0,
            'total_dirs': 0,
            'markdown_files': 0,
            'image_files': 0,
            'other_files': 0,
            'total_size_bytes': 0,
            'total_words': 0,
            'files_with_yaml': 0,
            'files_with_tags': 0,
            'total_links': 0,
        }
        
        self.dir_stats = {}
        self.file_types = defaultdict(int)
        self.all_tags = []
        self.markdown_files = []
        self.largest_files = []
        self.recent_files = []
    
    def should_exclude(self, path):
        """判断是否排除某些目录"""
        excluded = ['.obsidian', '.trash', '.git', 'node_modules', '_vaultcli']
        rel_path = os.path.relpath(path, self.vault_root)
        
        for exc in excluded:
            if rel_path.startswith(exc) or f'/{exc}/' in rel_path:
                return True
        return False
    
    def extract_yaml_tags(self, content):
        """从 YAML frontmatter 提取标签"""
        tags = []
        yaml_match = re.match(r'^---\s*\n(.*?)\n---', content, re.DOTALL)
        
        if yaml_match:
            yaml_content = yaml_match.group(1)
            in_tags = False
            
            for line in yaml_content.split('\n'):
                if line.strip().startswith('tags:'):
                    in_tags = True
                    continue
                if in_tags:
                    if line.strip().startswith('-'):
                        tag = line.strip().lstrip('-').strip()
                        tags.append(tag)
                    elif not line.startswith(' '):
                        break
        
        return tags
    
    def count_words(self, text):
        """统计字数（中文、日文、英文）"""
        chinese = len(re.findall(r'[\u4e00-\u9fff]', text))
        japanese = len(re.findall(r'[\u3040-\u309f\u30a0-\u30ff]', text))
        english = len(re.findall(r'\b[a-zA-Z]+\b', text))
        return chinese + japanese + english
    
    def count_links(self, content):
        """统计链接数量"""
        wiki_links = len(re.findall(r'\[\[([^\]]+)\]\]', content))
        md_links = len(re.findall(r'\[([^\]]+)\]\(([^)]+)\)', content))
        return wiki_links + md_links
    
    def analyze_markdown_file(self, file_path):
        """分析单个 Markdown 文件"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            stat = os.stat(file_path)
            size = stat.st_size
            mtime = datetime.fromtimestamp(stat.st_mtime)
            
            # 检查 YAML
            has_yaml = content.startswith('---\n')
            
            # 提取标签
            tags = self.extract_yaml_tags(content)
            has_tags = len(tags) > 0
            
            # 统计字数和链接
            word_count = self.count_words(content)
            link_count = self.count_links(content)
            
            # 更新统计
            self.stats['total_words'] += word_count
            if has_yaml:
                self.stats['files_with_yaml'] += 1
            if has_tags:
                self.stats['files_with_tags'] += 1
                self.all_tags.extend(tags)
            self.stats['total_links'] += link_count
            
            rel_path = os.path.relpath(file_path, self.vault_root)
            
            # 记录最大文件
            self.largest_files.append((rel_path, size, word_count))
            
            # 记录最近文件
            self.recent_files.append((rel_path, mtime))
            
        except Exception:
            pass
    
    def analyze_directory_structure(self):
        """分析目录结构"""
        click.echo("正在扫描文件...")
        
        for root, dirs, files in os.walk(self.vault_root):
            # 过滤排除目录
            dirs[:] = [d for d in dirs if not self.should_exclude(os.path.join(root, d))]
            
            if self.should_exclude(root):
                continue
            
            self.stats['total_dirs'] += len(dirs)
            
            # 分析目录
            rel_root = os.path.relpath(root, self.vault_root)
            if rel_root == '.':
                rel_root = '/'
            
            dir_info = {
                'path': rel_root,
                'file_count': 0,
                'md_count': 0,
                'total_size': 0,
                'subdirs': len(dirs)
            }
            
            for file in files:
                file_path = os.path.join(root, file)
                self.stats['total_files'] += 1
                
                try:
                    size = os.path.getsize(file_path)
                    self.stats['total_size_bytes'] += size
                    dir_info['total_size'] += size
                    dir_info['file_count'] += 1
                except:
                    continue
                
                # 文件类型统计
                ext = os.path.splitext(file)[1].lower()
                self.file_types[ext if ext else 'no_extension'] += 1
                
                # Markdown 文件
                if file.endswith('.md'):
                    self.stats['markdown_files'] += 1
                    dir_info['md_count'] += 1
                    self.analyze_markdown_file(file_path)
                
                # 图片文件
                elif ext in ['.png', '.jpg', '.jpeg', '.gif', '.webp', '.svg', '.avif']:
                    self.stats['image_files'] += 1
                else:
                    self.stats['other_files'] += 1
            
            self.dir_stats[rel_root] = dir_info
        
        click.echo(f"✓ 扫描完成: {self.stats['total_files']} 个文件")
    
    def generate_report(self):
        """生成分析报告"""
        click.echo("正在生成报告...")
        
        # 排序数据
        self.largest_files.sort(key=lambda x: x[1], reverse=True)
        self.recent_files.sort(key=lambda x: x[1], reverse=True)
        
        # 标签统计
        tag_counter = Counter(self.all_tags)
        top_tags = tag_counter.most_common(30)
        
        # 目录统计
        top_dirs = sorted(
            [(path, info) for path, info in self.dir_stats.items()],
            key=lambda x: x[1]['md_count'],
            reverse=True
        )[:10]
        
        report = {
            'generated_at': datetime.now().isoformat(),
            'vault_path': self.vault_root,
            'overall_stats': {
                'total_files': self.stats['total_files'],
                'total_directories': self.stats['total_dirs'],
                'total_size_mb': round(self.stats['total_size_bytes'] / 1024 / 1024, 2),
                'markdown_files': self.stats['markdown_files'],
                'image_files': self.stats['image_files'],
                'other_files': self.stats['other_files'],
                'total_words': self.stats['total_words'],
                'files_with_yaml': self.stats['files_with_yaml'],
                'files_with_tags': self.stats['files_with_tags'],
                'yaml_coverage': f"{(self.stats['files_with_yaml']/self.stats['markdown_files']*100):.1f}%" if self.stats['markdown_files'] > 0 else "0%",
                'total_links': self.stats['total_links'],
                'avg_words_per_file': round(self.stats['total_words'] / self.stats['markdown_files']) if self.stats['markdown_files'] > 0 else 0
            },
            'file_types': dict(sorted(self.file_types.items(), key=lambda x: x[1], reverse=True)),
            'top_tags': [{'tag': tag, 'count': count} for tag, count in top_tags],
            'top_directories': [
                {
                    'path': path,
                    'markdown_files': info['md_count'],
                    'total_files': info['file_count'],
                    'size_mb': round(info['total_size'] / 1024 / 1024, 2)
                }
                for path, info in top_dirs
            ],
            'largest_files': [
                {
                    'path': path,
                    'size_kb': round(size / 1024, 2),
                    'words': words
                }
                for path, size, words in self.largest_files[:20]
            ],
            'recent_files': [
                {
                    'path': path,
                    'modified': mtime.strftime('%Y-%m-%d %H:%M')
                }
                for path, mtime in self.recent_files[:20]
            ]
        }
        
        return report
    
    def save_report(self, report, output_format):
        """保存报告"""
        report_files = []
        
        # JSON 格式
        if output_format in ['json', 'both']:
            json_file = os.path.join(self.logs_dir, 'vault_analysis_report.json')
            with open(json_file, 'w', encoding='utf-8') as f:
                json.dump(report, f, ensure_ascii=False, indent=2)
            report_files.append(json_file)
        
        # Markdown 格式
        if output_format in ['markdown', 'both']:
            md_file = os.path.join(self.logs_dir, 'vault_analysis_report.md')
            self._write_markdown_report(report, md_file)
            report_files.append(md_file)
        
        return report_files
    
    def _write_markdown_report(self, report, md_file):
        """写入 Markdown 格式报告"""
        with open(md_file, 'w', encoding='utf-8') as f:
            f.write("# Obsidian Vault 分析报告\n\n")
            f.write(f"**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"**仓库路径**: `{self.vault_root}`\n\n")
            f.write("---\n\n")
            
            # 概览统计
            stats = report['overall_stats']
            f.write("## 📊 整体概览\n\n")
            f.write(f"- **总文件数**: {stats['total_files']:,}\n")
            f.write(f"- **总目录数**: {stats['total_directories']:,}\n")
            f.write(f"- **总大小**: {stats['total_size_mb']:,} MB\n")
            f.write(f"- **Markdown 文件**: {stats['markdown_files']:,}\n")
            f.write(f"- **图片文件**: {stats['image_files']:,}\n")
            f.write(f"- **其他文件**: {stats['other_files']:,}\n")
            f.write(f"- **总字数**: {stats['total_words']:,}\n")
            f.write(f"- **平均每文件字数**: {stats['avg_words_per_file']:,}\n\n")
            
            # 文档元数据
            f.write("## 📝 文档元数据\n\n")
            f.write(f"- **包含 YAML**: {stats['files_with_yaml']:,} ({stats['yaml_coverage']})\n")
            f.write(f"- **包含标签**: {stats['files_with_tags']:,}\n")
            f.write(f"- **总链接数**: {stats['total_links']:,}\n\n")
            
            # 文件类型分布
            f.write("## 📁 文件类型分布 (Top 15)\n\n")
            f.write("| 扩展名 | 数量 |\n")
            f.write("|--------|------|\n")
            for ext, count in list(report['file_types'].items())[:15]:
                ext_display = ext if ext != 'no_extension' else '(无扩展名)'
                f.write(f"| `{ext_display}` | {count} |\n")
            f.write("\n")
            
            # 热门标签
            if report['top_tags']:
                f.write("## 🏷️ 热门标签 (Top 30)\n\n")
                f.write("| 标签 | 使用次数 |\n")
                f.write("|------|----------|\n")
                for tag_info in report['top_tags']:
                    f.write(f"| `{tag_info['tag']}` | {tag_info['count']} |\n")
                f.write("\n")
            
            # 主要目录
            f.write("## 📂 主要目录统计 (Top 10)\n\n")
            f.write("| 目录 | Markdown | 总文件 | 大小(MB) |\n")
            f.write("|------|----------|--------|----------|\n")
            for dir_info in report['top_directories']:
                f.write(f"| `{dir_info['path']}` | {dir_info['markdown_files']} | {dir_info['total_files']} | {dir_info['size_mb']} |\n")
            f.write("\n")
            
            # 最大文件
            f.write("## 📈 最大的文件 (Top 20)\n\n")
            f.write("| 文件 | 大小(KB) | 字数 |\n")
            f.write("|------|----------|------|\n")
            for file_info in report['largest_files']:
                f.write(f"| `{file_info['path']}` | {file_info['size_kb']} | {file_info['words']:,} |\n")
            f.write("\n")
            
            # 最近修改
            f.write("## 🕒 最近修改的文件 (Top 20)\n\n")
            f.write("| 文件 | 修改时间 |\n")
            f.write("|------|----------|\n")
            for file_info in report['recent_files']:
                f.write(f"| `{file_info['path']}` | {file_info['modified']} |\n")
            f.write("\n")
            
            f.write("---\n\n")
            f.write("*本报告由 vault 工具自动生成*\n")
    
    def print_summary(self, report):
        """打印摘要"""
        click.echo("\n" + "="*60)
        click.echo("分析摘要")
        click.echo("="*60)
        
        stats = report['overall_stats']
        
        click.echo(f"\n📊 整体统计:")
        click.echo(f"  文件总数: {stats['total_files']:,}")
        click.echo(f"  Markdown: {stats['markdown_files']:,}")
        click.echo(f"  图片: {stats['image_files']:,}")
        click.echo(f"  总大小: {stats['total_size_mb']:,} MB")
        click.echo(f"  总字数: {stats['total_words']:,}")
        
        click.echo(f"\n📝 文档质量:")
        click.echo(f"  YAML 覆盖率: {stats['yaml_coverage']}")
        click.echo(f"  包含标签: {stats['files_with_tags']:,}")
        click.echo(f"  平均字数: {stats['avg_words_per_file']:,} 字/文件")
        
        if report['top_tags']:
            click.echo(f"\n🏷️ 热门标签 (Top 5):")
            for tag_info in report['top_tags'][:5]:
                click.echo(f"  {tag_info['tag']}: {tag_info['count']} 次")
        
        click.echo(f"\n📂 主要目录 (Top 5):")
        for dir_info in report['top_directories'][:5]:
            click.echo(f"  {dir_info['path']}: {dir_info['markdown_files']} 个文档")
