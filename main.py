"""
Easy-Buy 自动化采购助手
主程序入口
"""
import sys
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent))

from modules.main_controller import MainController


def main():
    """
    程序入口
    """
    try:
        # 创建主控制器
        controller = MainController()

        # 运行程序（启动 GUI）
        controller.run()

    except KeyboardInterrupt:
        print("\n程序被用户中断")
    except Exception as e:
        print(f"程序运行出错: {e}")
        import traceback
        traceback.print_exc()
    finally:
        print("程序已退出")


if __name__ == "__main__":
    main()
