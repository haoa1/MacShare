# Mac Screen Share

一个用于在Mac之间共享屏幕的软件，支持自动适配不同显示器分辨率。

## 功能特性

- 实时屏幕捕获和传输
- 自动适配接收端显示器分辨率
- 低延迟传输
- 简洁的Web界面
- 支持多客户端连接

## 技术架构

- **后端**: Python + Flask + Flask-SocketIO
- **前端**: HTML5 + JavaScript + WebSocket
- **屏幕捕获**: PIL/Pillow + macOS截图API
- **图像处理**: 动态缩放和压缩

## 安装和使用

### 安装依赖
```bash
pip install -r requirements.txt
```

### 启动服务器（共享端）
```bash
python server.py
```

### 连接客户端（接收端）
在浏览器中访问: `http://[服务器IP]:5000`

## 项目结构

```
mac_screen_share/
├── server.py              # 主服务器
├── screen_capture.py      # 屏幕捕获模块
├── display_adapter.py     # 显示适配模块
├── static/               # 静态文件
│   ├── css/
│   ├── js/
│   └── index.html
├── templates/            # HTML模板
├── requirements.txt      # Python依赖
└── README.md
```