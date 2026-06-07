<template>
  <view class="chat-container">
    <scroll-view class="msg-scroll" scroll-y :scroll-into-view="scrollId">
      <view class="msg-list">
        <view 
          v-for="msg in messages" 
          :key="msg.id" 
          :id="'msg-' + msg.id"
          class="msg-row" 
          :class="msg.role === 'user' ? 'row-user' : 'row-ai'"
        >
          <view class="avatar">{{ msg.role === 'user' ? '👤' : '🤖' }}</view>
          <view class="bubble">
            <text>{{ msg.text }}</text>
            <view class="cursor" v-if="msg.role === 'assistant' && msg.isTyping">|</view>
          </view>
        </view>
        <view id="bottom-anchor"></view>
      </view>
    </scroll-view>

    <!-- 底部输入栏 -->
    <view class="input-bar">
      <input class="input-box" v-model="inputText" placeholder="请描述或输入您的问题..." @confirm="sendMessage" />
      <button class="send-btn" @tap="sendMessage" :disabled="isAiTyping">发送</button>
    </view>
  </view>
</template>

<script>
// 引入项目自带鉴权工具（自动带token）
import http from '@/common/request/request.js'
import config from '@/config.js'

export default {
  data() {
    return {
      socketTask: null,
      inputText: '',
      messages: [
        { id: 1, role: 'assistant', text: '您好，我是交通事故纠纷AI助理，请描述您的事故纠纷情况...', isTyping: false }
      ],
      isAiTyping: false,
      scrollId: ''
    };
  },
  onLoad() {
    this.connectWS();
  },
  onUnload() {
    if (this.socketTask) this.socketTask.close();
  },
  methods: {
    connectWS() {
      const token = uni.getStorageSync('token');
      if (!token) {
        uni.showToast({ title: '请先登录', icon: 'none' });
        return;
      }

      // ✅ 使用项目配置的域名 + 自动携带 token（ws 鉴权）
      const baseUrl = config.baseUrl.replace('http', 'ws');
      const wsUrl = `${baseUrl}/v1/traffic/chat/ws?token=${encodeURIComponent(token)}`;

      this.socketTask = uni.connectSocket({
        url: wsUrl,
        fail: (err) => {
          console.log('ws连接失败', err);
          uni.showToast({ title: 'AI连接失败', icon: 'none' });
        }
      });

      this.socketTask.onMessage((res) => {
        const data = JSON.parse(res.data);
        
        if (data.type === 'chunk') {
          const lastMsg = this.messages[this.messages.length - 1];
          if (lastMsg && lastMsg.role === 'assistant') {
            lastMsg.text += data.content;
            this.scrollToBottom();
          }
        } else if (data.type === 'done') {
          this.isAiTyping = false;
          const lastMsg = this.messages[this.messages.length - 1];
          if (lastMsg) lastMsg.isTyping = false;
        } else if (data.type === 'error') {
          this.isAiTyping = false;
          uni.showToast({ title: data.content || 'AI出错', icon: 'none' });
        }
      });

      this.socketTask.onError((err) => {
        console.log('WebSocket错误', err);
      });
    },

    sendMessage() {
      if (!this.inputText.trim() || this.isAiTyping) return;
      const userText = this.inputText;
      this.inputText = '';

      const userId = Date.now();
      this.messages.push({ id: userId, role: 'user', text: userText });
      
      const aiId = userId + 1;
      this.messages.push({ id: aiId, role: 'assistant', text: '', isTyping: true });
      this.isAiTyping = true;
      
      this.scrollToBottom();

      // 发送消息
      this.socketTask.send({
        data: userText,
        fail: () => {
          uni.showToast({ title: '发送失败', icon: 'none' });
          this.isAiTyping = false;
        }
      });
    },

    scrollToBottom() {
      this.$nextTick(() => {
        this.scrollId = 'bottom-anchor';
      });
    }
  }
};
</script>

<style scoped>
.chat-container { display: flex; flex-direction: column; height: 100vh; background-color: #f3f5f8; }
.msg-scroll { flex: 1; overflow: hidden; }
.msg-list { padding: 30rpx; }
.msg-row { display: flex; margin-bottom: 30rpx; }
.row-user { flex-direction: row-reverse; }
.avatar { width: 70rpx; height: 70rpx; background: #fff; border-radius: 50%; text-align: center; line-height: 70rpx; font-size: 38rpx; box-shadow: 0 2rpx 8rpx rgba(0,0,0,0.05); }
.bubble { max-width: 500rpx; padding: 20rpx; border-radius: 16rpx; font-size: 26rpx; margin: 0 20rpx; line-height: 1.5; position: relative; word-break: break-all; }
.row-ai .bubble { background: #fff; color: #2d3748; }
.row-user .bubble { background: linear-gradient(135deg, #1a3a5c, #2b6cb0); color: #fff; }
.cursor { display: inline-block; width: 4rpx; background: #2b6cb0; animation: blink 0.8s infinite; margin-left: 4rpx; }
.input-bar { display: flex; background: #fff; padding: 20rpx; border-top: 1rpx solid #e2e8f0; align-items: center; }
.input-box { flex: 1; height: 74rpx; background: #f7fafc; border: 1rpx solid #cbd5e0; border-radius: 37rpx; padding: 0 30rpx; font-size: 26rpx; }
.send-btn { width: 140rpx; height: 74rpx; background: #2b6cb0; color: #fff; font-size: 26rpx; line-height: 74rpx; border-radius: 37rpx; margin-left: 20rpx; }
@keyframes blink { 0% { opacity: 1; } 50% { opacity: 0; } 100% { opacity: 1; } }
</style>