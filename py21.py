#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Python版本切换工具
需要以管理员权限运行
"""

import os
import re
import sys
import ctypes
import winreg
import subprocess
import argparse
from typing import List, Dict, Tuple

def is_admin():
    """检查是否以管理员权限运行"""
    try:
        return ctypes.windll.shell32.IsUserAnAdmin()
    except:
        return False

def refresh_environment():
    """刷新环境变量"""
    try:
        # 通知系统环境变量已更改
        HWND_BROADCAST = 0xFFFF
        WM_SETTINGCHANGE = 0x1A
        SMTO_ABORTIFHUNG = 0x0002
        
        ctypes.windll.user32.SendMessageTimeoutW(
            HWND_BROADCAST, WM_SETTINGCHANGE, 0, "Environment", 
            SMTO_ABORTIFHUNG, 1000, None
        )
        return True
    except:
        return False

def search_python_installations(drives: List[str]) -> List[Dict]:
    """
    搜索指定驱动器上的Python安装目录
    """
    python_installations = []
    
    for drive in drives:
        drive_path = drive + '\\'
        
        try:
            items = os.listdir(drive_path)
            for item in items:
                item_path = os.path.join(drive_path, item)
                
                if os.path.isdir(item_path) and re.match(r'^Python\d{2,3}$', item):
                    scripts_path = os.path.join(item_path, 'Scripts')
                    
                    if os.path.exists(scripts_path) and os.path.isdir(scripts_path):
                        python_installations.append({
                            'path': item_path,
                            'version': item,
                            'scripts_path': scripts_path,
                            'drive': drive
                        })
                        
        except PermissionError:
            print(f"无权限访问 {drive} 盘")
        except FileNotFoundError:
            print(f"驱动器 {drive} 不存在")
        except Exception as e:
            print(f"搜索 {drive} 盘时出错: {e}")
    
    return python_installations

def get_current_path() -> List[str]:
    """获取当前的系统Path环境变量"""
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, 
                          r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment", 
                          0, winreg.KEY_READ) as key:
            path_value, _ = winreg.QueryValueEx(key, "Path")
            return path_value.split(';')
    except Exception as e:
        print(f"获取环境变量失败: {e}")
        return []

def get_current_python_path() -> str:
    """
    获取当前环境变量中设置的Python路径
    """
    current_path = get_current_path()
    
    # 查找Python路径
    for path in current_path:
        if re.match(r'.*Python\d{2,3}[\\/]?$', path):
            return path.rstrip('\\/')
    
    return ""

def get_environment_variable(name: str) -> str:
    """
    获取系统环境变量的值
    """
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, 
                          r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment", 
                          0, winreg.KEY_READ) as key:
            value, _ = winreg.QueryValueEx(key, name)
            return value
    except FileNotFoundError:
        return ""  # 环境变量不存在
    except Exception as e:
        print(f"获取环境变量 {name} 失败: {e}")
        return ""

def set_environment_variable(name: str, value: str) -> bool:
    """
    设置系统环境变量
    """
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, 
                          r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment", 
                          0, winreg.KEY_WRITE) as key:
            winreg.SetValueEx(key, name, 0, winreg.REG_EXPAND_SZ, value)
        refresh_environment()
        print(f"已设置环境变量: {name}={value}")
        return True
    except Exception as e:
        print(f"设置环境变量 {name} 失败: {e}")
        return False

def remove_environment_variable(name: str) -> bool:
    """
    移除系统环境变量
    """
    if name.upper() == "PATH":
        print("错误：不能移除Path环境变量！")
        return False
        
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, 
                          r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment", 
                          0, winreg.KEY_WRITE) as key:
            winreg.DeleteValue(key, name)
        refresh_environment()
        print(f"已移除环境变量: {name}")
        return True
    except FileNotFoundError:
        print(f"环境变量 {name} 不存在")
        return True  # 变量不存在也算移除成功
    except Exception as e:
        print(f"移除环境变量 {name} 失败: {e}")
        return False

def merge_environment_variable(name: str, values: str) -> bool:
    """
    合并值到环境变量，避免重复
    """
    if not values:
        print("错误：没有提供要合并的值")
        return False
        
    # 获取当前值
    current_value = get_environment_variable(name)
    current_values = current_value.split(';') if current_value else []
    
    # 解析要添加的新值
    new_values = values.split(';')
    
    # 去重并合并
    merged_values = current_values.copy()
    for value in new_values:
        if value and value not in merged_values:
            merged_values.append(value)
    
    # 设置新值
    new_value = ';'.join(merged_values)
    return set_environment_variable(name, new_value)

def parse_key_value_pair(pair_str: str) -> Tuple[str, str]:
    """
    解析key=value格式的字符串
    """
    if '=' not in pair_str:
        raise ValueError(f"无效的格式: {pair_str}，应使用key=value格式")
    
    parts = pair_str.split('=', 1)
    return parts[0].strip(), parts[1].strip()

def get_actual_python_version() -> str:
    """
    实际执行python命令获取版本号
    """
    try:
        result = subprocess.run(['python', '--version'], 
                              capture_output=True, text=True, timeout=5)
        if result.returncode == 0:
            return result.stdout.strip()
        else:
            return "无法获取版本"
    except Exception as e:
        return f"执行失败: {e}"

def update_environment_variable(python_path: str, scripts_path: str) -> bool:
    """
    更新系统环境变量
    """
    try:
        # 获取当前Path
        current_path = get_current_path()
        
        # 过滤掉所有现有的Python路径
        filtered_path = []
        python_patterns = [
            re.compile(r'.*Python\d{2,3}[\\/]?$'),
            re.compile(r'.*Python\d{2,3}[\\/]Scripts[\\/]?$')
        ]
        
        for path in current_path:
            if not any(pattern.match(path) for pattern in python_patterns):
                filtered_path.append(path)
        
        # 添加新的Python路径
        new_path = filtered_path + [python_path, scripts_path]
        new_path_str = ';'.join(new_path)
        
        # 更新注册表
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, 
                          r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment", 
                          0, winreg.KEY_WRITE) as key:
            winreg.SetValueEx(key, "Path", 0, winreg.REG_EXPAND_SZ, new_path_str)
        
        # 刷新环境变量
        refresh_environment()
        
        return True
        
    except Exception as e:
        print(f"更新环境变量失败: {e}")
        return False

def test_python_version(selected_python: Dict) -> bool:
    """
    测试Python版本切换是否成功
    
    Args:
        selected_python: 选择的Python安装信息
    
    Returns:
        是否切换成功
    """
    print("测试当前Python版本...")
    
    # 获取实际运行的Python版本
    actual_version = get_actual_python_version()
    print(f"当前运行的Python版本: {actual_version}")
    
    # 检查是否匹配选择的版本
    expected_version = f"Python {selected_python['version'].replace('Python', '')}"
    if expected_version in actual_version:
        print("Python版本切换成功！")
        return True
    else:
        print(f"警告：选择的版本是 {selected_python['version']}，但实际运行的是 {actual_version}")
        print("可能需要重新打开命令行窗口使更改完全生效")
        return False

def handle_environment_operations(args):
    """
    处理环境变量操作
    """
    if not is_admin():
        print("请以管理员权限运行此脚本！")
        return False
    
    success = True
    
    # 处理设置操作
    if args.on:
        for pair in args.on:
            try:
                key, value = parse_key_value_pair(pair)
                if not set_environment_variable(key, value):
                    success = False
            except ValueError as e:
                print(e)
                success = False
    
    # 处理移除操作
    if args.off:
        for key in args.off:
            if not remove_environment_variable(key):
                success = False
    
    # 处理合并操作
    if args.merge:
        for pair in args.merge:
            try:
                key, values = parse_key_value_pair(pair)
                if not merge_environment_variable(key, values):
                    success = False
            except ValueError as e:
                print(e)
                success = False
    
    return success

def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="Python版本切换和环境变量管理工具")
    parser.add_argument('--on', action='append', help='设置环境变量，格式: key=value')
    parser.add_argument('--off', action='append', help='移除环境变量，格式: key')
    parser.add_argument('--merge', action='append', help='合并环境变量值，格式: key=value1;value2')
    
    args = parser.parse_args()
    
    # 如果有环境变量操作参数，优先处理
    if args.on or args.off or args.merge:
        if handle_environment_operations(args):
            print("环境变量操作完成")
        else:
            print("环境变量操作部分失败")
        return
    
    # 如果没有环境变量操作参数，执行Python版本切换
    print("=" * 50)
    print("Python版本切换工具")
    print("=" * 50)
    
    # 检查管理员权限
    if not is_admin():
        print("请以管理员权限运行此脚本！")
        input("按回车键退出...")
        return
    
    # 获取当前使用的Python路径
    current_python_path = get_current_python_path()
    print(f"当前环境变量中的Python路径: {current_python_path if current_python_path else '未设置'}")
    
    # 显示当前实际运行的Python版本
    current_version = get_actual_python_version()
    print(f"当前运行的Python版本: {current_version}")
    
    # 获取要搜索的驱动器
    drives = ['C:', 'D:']
    additional_drive = input("请输入额外的盘符（如E:，直接回车跳过）: ").strip()
    if additional_drive and re.match(r'^[A-Z]:$', additional_drive.upper()):
        drives.append(additional_drive.upper())
    
    # 搜索Python安装
    print("\n正在搜索Python安装...")
    python_installations = search_python_installations(drives)
    
    if not python_installations:
        print("未找到有效的Python安装！")
        input("按回车键退出...")
        return
    
    # 显示找到的Python版本，当前使用的在序号前标记星号
    print(f"\n找到 {len(python_installations)} 个Python安装:")
    for i, installation in enumerate(python_installations, 1):
        is_current = (installation['path'] == current_python_path)
        current_marker = "* " if is_current else "  "
        print(f"{current_marker}{i}. {installation['version']} - {installation['path']}")
    
    # 让用户选择
    try:
        choice = int(input(f"\n请选择要切换的Python版本 (1-{len(python_installations)}): "))
        if choice < 1 or choice > len(python_installations):
            print("无效的选择！")
            input("按回车键退出...")
            return
        
        selected_python = python_installations[choice - 1]
        
        # 检查是否已经是当前版本
        if selected_python['path'] == current_python_path:
            print(f"\n{selected_python['version']} 已经是当前使用的版本，无需切换")
            input("按回车键退出...")
            return
        
        print(f"\n您选择了: {selected_python['version']}")
        print(f"Python路径: {selected_python['path']}")
        print(f"Scripts路径: {selected_python['scripts_path']}")
        
        # 确认操作
        confirm = input("\n确认要切换吗？(y/N): ").strip().lower()
        if confirm != 'y':
            print("操作已取消")
            input("按回车键退出...")
            return
        
        # 更新环境变量
        print("正在更新环境变量...")
        if update_environment_variable(selected_python['path'], selected_python['scripts_path']):
            print("环境变量更新成功！")
            
            # 刷新环境变量后等待一下
            print("\n正在刷新环境变量...")
            import time
            time.sleep(2)
            
            # 测试新版本
            print("正在测试新配置...")
            success = test_python_version(selected_python)
            
            if not success:
                print("\n注意：环境变量已更新，但可能需要重新打开命令行窗口")
                print("或者运行以下命令立即生效：")
                print("refreshenv")
            
        else:
            print("环境变量更新失败！")
            
    except ValueError:
        print("请输入有效的数字！")
    except Exception as e:
        print(f"发生错误: {e}")
    
    input("\n按回车键退出...")

if __name__ == "__main__":
    main()