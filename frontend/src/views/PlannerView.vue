<script setup>
import {
  ref,
  shallowRef,
  onBeforeUnmount
} from 'vue'

import { ElMessage } from 'element-plus'

import {
  Promotion,
  RefreshLeft
} from '@element-plus/icons-vue'

import { streamPlanApi } from '../api/planner'

import WorkflowProgress from '../components/WorkflowProgress.vue'

import PlanWorkspace from '../components/PlanWorkspace.vue'

const message = ref('')

const loading = ref(false)

const steps = ref([])

const progress = ref('')

const result = shallowRef(null)

const errorMessage = ref('')

const elapsed = ref(0)

const requestId = ref('')

let controller = null

let timer = null

let startTime = 0

const examples = [
  {
    title: '成都美食文化游',

    text: '我和女朋友计划2027年5月10日去成都旅游3天2晚，两个人总预算6000元，不包含往返大交通，喜欢美食、摄影和历史文化，旅行节奏轻松，每天上午9点以后出发，希望每天安排两个主要景点。'
  },

  {
    title: '杭州家庭轻松游',

    text: '我和父母计划2027年6月1日去杭州旅行3天，总预算6000元，不包含往返交通费用，父母年龄较大，不能爬山，不能长时间步行，不吃辣，喜欢湖泊和园林，每天上午10点以后出门。'
  },

  {
    title: '深圳海边自由行',

    text: '我一个人计划2027年4月10日去深圳旅游2天1晚，总预算1500元，不包含往返大交通，喜欢海边风景和城市景观，旅行节奏轻松。'
  }
]

function handleEvent(event, data) {
  switch (event) {
    case 'start':
      requestId.value = data.request_id

      progress.value = data.message

      break

    case 'progress':
      progress.value = data.message

      break

    case 'node_completed':
      steps.value.push(data)

      break

    case 'result':
      result.value = data.data

      break

    case 'error':
      errorMessage.value =
        data.message || '旅行规划失败'

      break

    case 'done':
      if (data.total_duration_ms != null) {
        elapsed.value = data.total_duration_ms / 1000
      }

      progress.value = ''

      break
  }
}

function stopTimer() {
  if (timer !== null) {
    clearInterval(timer)

    timer = null
  }
}

async function generate() {
  if (loading.value) return

  const text = message.value.trim()

  if (!text) {
    ElMessage.warning('请输入旅行需求')

    return
  }

  result.value = null

  errorMessage.value = ''

  steps.value = []

  progress.value = '正在连接旅行规划服务'

  requestId.value = ''

  elapsed.value = 0

  loading.value = true

  controller = new AbortController()

  startTime = Date.now()

  timer = setInterval(() => {
    elapsed.value = (Date.now() - startTime) / 1000
  }, 100)

  try {
    await streamPlanApi(
      text,
      handleEvent,
      controller.signal
    )

    if (errorMessage.value) {
      return
    }

    if (!result.value) {
      throw new Error('未收到有效的旅行规划结果')
    }

    if (result.value.status === 'completed') {
      ElMessage.success('旅行方案生成成功')
    }

    if (result.value.status === 'constraints_unmet') {
      ElMessage.warning('部分约束未满足，请调整旅行需求')
    }
  } catch (error) {
    if (error.name === 'AbortError') {
      errorMessage.value =
        '已停止接收规划结果，后端任务可能仍在执行'
    } else {
      errorMessage.value =
        errorMessage.value ||
        error.message ||
        '旅行规划请求失败'
    }
  } finally {
    loading.value = false

    stopTimer()

    controller = null
  }
}

function cancel() {
  controller?.abort()
}

function reset() {
  if (loading.value) return

  message.value = ''

  steps.value = []

  result.value = null

  progress.value = ''

  errorMessage.value = ''

  elapsed.value = 0

  requestId.value = ''
}

onBeforeUnmount(() => {
  controller?.abort()

  stopTimer()
})
</script>

<template>
  <div class="page">

    <div class="page-heading">

      <h1>今天，想去哪里？</h1>

      <p>
        描述你的旅行计划，AI 将结合目的地信息、
        旅行知识库和预算，为你安排每日行程。
      </p>

    </div>

    <section class="panel">

      <div class="panel-title">
        描述你的旅行需求
      </div>

      <el-input
        v-model="message"
        type="textarea"
        :rows="6"
        maxlength="2000"
        show-word-limit
        resize="vertical"
        :disabled="loading"
        placeholder="例如：我和女朋友计划2027年5月10日去成都玩3天，总预算6000元，喜欢美食和摄影……"
      />

      <div class="examples">

        <span class="muted">
          试试这些
        </span>

        <button
          v-for="item in examples"
          :key="item.title"
          :disabled="loading"
          @click="message = item.text"
        >
          {{ item.title }}
        </button>

      </div>

      <div class="actions">

        <el-button
          :icon="RefreshLeft"
          :disabled="loading"
          @click="reset"
        >
          重置
        </el-button>

        <el-button
          v-if="loading"
          type="danger"
          plain
          @click="cancel"
        >
          停止接收
        </el-button>

        <el-button
          type="primary"
          :icon="Promotion"
          size="large"
          :loading="loading"
          @click="generate"
        >
          {{ loading ? 'AI 正在规划' : '开始智能规划' }}
        </el-button>

      </div>

    </section>

    <WorkflowProgress
      v-if="loading || steps.length"
      :steps="steps"
      :progress="progress"
      :loading="loading"
      :elapsed="elapsed"
    />

    <el-alert
      v-if="errorMessage"
      type="error"
      :title="errorMessage"
      :closable="false"
      show-icon
    />

    <template v-if="result">

      <el-alert
        v-if="result.status === 'completed'"
        type="success"
        show-icon
        :closable="false"
        :title="
          `旅行方案生成成功，方案编号 #${result.plan_id}`
        "
      />

      <el-alert
        v-else-if="result.status === 'constraints_unmet'"
        type="warning"
        show-icon
        :closable="false"
        :title="
          `已重新规划${result.retry_count || 0}次，仍有约束未满足。当前为未保存的参考草稿。`
        "
      />

      <section
        v-else-if="result.status === 'need_clarification'"
        class="panel"
      >

        <div class="panel-title">
          请补充旅行信息
        </div>

        <p>{{ result.message }}</p>

        <ol>

          <li
            v-for="(question, i) in result.follow_up_questions || []"
            :key="i"
          >
            {{ question }}
          </li>

        </ol>

        <p class="muted">
          请在上方原始需求中补充信息后重新提交。
        </p>

      </section>

      <el-alert
        v-else
        type="error"
        :closable="false"
        show-icon
        :title="result.message || '旅行方案生成失败'"
      />

      <PlanWorkspace
  v-if="
    result.plan &&
    Object.keys(result.plan).length
  "
  :plan-id="
    result.status === 'completed'
      ? result.plan_id
      : null
  "
  :plan="result.plan"
  :warnings="result.warnings || []"
/>

    </template>

    <div
      v-if="requestId"
      class="request-id"
    >
      请求编号：{{ requestId }}
    </div>

  </div>
</template>

<style scoped>
.examples {
  display: flex;
  align-items: center;

  flex-wrap: wrap;

  gap: 10px;

  margin-top: 18px;
}

.examples button {
  background: #f3f7f7;

  color: #44666a;

  border: 1px solid #e4eded;

  padding: 8px 14px;

  border-radius: 25px;

  cursor: pointer;
}

.examples button:hover {
  background: #e0f3ee;
  color: var(--primary);
}

.examples button:disabled {
  cursor: not-allowed;
  opacity: 0.6;
}

.actions {
  display: flex;

  align-items: center;

  justify-content: flex-end;

  flex-wrap: wrap;

  gap: 10px;

  margin-top: 24px;
}

.actions .el-button {
  margin-left: 0;
}

.request-id {
  margin: 22px 0;

  font-size: 12px;

  color: #8c9ca5;

  text-align: center;

  overflow-wrap: anywhere;
}

li {
  margin-bottom: 12px;
}
</style>