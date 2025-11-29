"""
交互式选择器（Git 风格）
"""
from typing import List, Dict, Any, Callable, Optional


class InteractiveSelector:
    """交互式选择器（Git 风格）"""
    
    def __init__(self, items: List[Dict[str, Any]], title: str = "选择项目"):
        """
        初始化选择器
        
        Args:
            items: 待选择的项目列表，每项应包含 'display' 键用于显示
            title: 标题
        """
        self.items = items
        self.title = title
        self.selected = [False] * len(items)
    
    def _display_items(self):
        """显示所有项目"""
        print(f"\n📋 {self.title}:\n")
        
        for i, item in enumerate(self.items, 1):
            mark = "x" if self.selected[i-1] else " "
            display = item.get('display', str(item))
            print(f"  {i:2d}) [{mark}] {display}")
    
    def _display_help(self):
        """显示帮助信息"""
        print("\n命令说明:")
        print("  a        - 全选所有项目")
        print("  n        - 取消所有选择")
        print("  1,2,5    - 切换指定项目的选中状态")
        print("  1-10     - 选择范围内的项目")
        print("  d        - 完成选择，执行操作")
        print("  q        - 退出，不执行任何操作")
        print("  ?        - 显示帮助")
    
    def _parse_selection(self, input_str: str):
        """解析用户输入的选择"""
        input_str = input_str.strip().lower()
        
        if input_str == 'a':
            # 全选
            self.selected = [True] * len(self.items)
            print("✓ 已全选所有项目")
        
        elif input_str == 'n':
            # 全不选
            self.selected = [False] * len(self.items)
            print("✓ 已取消所有选择")
        
        elif input_str == 'd':
            # 完成
            return 'done'
        
        elif input_str == 'q':
            # 退出
            return 'quit'
        
        elif input_str == '?':
            # 帮助
            self._display_help()
        
        else:
            # 解析数字或范围
            try:
                if '-' in input_str:
                    # 范围选择，如 1-10
                    parts = input_str.split('-')
                    if len(parts) == 2:
                        start = int(parts[0])
                        end = int(parts[1])
                        
                        for i in range(start, end + 1):
                            if 1 <= i <= len(self.items):
                                self.selected[i-1] = True
                        
                        print(f"✓ 已选择 {start}-{end}")
                
                elif ',' in input_str:
                    # 多个选择，如 1,2,5
                    numbers = [int(n.strip()) for n in input_str.split(',')]
                    
                    for num in numbers:
                        if 1 <= num <= len(self.items):
                            self.selected[num-1] = not self.selected[num-1]
                    
                    print(f"✓ 已切换选中状态: {input_str}")
                
                else:
                    # 单个选择
                    num = int(input_str)
                    if 1 <= num <= len(self.items):
                        self.selected[num-1] = not self.selected[num-1]
                        state = "选中" if self.selected[num-1] else "取消"
                        print(f"✓ {state}: {num}")
                    else:
                        print(f"⚠️  无效的编号: {num}")
            
            except ValueError:
                print(f"⚠️  无效的命令: {input_str}")
        
        return 'continue'
    
    def run(self) -> Optional[List[Dict[str, Any]]]:
        """
        运行交互式选择
        
        Returns:
            选中的项目列表，如果用户取消则返回 None
        """
        if not self.items:
            print("⚠️  没有可选择的项目")
            return None
        
        # 显示帮助
        self._display_help()
        
        while True:
            # 显示项目
            self._display_items()
            
            # 显示统计
            selected_count = sum(self.selected)
            print(f"\n已选择: {selected_count}/{len(self.items)}")
            
            # 获取用户输入
            try:
                user_input = input("\n请输入命令: ")
                result = self._parse_selection(user_input)
                
                if result == 'done':
                    # 用户确认
                    if selected_count == 0:
                        print("\n⚠️  没有选择任何项目")
                        confirm = input("确定要退出吗? [y/N]: ")
                        if confirm.lower() == 'y':
                            return None
                    else:
                        return [item for i, item in enumerate(self.items) if self.selected[i]]
                
                elif result == 'quit':
                    # 用户取消
                    print("\n已取消操作")
                    return None
            
            except KeyboardInterrupt:
                print("\n\n已取消操作")
                return None
            except EOFError:
                print("\n\n已取消操作")
                return None


def interactive_select(
    items: List[Dict[str, Any]],
    title: str = "选择项目",
    auto_select_all: bool = False
) -> Optional[List[Dict[str, Any]]]:
    """
    交互式选择项目
    
    Args:
        items: 待选择的项目列表
        title: 标题
        auto_select_all: 是否自动全选
    
    Returns:
        选中的项目列表，如果用户取消则返回 None
    """
    if not items:
        return None
    
    selector = InteractiveSelector(items, title)
    
    if auto_select_all:
        selector.selected = [True] * len(items)
    
    return selector.run()
