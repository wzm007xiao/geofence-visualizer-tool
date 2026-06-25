# 围栏抽稀可视化工具

## 功能

- 输入 WKT `POLYGON((lon lat,...))` 或坐标串 `lon,lat;lon,lat`
- 设置目标点数和外扩距离
- 使用和 Excel 批处理一致的 Shapely 精确算法
- 输出抽稀后的坐标串或 WKT
- 左右地图展示原始围栏和抽稀后围栏
- 校验闭合、无内相交、覆盖原始轮廓
- 可选高德地图背景，需要填写自己的高德 JS API Key

## 启动

### macOS

推荐双击 `Geofence Visualizer.app`。

如果使用 `.command` 方式，双击 `start-macos.command`。

如果终端出现 oh-my-zsh 更新提示，请先输入 `n` 取消更新，再重新双击启动。oh-my-zsh 的提示可能会截断脚本路径，导致 `no such file or directory`。

如果系统提示没有执行权限，打开终端进入工具目录后执行：

```bash
chmod +x start-macos.command start-macos.sh
./start-macos.command
```

### Windows

双击 `启动工具.bat`。

如果没有自动打开浏览器，请查看窗口里的地址，通常类似：

```text
http://127.0.0.1:8765/geofence-visualizer.html
```

复制到浏览器打开即可。

如果窗口一闪而过，请右键空白处打开终端，进入工具目录后执行：

```bat
start-windows.bat
```

新版启动脚本会停在窗口里显示错误原因，例如未安装 Python、依赖安装失败或端口占用。

## 依赖判断

首次启动会自动检查：

- Python 版本是否为 3.9 或更高
- 是否存在本地 `.venv` 环境
- 是否已安装 `Shapely`

如果缺少依赖，启动器会自动安装 `requirements.txt` 中的依赖。安装失败时，请检查网络，或手工执行：

```bash
python3 -m pip install -r requirements.txt
```

Windows 可使用：

```bat
py -3 -m pip install -r requirements.txt
```

## 使用方式

启动后会自动打开：

```text
http://127.0.0.1:8765/geofence-visualizer.html
```

如果浏览器没有自动打开，可以手动复制上面的地址访问。

## 注意

- 目标点数必须小于原始坐标点数。
- 如果输入坐标已闭合，最后一个点会被视为闭合重复点。
- 工具只在本机启动服务，不会上传数据。
- 高德地图背景需要可联网，并使用你自己的高德 JS API Key。
