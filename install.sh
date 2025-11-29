#!/bin/bash
# Vault CLI 安装脚本

set -e

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
VAULT_PY="$SCRIPT_DIR/vault.py"

echo "🛠  Vault CLI 安装脚本"
echo "================================"

# 检查 Python
if ! command -v python3 &> /dev/null; then
    echo "❌ 未找到 Python 3"
    echo "请先安装 Python 3.7+"
    exit 1
fi

echo "✓ Python 版本: $(python3 --version)"

# 检查依赖
echo ""
echo "检查依赖..."

MISSING_DEPS=()

if ! python3 -c "import click" 2>/dev/null; then
    MISSING_DEPS+=("click")
fi

if ! python3 -c "import yaml" 2>/dev/null; then
    MISSING_DEPS+=("pyyaml")
fi

if [ ${#MISSING_DEPS[@]} -gt 0 ]; then
    echo "⚠️  缺少依赖: ${MISSING_DEPS[*]}"
    echo ""
    read -p "是否现在安装? [y/N]: " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        pip3 install "${MISSING_DEPS[@]}"
    else
        echo "请手动安装: pip3 install ${MISSING_DEPS[*]}"
        exit 1
    fi
else
    echo "✓ 所有依赖已安装"
fi

# 设置可执行权限
chmod +x "$VAULT_PY"
echo "✓ 设置可执行权限"

# 添加别名
echo ""
echo "配置命令别名..."
SHELL_RC=""

if [ -n "$ZSH_VERSION" ]; then
    SHELL_RC="$HOME/.zshrc"
elif [ -n "$BASH_VERSION" ]; then
    SHELL_RC="$HOME/.bashrc"
fi

if [ -z "$SHELL_RC" ]; then
    echo "⚠️  无法确定 shell 类型"
    echo "请手动添加以下行到您的 shell 配置文件："
    echo ""
    echo "alias vault='python3 $VAULT_PY'"
else
    ALIAS_LINE="alias vault='python3 $VAULT_PY'"
    
    if grep -q "alias vault=" "$SHELL_RC" 2>/dev/null; then
        echo "⚠️  别名已存在于 $SHELL_RC"
    else
        echo "" >> "$SHELL_RC"
        echo "# Vault CLI" >> "$SHELL_RC"
        echo "$ALIAS_LINE" >> "$SHELL_RC"
        echo "✓ 已添加别名到 $SHELL_RC"
    fi
    
    echo ""
    echo "运行以下命令使配置生效:"
    echo "  source $SHELL_RC"
fi

echo ""
echo "================================"
echo "✅ 安装完成！"
echo ""
echo "快速开始:"
echo "  vault --help        # 查看帮助"
echo "  vault stats         # 查看统计"
echo "  vault check         # 检查状态"
echo ""
