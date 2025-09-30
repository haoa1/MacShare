// 增强的Mac远程桌面客户端JavaScript

class EnhancedScreenShareClient {
    constructor() {
        this.socket = null;
        this.clientId = null;
        this.isConnected = false;
        this.inputEnabled = false;
        this.lastFrameTime = 0;
        this.frameCount = 0;
        this.fpsCounter = 0;
        this.latencySum = 0;
        this.latencyCount = 0;
        this.inputEventCount = 0;
        
        // 鼠标状态
        this.mouseDown = false;
        this.lastMousePos = { x: 0, y: 0 };
        
        // 键盘状态
        this.pressedKeys = new Set();
        
        this.elements = {
            status: document.getElementById('status'),
            inputStatus: document.getElementById('inputStatus'),
            screen: document.getElementById('screen'),
            loading: document.getElementById('loading'),
            screenContainer: document.getElementById('screenContainer'),
            inputOverlay: document.getElementById('inputOverlay'),
            fitMode: document.getElementById('fitMode'),
            performanceMode: document.getElementById('performanceMode'),
            inputControlBtn: document.getElementById('inputControlBtn'),
            clipboardBtn: document.getElementById('clipboardBtn'),
            screenshotBtn: document.getElementById('screenshotBtn'),
            fullscreenBtn: document.getElementById('fullscreenBtn'),
            resolution: document.getElementById('resolution'),
            latency: document.getElementById('latency'),
            fps: document.getElementById('fps'),
            inputEvents: document.getElementById('inputEvents')
        };
        
        this.init();
    }
    
    init() {
        this.setupSocket();
        this.setupEventListeners();
        this.startStatsUpdate();
        this.detectDeviceInfo();
    }
    
    detectDeviceInfo() {
        // 检测设备信息
        this.deviceInfo = {
            userAgent: navigator.userAgent,
            platform: navigator.platform,
            isMac: navigator.platform.indexOf('Mac') !== -1,
            isRetina: window.devicePixelRatio > 1,
            screenWidth: screen.width,
            screenHeight: screen.height,
            colorDepth: screen.colorDepth
        };
        
        console.log('设备信息:', this.deviceInfo);
    }
    
    setupSocket() {
        this.socket = io();
        
        this.socket.on('connect', () => {
            console.log('连接到服务器');
            this.updateStatus('connecting', '连接中...');
        });
        
        this.socket.on('connected', (data) => {
            console.log('服务器确认连接:', data);
            this.clientId = data.client_id;
            this.isConnected = true;
            this.updateStatus('connected', '已连接');
            this.registerDisplayInfo();
        });
        
        this.socket.on('disconnect', () => {
            console.log('与服务器断开连接');
            this.isConnected = false;
            this.inputEnabled = false;
            this.updateStatus('disconnected', '连接断开');
            this.updateInputStatus(false);
            this.showError('与服务器连接断开，正在尝试重连...');
        });
        
        this.socket.on('screen_frame', (data) => {
            this.handleScreenFrame(data);
        });
        
        this.socket.on('screenshot', (data) => {
            this.handleScreenshot(data);
        });
        
        this.socket.on('display_registered', (data) => {
            if (data.status === 'success') {
                console.log('显示信息注册成功');
                this.hideLoading();
            } else {
                console.error('显示信息注册失败:', data.message);
                this.showError('显示信息注册失败');
            }
        });
        
        this.socket.on('input_control_status', (data) => {
            this.inputEnabled = data.enabled;
            this.updateInputStatus(data.enabled);
            if (!data.enabled && data.message) {
                this.showError(data.message);
            }
        });
        
        this.socket.on('clipboard_update', (data) => {
            this.handleClipboardUpdate(data);
        });
        
        this.socket.on('clipboard_status', (data) => {
            if (data.status === 'success') {
                this.showClipboardNotification('剪贴板已同步');
            }
        });
        
        this.socket.on('connect_error', (error) => {
            console.error('连接错误:', error);
            this.showError('无法连接到服务器');
        });
    }
    
    setupEventListeners() {
        // 显示设置
        this.elements.fitMode.addEventListener('change', () => {
            this.updateSettings({
                fit_mode: this.elements.fitMode.value
            });
        });
        
        this.elements.performanceMode.addEventListener('change', () => {
            this.updatePerformanceMode(this.elements.performanceMode.value);
        });
        
        // 控制按钮
        this.elements.inputControlBtn.addEventListener('click', () => {
            this.toggleInputControl();
        });
        
        this.elements.clipboardBtn.addEventListener('click', () => {
            this.syncClipboard();
        });
        
        this.elements.screenshotBtn.addEventListener('click', () => {
            this.requestScreenshot();
        });
        
        this.elements.fullscreenBtn.addEventListener('click', () => {
            this.toggleFullscreen();
        });
        
        // 输入事件监听
        this.setupInputListeners();
        
        // 窗口事件
        window.addEventListener('resize', () => {
            this.registerDisplayInfo();
        });
        
        document.addEventListener('fullscreenchange', () => {
            const isFullscreen = !!document.fullscreenElement;
            this.elements.fullscreenBtn.textContent = isFullscreen ? '退出全屏' : '全屏';
            
            if (isFullscreen) {
                document.body.classList.add('fullscreen');
            } else {
                document.body.classList.remove('fullscreen');
            }
            
            setTimeout(() => {
                this.registerDisplayInfo();
            }, 100);
        });
        
        // 阻止右键菜单
        document.addEventListener('contextmenu', (e) => {
            if (this.inputEnabled) {
                e.preventDefault();
            }
        });
    }
    
    setupInputListeners() {
        const overlay = this.elements.inputOverlay;
        
        // 鼠标事件
        overlay.addEventListener('mousemove', (e) => {
            if (this.inputEnabled) {
                this.sendMouseEvent('mousemove', e);
            }
        });
        
        overlay.addEventListener('mousedown', (e) => {
            if (this.inputEnabled) {
                e.preventDefault();
                this.mouseDown = true;
                this.sendMouseEvent('mousedown', e);
            }
        });
        
        overlay.addEventListener('mouseup', (e) => {
            if (this.inputEnabled) {
                e.preventDefault();
                this.mouseDown = false;
                this.sendMouseEvent('mouseup', e);
            }
        });
        
        overlay.addEventListener('click', (e) => {
            if (this.inputEnabled) {
                e.preventDefault();
            }
        });
        
        overlay.addEventListener('wheel', (e) => {
            if (this.inputEnabled) {
                e.preventDefault();
                this.sendScrollEvent(e);
            }
        });
        
        // 键盘事件
        document.addEventListener('keydown', (e) => {
            if (this.inputEnabled) {
                e.preventDefault();
                this.sendKeyboardEvent('keydown', e);
            }
        });
        
        document.addEventListener('keyup', (e) => {
            if (this.inputEnabled) {
                e.preventDefault();
                this.sendKeyboardEvent('keyup', e);
            }
        });
        
        // 阻止某些默认行为
        document.addEventListener('keydown', (e) => {
            if (this.inputEnabled) {
                // 阻止常见的浏览器快捷键
                if ((e.metaKey || e.ctrlKey) && ['r', 'w', 't', 'n'].includes(e.key.toLowerCase())) {
                    e.preventDefault();
                }
                if (e.key === 'F5' || (e.metaKey && e.key === 'r')) {
                    e.preventDefault();
                }
            }
        });
    }
    
    sendMouseEvent(type, event) {
        const rect = this.elements.screen.getBoundingClientRect();
        const x = (event.clientX - rect.left) / rect.width * this.elements.screen.naturalWidth;
        const y = (event.clientY - rect.top) / rect.height * this.elements.screen.naturalHeight;
        
        let button = null;
        if (event.button === 0) button = 'left';
        else if (event.button === 1) button = 'middle';
        else if (event.button === 2) button = 'right';
        
        this.socket.emit('mouse_event', {
            client_id: this.clientId,
            type: type,
            x: Math.round(x),
            y: Math.round(y),
            button: button
        });
        
        this.inputEventCount++;
    }
    
    sendScrollEvent(event) {
        const rect = this.elements.screen.getBoundingClientRect();
        const x = (event.clientX - rect.left) / rect.width * this.elements.screen.naturalWidth;
        const y = (event.clientY - rect.top) / rect.height * this.elements.screen.naturalHeight;
        
        this.socket.emit('mouse_event', {
            client_id: this.clientId,
            type: 'scroll',
            x: Math.round(x),
            y: Math.round(y),
            deltaX: event.deltaX,
            deltaY: event.deltaY
        });
        
        this.inputEventCount++;
    }
    
    sendKeyboardEvent(type, event) {
        const modifiers = [];
        if (event.shiftKey) modifiers.push('Shift');
        if (event.ctrlKey) modifiers.push('Control');
        if (event.altKey) modifiers.push('Alt');
        if (event.metaKey) modifiers.push('Meta');
        
        this.socket.emit('keyboard_event', {
            client_id: this.clientId,
            type: type,
            key: event.key,
            code: event.code,
            modifiers: modifiers
        });
        
        this.inputEventCount++;
    }
    
    registerDisplayInfo() {
        if (!this.clientId) return;
        
        const displayInfo = {
            width: window.innerWidth,
            height: window.innerHeight,
            pixel_ratio: window.devicePixelRatio || 1,
            fit_mode: this.elements.fitMode.value,
            user_agent: navigator.userAgent,
            screen_width: screen.width,
            screen_height: screen.height,
            color_depth: screen.colorDepth,
            color_space: this.detectColorSpace(),
            brightness: 1.0,
            contrast: 1.0,
            saturation: 1.0
        };
        
        console.log('注册显示信息:', displayInfo);
        
        this.socket.emit('register_display', {
            client_id: this.clientId,
            display_info: displayInfo
        });
    }
    
    detectColorSpace() {
        // 简单的色彩空间检测
        if (this.deviceInfo.isMac) {
            return 'P3'; // Mac通常支持P3色域
        }
        return 'sRGB';
    }
    
    updateSettings(settings) {
        if (!this.clientId) return;
        
        this.socket.emit('update_settings', {
            client_id: this.clientId,
            settings: settings
        });
    }
    
    updatePerformanceMode(mode) {
        // 发送到服务器
        fetch('/api/settings', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                performance_mode: mode
            })
        });
        
        // 更新UI指示器
        this.showPerformanceIndicator(mode);
    }
    
    showPerformanceIndicator(mode) {
        let indicator = document.querySelector('.performance-indicator');
        if (!indicator) {
            indicator = document.createElement('div');
            indicator.className = 'performance-indicator';
            this.elements.screenContainer.appendChild(indicator);
        }
        
        indicator.className = `performance-indicator ${mode}`;
        indicator.textContent = {
            'performance': '性能优先',
            'balanced': '平衡模式',
            'quality': '质量优先'
        }[mode];
        
        // 3秒后隐藏
        setTimeout(() => {
            if (indicator.parentNode) {
                indicator.parentNode.removeChild(indicator);
            }
        }, 3000);
    }
    
    toggleInputControl() {
        if (this.inputEnabled) {
            this.inputEnabled = false;
            this.updateInputStatus(false);
        } else {
            this.socket.emit('enable_input_control', {
                client_id: this.clientId
            });
        }
    }
    
    syncClipboard() {
        this.socket.emit('clipboard_get', {
            client_id: this.clientId
        });
    }
    
    requestScreenshot() {
        if (!this.clientId) return;
        
        this.socket.emit('request_screenshot', {
            client_id: this.clientId
        });
    }
    
    handleScreenFrame(data) {
        const now = Date.now();
        const latency = now - (data.timestamp * 1000);
        
        // 更新图像
        this.elements.screen.src = data.image;
        this.elements.screen.classList.add('show');
        this.hideLoading();
        
        // 更新统计信息
        this.frameCount++;
        this.latencySum += latency;
        this.latencyCount++;
        
        // 更新分辨率信息
        if (data.size) {
            this.elements.resolution.textContent = `${data.size[0]}×${data.size[1]}`;
        }
        
        this.lastFrameTime = now;
    }
    
    handleScreenshot(data) {
        // 创建下载链接
        const link = document.createElement('a');
        link.href = data.image;
        link.download = `screenshot_${new Date().toISOString().slice(0, 19).replace(/:/g, '-')}.jpg`;
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
    }
    
    handleClipboardUpdate(data) {
        if (data.type === 'text') {
            // 尝试写入剪贴板
            if (navigator.clipboard && navigator.clipboard.writeText) {
                navigator.clipboard.writeText(data.content).then(() => {
                    this.showClipboardNotification('剪贴板已更新');
                }).catch(err => {
                    console.error('写入剪贴板失败:', err);
                });
            }
        }
    }
    
    toggleFullscreen() {
        if (document.fullscreenElement) {
            document.exitFullscreen();
        } else {
            document.documentElement.requestFullscreen();
        }
    }
    
    updateStatus(status, text) {
        this.elements.status.className = `status ${status}`;
        this.elements.status.textContent = text;
    }
    
    updateInputStatus(enabled) {
        this.inputEnabled = enabled;
        this.elements.inputStatus.textContent = `输入控制: ${enabled ? '已启用' : '未启用'}`;
        this.elements.inputStatus.className = enabled ? 'input-status enabled' : 'input-status';
        this.elements.inputControlBtn.textContent = enabled ? '禁用输入控制' : '启用输入控制';
        this.elements.inputControlBtn.className = enabled ? 'enabled' : '';
        
        // 显示/隐藏光标
        document.body.style.cursor = enabled ? 'none' : 'default';
    }
    
    showLoading() {
        this.elements.loading.style.display = 'flex';
        this.elements.screen.classList.remove('show');
    }
    
    hideLoading() {
        this.elements.loading.style.display = 'none';
    }
    
    showError(message) {
        let errorElement = document.querySelector('.error-message');
        if (!errorElement) {
            errorElement = document.createElement('div');
            errorElement.className = 'error-message';
            document.body.appendChild(errorElement);
        }
        
        errorElement.textContent = message;
        errorElement.classList.add('show');
        
        setTimeout(() => {
            errorElement.classList.remove('show');
        }, 3000);
    }
    
    showClipboardNotification(message) {
        let notification = document.querySelector('.clipboard-notification');
        if (!notification) {
            notification = document.createElement('div');
            notification.className = 'clipboard-notification';
            document.body.appendChild(notification);
        }
        
        notification.textContent = message;
        notification.classList.add('show');
        
        setTimeout(() => {
            notification.classList.remove('show');
        }, 2000);
    }
    
    startStatsUpdate() {
        setInterval(() => {
            // 计算FPS
            const fps = this.fpsCounter;
            this.elements.fps.textContent = `${fps} FPS`;
            this.fpsCounter = 0;
            
            // 计算平均延迟
            if (this.latencyCount > 0) {
                const avgLatency = Math.round(this.latencySum / this.latencyCount);
                this.elements.latency.textContent = `${avgLatency}ms`;
                this.latencySum = 0;
                this.latencyCount = 0;
            }
            
            // 更新输入事件计数
            this.elements.inputEvents.textContent = this.inputEventCount;
            
            // 检查连接状态
            const now = Date.now();
            if (this.isConnected && now - this.lastFrameTime > 5000) {
                this.showError('长时间未收到画面数据');
            }
        }, 1000);
        
        // FPS计数器
        setInterval(() => {
            this.fpsCounter = this.frameCount;
            this.frameCount = 0;
        }, 1000);
    }
}

// 页面加载完成后初始化客户端
document.addEventListener('DOMContentLoaded', () => {
    window.enhancedScreenShareClient = new EnhancedScreenShareClient();
});

// 页面卸载时清理
window.addEventListener('beforeunload', () => {
    if (window.enhancedScreenShareClient && window.enhancedScreenShareClient.socket) {
        window.enhancedScreenShareClient.socket.disconnect();
    }
});