// Mac屏幕共享客户端JavaScript

class ScreenShareClient {
    constructor() {
        this.socket = null;
        this.clientId = null;
        this.isConnected = false;
        this.lastFrameTime = 0;
        this.frameCount = 0;
        this.fpsCounter = 0;
        this.latencySum = 0;
        this.latencyCount = 0;
        
        this.elements = {
            status: document.getElementById('status'),
            screen: document.getElementById('screen'),
            loading: document.getElementById('loading'),
            fitMode: document.getElementById('fitMode'),
            screenshotBtn: document.getElementById('screenshotBtn'),
            fullscreenBtn: document.getElementById('fullscreenBtn'),
            resolution: document.getElementById('resolution'),
            latency: document.getElementById('latency'),
            fps: document.getElementById('fps')
        };
        
        this.init();
    }
    
    init() {
        this.setupSocket();
        this.setupEventListeners();
        this.startStatsUpdate();
        this.registerDisplayInfo();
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
            this.updateStatus('disconnected', '连接断开');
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
        
        this.socket.on('settings_updated', (data) => {
            if (data.status === 'success') {
                console.log('设置更新成功');
            } else {
                console.error('设置更新失败:', data.message);
            }
        });
        
        this.socket.on('connect_error', (error) => {
            console.error('连接错误:', error);
            this.showError('无法连接到服务器');
        });
    }
    
    setupEventListeners() {
        // 适配模式改变
        this.elements.fitMode.addEventListener('change', () => {
            this.updateSettings({
                fit_mode: this.elements.fitMode.value
            });
        });
        
        // 截图按钮
        this.elements.screenshotBtn.addEventListener('click', () => {
            this.requestScreenshot();
        });
        
        // 全屏按钮
        this.elements.fullscreenBtn.addEventListener('click', () => {
            this.toggleFullscreen();
        });
        
        // 键盘快捷键
        document.addEventListener('keydown', (e) => {
            if (e.key === 'F11' || (e.key === 'f' && e.metaKey)) {
                e.preventDefault();
                this.toggleFullscreen();
            } else if (e.key === 'Escape' && document.fullscreenElement) {
                document.exitFullscreen();
            }
        });
        
        // 窗口大小改变
        window.addEventListener('resize', () => {
            this.registerDisplayInfo();
        });
        
        // 全屏状态改变
        document.addEventListener('fullscreenchange', () => {
            const isFullscreen = !!document.fullscreenElement;
            this.elements.fullscreenBtn.textContent = isFullscreen ? '退出全屏' : '全屏';
            
            if (isFullscreen) {
                document.body.classList.add('fullscreen');
            } else {
                document.body.classList.remove('fullscreen');
            }
            
            // 延迟注册显示信息，等待全屏动画完成
            setTimeout(() => {
                this.registerDisplayInfo();
            }, 100);
        });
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
            screen_height: screen.height
        };
        
        console.log('注册显示信息:', displayInfo);
        
        this.socket.emit('register_display', {
            client_id: this.clientId,
            display_info: displayInfo
        });
    }
    
    updateSettings(settings) {
        if (!this.clientId) return;
        
        this.socket.emit('update_settings', {
            client_id: this.clientId,
            settings: settings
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
    
    showLoading() {
        this.elements.loading.style.display = 'block';
        this.elements.screen.classList.remove('show');
    }
    
    hideLoading() {
        this.elements.loading.style.display = 'none';
    }
    
    showError(message) {
        // 创建错误消息元素（如果不存在）
        let errorElement = document.querySelector('.error-message');
        if (!errorElement) {
            errorElement = document.createElement('div');
            errorElement.className = 'error-message';
            document.body.appendChild(errorElement);
        }
        
        errorElement.textContent = message;
        errorElement.classList.add('show');
        
        // 3秒后自动隐藏
        setTimeout(() => {
            errorElement.classList.remove('show');
        }, 3000);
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
    window.screenShareClient = new ScreenShareClient();
});

// 页面卸载时清理
window.addEventListener('beforeunload', () => {
    if (window.screenShareClient && window.screenShareClient.socket) {
        window.screenShareClient.socket.disconnect();
    }
});