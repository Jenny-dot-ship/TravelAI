<script setup>
import {
  Loading,
  CircleCheckFilled,
  WarningFilled,
  CircleCloseFilled
} from '@element-plus/icons-vue'

defineProps({
  steps: {
    type: Array,
    default: () => []
  },

  progress: {
    type: String,
    default: ''
  },

  loading: Boolean,

  elapsed: {
    type: Number,
    default: 0
  }
})

function getIcon(status) {
  if (status === 'success') {
    return CircleCheckFilled
  }

  if (status === 'partial') {
    return WarningFilled
  }

  return CircleCloseFilled
}

function getColor(status) {
  if (status === 'success') {
    return '#087f73'
  }

  if (status === 'partial') {
    return '#e6a23c'
  }

  return '#f56c6c'
}

function getStatus(status) {
  const labels = {
    success: '成功',
    partial: '部分完成',
    failed: '未通过'
  }

  return labels[status] || status
}
</script>

<template>
  <section class="panel">

    <div class="workflow-header">

      <div class="panel-title">
        AI 规划过程
      </div>

      <div class="elapsed">
        已耗时 {{ elapsed.toFixed(1) }} 秒
      </div>

    </div>

    <div
      v-if="loading"
      class="current-task"
    >

      <el-icon class="is-loading">
        <Loading />
      </el-icon>

      {{ progress || '正在准备旅行规划' }}

    </div>

    <div
      v-for="item in steps"
      :key="item.step"
      class="workflow-item"
    >

      <el-icon
        :size="20"
        :color="getColor(item.status)"
      >
        <component :is="getIcon(item.status)" />
      </el-icon>

      <div class="step-info">

        <div class="step-name">

          {{ item.step }}. {{ item.node_name }}

          <small
            :style="{ color: getColor(item.status) }"
          >
            {{ getStatus(item.status) }}
          </small>

        </div>

        <div class="step-detail">
          {{ item.detail }}
        </div>

      </div>

      <span class="duration">
        {{ (Number(item.duration_ms || 0) / 1000).toFixed(2) }}s
      </span>

    </div>

  </section>
</template>

<style scoped>
.workflow-header {
  display: flex;
  justify-content: space-between;
  align-items: center;

  margin-bottom: 16px;
}

.panel-title {
  margin: 0;
}

.elapsed {
  font-size: 13px;
  color: var(--muted);
}

.current-task {
  display: flex;
  align-items: center;
  gap: 12px;

  padding: 16px;
  margin-bottom: 16px;

  background: #edf8f5;

  color: var(--primary);

  border-radius: 10px;
}

.workflow-item {
  display: flex;
  align-items: flex-start;

  gap: 14px;

  padding: 15px 0;

  border-bottom: 1px solid #edf1f3;
}

.workflow-item:last-child {
  border: none;
}

.step-info {
  flex: 1;
  min-width: 0;
}

.step-name {
  font-weight: 600;
  font-size: 14px;
}

.step-name small {
  margin-left: 8px;
  font-weight: normal;
}

.step-detail {
  color: var(--muted);

  font-size: 13px;
  line-height: 1.7;

  margin-top: 6px;
}

.duration {
  font-size: 13px;
  color: var(--muted);
  white-space: nowrap;
}
</style>