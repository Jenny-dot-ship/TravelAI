<script setup>
import { computed } from 'vue'

const props = defineProps({
  original: {
    type: Object,
    required: true
  },

  current: {
    type: Object,
    required: true
  }
})

function countActivities(plan) {
  return (plan.daily_plans || []).reduce(
    (total, day) => {
      return total + (day.activities?.length || 0)
    },

    0
  )
}

function getActivities(day) {
  return (day?.activities || [])
    .map(item => {
      return (
        `${item.start_time || '--'} ` +
        `${item.name || '未命名景点'}`
      )
    })
    .join('、') || '无'
}

function money(value) {
  if (value == null) return '--'

  return `¥${Number(value).toFixed(2)}`
}

const rows = computed(() => {
  const before = props.original

  const after = props.current

  const oldBudget = before.budget_summary || {}

  const newBudget = after.budget_summary || {}

  const data = [
    {
      label: '旅行天数',

      before: before.days,

      after: after.days
    },

    {
      label: '总预算',

      before: money(oldBudget.total_budget),

      after: money(newBudget.total_budget)
    },

    {
      label: '预计费用',

      before: money(oldBudget.estimated_total),

      after: money(newBudget.estimated_total)
    },

    {
      label: '剩余预算',

      before: money(oldBudget.remaining_budget),

      after: money(newBudget.remaining_budget)
    },

    {
      label: '景点总数',

      before: countActivities(before),

      after: countActivities(after)
    },

    {
      label: '门票费用',

      before: money(oldBudget.activity_cost),

      after: money(newBudget.activity_cost)
    },

    {
      label: '住宿费用',

      before: money(oldBudget.hotel_cost),

      after: money(newBudget.hotel_cost)
    },

    {
      label: '市内交通',

      before: money(oldBudget.local_transport_cost),

      after: money(newBudget.local_transport_cost)
    }
  ]

  const days = Math.max(
    before.daily_plans?.length || 0,

    after.daily_plans?.length || 0
  )

  for (let index = 0; index < days; index++) {
    data.push({
      label: `第${index + 1}天行程`,

      before: getActivities(
        before.daily_plans?.[index]
      ),

      after: getActivities(
        after.daily_plans?.[index]
      )
    })
  }

  return data.map(item => ({
    ...item,

    changed: item.before !== item.after
  }))
})

const changedCount = computed(() => {
  return rows.value.filter(
    item => item.changed
  ).length
})
</script>

<template>
  <div class="compare">

    <div class="compare-header">

      <strong>修改前后对比</strong>

      <el-tag
        :type="changedCount ? 'success' : 'info'"
      >
        {{ changedCount }}项展示内容发生变化
      </el-tag>

    </div>

    <el-table
      :data="rows"
      border
      stripe
      style="width: 100%"
    >

      <el-table-column
        prop="label"
        label="对比项目"
        width="130"
      />

      <el-table-column
        prop="before"
        label="原始方案"
        min-width="150"
      />

      <el-table-column
        label="当前方案"
        min-width="150"
      >

        <template #default="{ row }">

          <span
            :class="{ changed: row.changed }"
          >
            {{ row.after }}
          </span>

        </template>

      </el-table-column>

    </el-table>

  </div>
</template>

<style scoped>
.compare {
  margin-top: 25px;
}

.compare-header {
  display: flex;

  justify-content: space-between;

  align-items: center;

  flex-wrap: wrap;

  gap: 10px;

  margin-bottom: 16px;
}

.changed {
  color: #087f73;

  font-weight: bold;

  background: #eaf7f3;

  padding: 4px 7px;

  border-radius: 5px;
}
</style>