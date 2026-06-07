<template>
  <view class="container">
    <!-- 研判中的骨架屏等待态 -->
    <view class="loading-state" v-if="status === 'analyzing'">
      <view class="spinner"></view>
      <text class="loading-text">AI 专家正在多维度研判事故责任与赔偿标准...</text>
      <text class="tip-text">DeepSeek 正在解析材料，大约需要 10-15 秒</text>
    </view>

    <!-- AI 报告正式渲染 -->
    <view v-else-if="status === 'completed' && report">
      <!-- 责任图表 -->
      <view class="card">
        <view class="card-title">⚖️ 交通事故责任判定</view>
        <view class="ratio-bar">
          <view class="ratio-left" :style="{ width: report.liability_ratio_self + '%' }">
            我方 {{ report.liability_ratio_self }}%
          </view>
          <view class="ratio-right" :style="{ width: report.liability_ratio_other + '%' }">
            对方 {{ report.liability_ratio_other }}%
          </view>
        </view>
        <view class="law-basis" v-for="(basis, idx) in report.law_bases" :key="idx">
          📖 {{ basis }}
        </view>
      </view>

      <!-- 赔付明细表格 -->
      <view class="card">
        <view class="card-title">💰 纠纷赔偿损失预估测算</view>
        <view class="table">
          <view class="tr th">
            <text class="td-1">赔偿项目</text>
            <text class="td-2">法律计费公式与标准依据</text>
            <text class="td-3">估算金额</text>
          </view>
          <view class="tr" v-for="(item, idx) in report.compensations" :key="idx">
            <text class="td-1 font-bold">{{ item.name }}</text>
            <text class="td-2">{{ item.standard }}</text>
            <text class="td-3 text-red">¥{{ item.amount }}</text>
          </view>
        </view>
        <view class="total-bar">
          <text>预估损失总合计：</text>
          <text class="total-price">¥{{ report.total_amount }}</text>
        </view>
      </view>

      <!-- 理赔维权步骤 -->
      <view class="card">
        <view class="card-title">📋 专家应对维权指南</view>
        <view class="advice-item" v-for="item in report.action_advices" :key="item.step">
          <view class="advice-num">{{ item.step }}</view>
          <view class="advice-content">{{ item.content }}</view>
        </view>
      </view>
    </view>
  </view>
</template>

<script>
// 🔥 引入你们项目自带的鉴权请求
import http from '@/common/request/request.js'

export default {
  data() {
    return {
      caseId: null,
      status: 'analyzing',
      report: null,
      timer: null
    };
  },
  onLoad(options) {
    this.caseId = options.id;
    this.startPolling();
  },
  onUnload() {
    this.stopPolling();
  },
  methods: {
    startPolling() {
      this.getReport();
      this.timer = setInterval(() => {
        this.getReport();
      }, 3000);
    },
    stopPolling() {
      if (this.timer) {
        clearInterval(this.timer);
        this.timer = null;
      }
    },
    // ✅ 改成你们项目自带的 http 请求（自动带Token，不会403）
    async getReport() {
      try {
        const res = await http.get(`/v1/traffic/accident/case/status/${this.caseId}`);
        const data = res.data;
        this.status = data.status;

        if (this.status === 'completed') {
          this.report = data.ai_report;
          this.stopPolling();
        } else if (this.status === 'failed') {
          this.stopPolling();
          uni.showModal({
            title: 'AI分析失败',
            content: data.error_msg || '系统繁忙，请联系客服处理',
            showCancel: false
          });
        }
      } catch (err) {
        console.log('获取报告失败', err);
      }
    }
  }
};
</script>

<style scoped>
.container { padding: 30rpx; background: #f7f9fb; min-height: 100vh; }
.loading-state { display: flex; flex-direction: column; align-items: center; justify-content: center; height: 80vh; }
.spinner { width: 80rpx; height: 80rpx; border: 6rpx solid #edf2f7; border-top-color: #2b6cb0; border-radius: 50%; animation: spin 1s infinite linear; }
.loading-text { font-size: 28rpx; color: #2d3748; margin-top: 30rpx; font-weight: bold; text-align: center; }
.tip-text { font-size: 24rpx; color: #718096; margin-top: 15rpx; }
.card { background: #fff; padding: 30rpx; border-radius: 16rpx; margin-bottom: 25rpx; box-shadow: 0 4rpx 12rpx rgba(0,0,0,0.02); }
.card-title { font-size: 30rpx; font-weight: bold; color: #1a3a5c; margin-bottom: 25rpx; border-left: 6rpx solid #2b6cb0; padding-left: 15rpx; }
.ratio-bar { display: flex; height: 60rpx; border-radius: 30rpx; overflow: hidden; margin-bottom: 20rpx; }
.ratio-left { background: #e53e3e; color: #fff; text-align: center; line-height: 60rpx; font-size: 24rpx; font-weight: bold; }
.ratio-right { background: #2b6cb0; color: #fff; text-align: center; line-height: 60rpx; font-size: 24rpx; font-weight: bold; }
.law-basis { font-size: 24rpx; color: #4a5568; margin-top: 10rpx; line-height: 1.5; }
.table { display: flex; flex-direction: column; border: 1rpx solid #edf2f7; border-radius: 12rpx; overflow: hidden; }
.tr { display: flex; border-bottom: 1rpx solid #edf2f7; padding: 15rpx; font-size: 22rpx; background: #fff; }
.tr.th { background: #f7fafc; font-weight: bold; color: #4a5568; }
.td-1 { width: 160rpx; }
.td-2 { flex: 1; padding: 0 10rpx; color: #718096; }
.td-3 { width: 120rpx; text-align: right; }
.font-bold { font-weight: bold; color: #2d3748; }
.text-red { color: #e53e3e; font-weight: bold; }
.total-bar { display: flex; justify-content: flex-end; align-items: center; margin-top: 25rpx; font-size: 26rpx; font-weight: bold; }
.total-price { color: #e53e3e; font-size: 34rpx; margin-left: 10rpx; }
.advice-item { display: flex; margin-bottom: 20rpx; }
.advice-num { width: 40rpx; height: 40rpx; background: #edf2f7; color: #2b6cb0; border-radius: 50%; text-align: center; line-height: 40rpx; font-weight: bold; font-size: 24rpx; margin-right: 15rpx; flex-shrink: 0; }
.advice-content { font-size: 24rpx; color: #4a5568; line-height: 1.5; }
@keyframes spin { 100% { transform: rotate(360deg); } }
</style>