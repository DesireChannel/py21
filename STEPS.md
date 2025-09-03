# alpha

```powershell

reg export "HKCU\Environment" user_path.reg
reg export "HKLM\SYSTEM\CurrentControlSet\Control\Session Manager\Environment" system_path.reg

1. 将备份好的 user_path.reg 和 system_path.reg 文件拷贝到新电脑或系统。
2. 右键点击这两个文件，选择“合并”。当系统提示是否确认时，选择“是”。


# 导入 Chocolatey 的 PowerShell 模块
Import-Module "$env:ChocolateyInstall\helpers\chocolateyProfile.psm1"
# 然后再次运行 refreshenv
refreshenv


```

## beta

```bash
# 只切换Python版本（原有功能）：
python py21.py

# 设置环境变量：
python py21.py --on "JAVA_HOME=C:\Java" --on "PYTHONPATH=C:\Python\Lib"

# 移除环境变量：
python py21.py --off "JAVA_HOME" --off "PYTHONPATH"

# 合并环境变量值：
python py21.py --merge "PATH=C:\NewPath;C:\AnotherPath"

# 组合使用：
python py21.py --on "MY_VAR=my_value" --off "OLD_VAR" --merge "PATH=C:\NewTool"


```
