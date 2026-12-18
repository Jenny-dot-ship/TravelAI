<script setup>
import {
  ref,
  computed,
  nextTick,
  onBeforeUnmount
} from 'vue'

import {
  ElMessage,
  ElMessageBox
} from 'element-plus'

import {
  ChatDotRound,
  Promotion,
  DocumentChecked,
  Refresh
} from '@element-plus/icons-vue'

import {
  createSessionApi,
  getSessionsApi,
  getSessionDetailApi,
  chatSessionApi,
  saveSessionApi
} from '../api/session'

import PlanCompare from './PlanCompare.vue'

const props = defineProps({
  planId: {
    type: Number,
    required: true
  },

  originalPlan: {
    type: Object,
    required: true
  }
})

const emit = defineEmits([
  'preview',
  'saved'
])

const session = ref(null)

const sessions = ref([])

const selectedThread = ref('')

const messages = ref([])

const input = ref('')

const busy = ref(false)

const chatContainer = ref(null)

const savedPlanId = ref(null)

const currentPlan = ref(props.originalPlan)

let active = true

onBeforeUnmount(() => {
  active = false
})

const quickCommands = [
  '把总预算调整为4500元',

  '删除第一天的第二个景点',

  '把第二天的出发时间调整为上午10点',

  '查看当前旅行方案'
]

const canSave = computed(() => {
  if (!session.value?.thread_id) {
    return false
  }

  if (busy.value || savedPlanId.value != null) {
    return false
  }

  if (!currentPlan.value?.daily_plans?.length) {
    return false
  }

  const validation = session.value.validation_result

  if (
    validation?.passed === false ||
    validation?.is_valid === false ||
    validation?.valid === false ||
    currentPlan.value?.constraint_check?.passed === false ||
    currentPlan.value?.budget_summary?.within_budget === false
  ) {
    return false
  }

  if (
    [
      'failed',
      'constraints_unmet',
      'need_clarification'
    ].includes(session.value.status)
  ) {
    return false
  }

  return (
    JSON.stringify(currentPlan.value) !==
    JSON.stringify(props.originalPlan)
  )
})

function addMessage(role, content) {
  messages.value.push({
    role,
    content
  })

  scrollToBottom()
}

async function scrollToBottom() {
  await nextTick()

  if (chatContainer.value) {
    chatContainer.value.scrollTop =
      chatContainer.value.scrollHeight
  }
}

function normalizeMessages(data) {
  return (data.messages || [])
    .map(item => ({
      role:
        item.role === 'user' ||
        item.type === 'human'
          ? 'user'
          : 'assistant',

      content:
        typeof item.content === 'string'
          ? item.content
          : item.message || item.text || ''
    }))
    .filter(item => item.content)
}

function applySession(data, restore = false) {
  session.value = data

  selectedThread.value = data.thread_id

  savedPlanId.value = null

  if (data.plan?.daily_plans) {
    currentPlan.value = data.plan

    emit('preview', data.plan)
  }

  if (restore) {
    messages.value = normalizeMessages(data)

    if (
      data.answer &&
      messages.value.at(-1)?.content !== data.answer
    ) {
      addMessage('assistant', data.answer)
    }

    if (!messages.value.length) {
      addMessage(
        'assistant',

        '已进入旅行修改会话，可以告诉我需要调整的内容。'
      )
    }

    scrollToBottom()
  }
}

async function createSession() {
  if (busy.value) return

  busy.value = true

  try {
    const data = await createSessionApi(
      props.planId
    )

    if (!active) return

    applySession(data, true)

    ElMessage.success('修改会话创建成功')
  } catch {
    // 错误由 Axios 统一处理
  } finally {
    busy.value = false
  }
}

async function loadSessions() {
  if (busy.value) return

  busy.value = true

  try {
    const data = await getSessionsApi()

    if (!active) return

    sessions.value = (data.items || []).filter(
      item =>
        Number(item.original_plan_id) ===
        Number(props.planId)
    )

    if (!sessions.value.length) {
      ElMessage.info('该方案暂无历史修改会话')
    }
  } catch {
    // 错误由 Axios 统一处理
  } finally {
    busy.value = false
  }
}

async function restoreSession(threadId) {
  if (!threadId || busy.value) return

  busy.value = true

  try {
    const data = await getSessionDetailApi(
      threadId
    )

    if (!active) return

    if (
      Number(data.original_plan_id) !==
      Number(props.planId)
    ) {
      throw new Error('当前会话不属于此旅行方案')
    }

    applySession(data, true)

    ElMessage.success('历史会话已恢复')
  } catch (error) {
    selectedThread.value =
      session.value?.thread_id || ''

    if (!error.response) {
      ElMessage.error(error.message)
    }
  } finally {
    busy.value = false
  }
}

async function sendMessage() {
  if (busy.value) return

  const text = input.value.trim()

  if (!text) {
    ElMessage.warning('请输入修改需求')

    return
  }

  if (!session.value?.thread_id) {
    ElMessage.warning('请先创建修改会话')

    return
  }

  busy.value = true

  addMessage('user', text)

  input.value = ''

  try {
    const data = await chatSessionApi(
      session.value.thread_id,

      text
    )

    if (!active) return

    applySession(data)

    addMessage(
      'assistant',

      data.answer || '已处理本次修改请求'
    )
  } catch {
    if (active) {
      addMessage(
        'assistant',

        '本次请求未能确认完成，请恢复当前会话检查结果后再操作。'
      )

      input.value = text
    }
  } finally {
    busy.value = false
  }
}

async function savePlan() {
  if (!canSave.value) return

  try {
    await ElMessageBox.confirm(
      '将当前修改结果保存为新的旅行方案，原始方案继续保留。',

      '确认保存',

      {
        confirmButtonText: '保存新方案',

        cancelButtonText: '取消',

        type: 'info'
      }
    )
  } catch {
    return
  }

  if (!canSave.value) return

  busy.value = true

  try {
    const result = await saveSessionApi(
      session.value.thread_id
    )

    if (!active) return

    if (result.new_plan_id == null) {
      ElMessage.warning(
        '未收到新方案编号，请先检查历史行程'
      )

      return
    }

    savedPlanId.value = result.new_plan_id

    ElMessage.success(
      `新旅行方案已保存，编号 #${result.new_plan_id}`
    )

    emit('saved', result.new_plan_id)
  } catch {
    // 保留当前编辑会话
  } finally {
    busy.value = false
  }
}

function previewOriginal() {
  emit('preview', props.originalPlan)
}

function previewCurrent() {
  emit('preview', currentPlan.value)
}

function formatChange(item) {
  if (typeof item === 'string') {
    return item
  }

  return (
    item.description ||
    item.message ||
    item.detail ||
    JSON.stringify(item)
  )
}
</script>

<template>
  <section class="panel editor">

    <div class="editor-header">

      <div>

        <h2>
          <el-icon><ChatDotRound /></el-icon>

          AI 行程修改助手
        </h2>

        <p>
          通过自然语言修改当前旅行方案
        </p>

      </div>

      <el-tag type="info">
        原始方案 #{{ planId }}
      </el-tag>

    </div>

    <div class="session-actions">

      <el-button
        type="primary"
        :disabled="busy"
        @click="createSession"
      >
        {{ session ? '新建修改会话' : '开始修改行程' }}
      </el-button>

      <el-button
        :icon="Refresh"
        :disabled="busy"
        @click="loadSessions"
      >
        查询历史会话
      </el-button>

      <el-select
        v-if="sessions.length"
        v-model="selectedThread"
        placeholder="恢复历史会话"
        style="width: 250px"
        :disabled="busy"
        @change="restoreSession"
      >

        <el-option
          v-for="item in sessions"
          :key="item.thread_id"
          :value="item.thread_id"
          :label="
            `会话 ${item.thread_id.slice(0, 8)}
            · ${item.turn_count || 0}轮`
          "
        />

      </el-select>

    </div>

    <template v-if="session">

      <div class="session-meta">

        <span>
          会话编号：{{ session.thread_id }}
        </span>

        <span>
          对话轮次：{{ session.turn_count }}
        </span>

        <span>
          当前版本：{{ session.version }}
        </span>

      </div>

      <div
        ref="chatContainer"
        class="chat-container"
      >

        <div
          v-for="(item, index) in messages"
          :key="index"
          class="chat-row"
          :class="item.role"
        >

          <div class="bubble">

            <div class="role">

              {{
                item.role === 'user'
                  ? '我'
                  : 'TravelAI'
              }}

            </div>

            <div class="message-text">
              {{ item.content }}
            </div>

          </div>

        </div>

        <div
          v-if="busy"
          class="thinking"
        >
          AI 正在处理，请稍候……
        </div>

      </div>

      <div class="quick-commands">

        <button
          v-for="item in quickCommands"
          :key="item"
          :disabled="busy"
          @click="input = item"
        >
          {{ item }}
        </button>

      </div>

      <el-input
        v-model="input"
        type="textarea"
        :rows="3"
        maxlength="1000"
        show-word-limit
        :disabled="busy"
        placeholder="例如：把第二天的出发时间调整为上午10点"
        @keydown.ctrl.enter.prevent="sendMessage"
      />

      <div class="send-actions">

        <span class="muted">
          Ctrl + Enter 快速发送
        </span>

        <el-button
          type="primary"
          :icon="Promotion"
          :loading="busy"
          @click="sendMessage"
        >
          发送修改指令
        </el-button>

      </div>

      <div
        v-if="session.changes?.length"
        class="changes"
      >

        <strong>本次修改记录</strong>

        <ul>

          <li
            v-for="(item, index) in session.changes"
            :key="index"
          >
            {{ formatChange(item) }}
          </li>

        </ul>

      </div>

      <el-alert
        v-if="
          session.status === 'constraints_unmet' ||
          currentPlan.budget_summary?.within_budget === false ||
          session.validation_result?.passed === false ||
          session.validation_result?.is_valid === false ||
          session.validation_result?.valid === false
        "
        type="warning"
        title="当前方案仍有约束未满足，请继续调整后再保存。"
        show-icon
        :closable="false"
      />

      <PlanCompare
        :original="originalPlan"
        :current="currentPlan"
      />

      <div class="preview-actions">

        <el-button
          :disabled="busy"
          @click="previewOriginal"
        >
          预览原始方案
        </el-button>

        <el-button
          :disabled="busy"
          @click="previewCurrent"
        >
          预览修改方案
        </el-button>

        <el-button
          type="primary"
          :icon="DocumentChecked"
          :disabled="!canSave"
          @click="savePlan"
        >
          保存为新方案
        </el-button>

      </div>

      <el-alert
        v-if="savedPlanId != null"
        type="success"
        show-icon
        :closable="false"
        :title="
          `已保存为新方案 #${savedPlanId}，可在我的行程中查看`
        "
      />

    </template>

  </section>
</template>

<style scoped>
.editor {
  border: 1px solid #dbece8;
}

.editor-header {
  display: flex;

  justify-content: space-between;

  align-items: flex-start;

  gap: 12px;

  flex-wrap: wrap;
}

.editor-header h2 {
  font-size: 21px;

  margin-bottom: 10px;

  color: #087f73;
}

.editor-header p {
  font-size: 14px;

  color: #71818c;
}

.session-actions,
.preview-actions {
  display: flex;

  align-items: center;

  flex-wrap: wrap;

  gap: 12px;

  margin: 18px 0;
}

.session-actions .el-button,
.preview-actions .el-button {
  margin-left: 0;
}

.session-meta {
  display: flex;

  flex-wrap: wrap;

  gap: 20px;

  font-size: 12px;

  color: #71818c;

  padding: 15px;

  margin-bottom: 15px;

  background: #f5f8f9;

  border-radius: 10px;

  overflow-wrap: anywhere;
}

.chat-container {
  min-height: 180px;

  max-height: 400px;

  overflow-y: auto;

  background: #f6f9fa;

  border-radius: 14px;

  padding: 20px;
}

.chat-row {
  display: flex;

  margin-bottom: 18px;
}

.chat-row.user {
  justify-content: flex-end;
}

.chat-row.assistant {
  justify-content: flex-start;
}

.bubble {
  max-width: 85%;

  padding: 14px 18px;

  border-radius: 15px;

  font-size: 14px;

  line-height: 1.8;

  overflow-wrap: anywhere;
}

.user .bubble {
  background: #087f73;

  color: white;

  border-bottom-right-radius: 4px;
}

.assistant .bubble {
  background: white;

  color: #243b43;

  border: 1px solid #e5eeee;

  border-bottom-left-radius: 4px;
}

.role {
  margin-bottom: 5px;

  font-size: 12px;

  font-weight: bold;

  opacity: 0.8;
}

.message-text {
  white-space: pre-wrap;
}

.thinking {
  color: #087f73;

  font-size: 14px;
}

.quick-commands {
  display: flex;

  flex-wrap: wrap;

  gap: 10px;

  margin: 18px 0;
}

.quick-commands button {
  background: #eff8f6;

  color: #087f73;

  padding: 9px 15px;

  border-radius: 20px;

  border: 1px solid #dfefeb;

  cursor: pointer;
}

.send-actions {
  display: flex;

  align-items: center;

  justify-content: space-between;

  margin-top: 15px;

  gap: 15px;

  flex-wrap: wrap;
}

.changes {
  margin: 20px 0;

  padding: 18px;

  background: #edf8f4;

  border-radius: 12px;

  color: #17675a;
}

.changes li {
  font-size: 14px;

  line-height: 2;
}
</style>