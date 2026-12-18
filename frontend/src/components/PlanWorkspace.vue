<script setup>
import {
  shallowRef,
  ref,
  watch
} from 'vue'

import PlanDetail from './PlanDetail.vue'

import PlanEditor from './PlanEditor.vue'

const props = defineProps({
  planId: {
    type: Number,
    default: null
  },

  plan: {
    type: Object,
    required: true
  },

  warnings: {
    type: Array,
    default: () => []
  }
})

const emit = defineEmits(['saved'])

const previewPlan = shallowRef(props.plan)

const modified = ref(false)

watch(
  () => props.plan,

  newPlan => {
    previewPlan.value = newPlan

    modified.value = false
  }
)

function handlePreview(plan) {
  previewPlan.value = plan

  modified.value =
    JSON.stringify(plan) !==
    JSON.stringify(props.plan)
}

function handleSaved(planId) {
  emit('saved', planId)
}
</script>

<template>
  <div>

    <PlanEditor
      v-if="planId && plan.constraint_check"
      :key="planId"
      :plan-id="planId"
      :original-plan="plan"
      @preview="handlePreview"
      @saved="handleSaved"
    />

    <el-alert
      v-else-if="planId && !plan.constraint_check"
      type="info"
      title="该历史方案缺少新版约束检查数据，可以查看行程，暂不支持多轮修改。"
      :closable="false"
      show-icon
    />

    <div class="preview-header">

      <strong>
        {{ modified ? '修改后的旅行方案' : '原始旅行方案' }}
      </strong>

      <el-tag
        :type="modified ? 'warning' : 'success'"
      >
        {{ modified ? '修改预览' : '原始版本' }}
      </el-tag>

    </div>

    <PlanDetail
      :plan="previewPlan"
      :warnings="modified ? [] : warnings"
    />

  </div>
</template>

<style scoped>
.preview-header {
  display: flex;

  justify-content: space-between;

  align-items: center;

  padding: 12px 0;

  margin-bottom: 12px;

  font-size: 17px;
}
</style>