# LiveKit Realtime API

基于 LiveKit Agent 的 Realtime API，完全兼容 OpenAI Realtime API 格式，支持音频和视频输入。

## 特性

- 完全兼容 OpenAI Realtime API 协议
- 支持实时音频交互（PCM16, 24kHz）
- 支持视频输入（摄像头/屏幕共享）
- 服务端 VAD 自动检测
- 函数调用（Tool Calling）
- 低延迟语音处理（Deepgram STT/TTS）
- OpenAI GPT-4o 支持

## 快速开始

### 安装

```bash
pip install -e .
```

### 配置

复制环境变量示例：

```bash
cp .env.example .env
```

编辑 `.env` 文件，填入必要的 API 密钥。

### 启动服务

```bash
python -m realtime_api.main
```

### 连接 WebSocket

```python
import websockets
import json

async def connect():
    async with websockets.connect(
        "ws://localhost:8000/v1/realtime?token=YOUR_TOKEN"
    ) as ws:
        # 接收 session.created 事件
        response = await ws.recv()
        print(json.loads(response))

        # 发送音频数据
        await ws.send(json.dumps({
            "type": "input_audio_buffer.append",
            "audio": "base64_encoded_audio..."
        }))

asyncio.run(connect())
```

## API 文档

详见 [API 参考](./docs/api.md)

## 许可证

MIT