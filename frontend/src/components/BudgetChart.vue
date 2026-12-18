<script setup>
import {
  ref,
  computed,
  watch,
  onMounted,
  onBeforeUnmount
} from 'vue'

import * as echarts from 'echarts'

const props = defineProps({
  budget: {
    type: Object,
    required: true
  }
})

const chartRef = ref(null)

let chart = null

let observer = null

const categories = computed(() => [
  {
    name: '景点门票',
    value: Number(props.budget.activity_cost || 0)
  },

  {
    name: '餐饮费用',
    value: Number(props.budget.meal_cost || 0)
  },

  {
    name: '住宿费用',
    value: Number(props.budget.hotel_cost || 0)
  },

  {
    name: '市内交通',
    value: Number(
      props.budget.local_transport_cost || 0
    )
  },

  {
    name: '往返交通',
    value: Number(
      props.budget.intercity_transport_cost || 0
    )
  }
])

function money(value) {
  return Number(value || 0).toFixed(2)
}

function renderChart() {
  if (!chart) return

  chart.setOption({
    color: [
      '#087f73',
      '#e5ae55',
      '#6484cf',
      '#72b9b0',
      '#ac8bd2'
    ],

    tooltip: {
      trigger: 'item',

      formatter: '{b}<br/>¥{c} ({d}%)'
    },

    legend: {
      bottom: 0,

      icon: 'circle'
    },

    series: [
      {
        type: 'pie',

        radius: ['45%', '70%'],

        center: ['50%', '44%'],

        avoidLabelOverlap: true,

        stillShowZeroSum: false,

        label: {
          show: false
        },

        itemStyle: {
          borderRadius: 6,
          borderWidth: 3,
          borderColor: '#fff'
        },

        data: categories.value
      }
    ]
  })
}

onMounted(() => {
  chart = echarts.init(chartRef.value)

  renderChart()

  observer = new ResizeObserver(() => {
    chart?.resize()
  })

  observer.observe(chartRef.value)
})

watch(categories, renderChart, {
  deep: true
})

onBeforeUnmount(() => {
  observer?.disconnect()

  chart?.dispose()

  chart = null
})
</script>

<template>
  <section class="panel">

    <div class="panel-title">
      旅行预算分析
    </div>

    <div class="summary">

      <div class="metric">

        <span>总预算</span>

        <strong>
          ¥{{ money(budget.total_budget) }}
        </strong>

      </div>

      <div class="metric">

        <span>预计花费</span>

        <strong>
          ¥{{ money(budget.estimated_total) }}
        </strong>

      </div>

      <div class="metric">

        <span>
          {{ budget.within_budget ? '剩余预算' : '超出预算' }}
        </span>

        <strong
          :class="budget.within_budget ? 'green' : 'red'"
        >
          ¥{{ money(Math.abs(budget.remaining_budget || 0)) }}
        </strong>

      </div>

    </div>

    <div class="budget-content">

      <div
        ref="chartRef"
        class="chart"
      ></div>

      <div class="cost-list">

        <div
          v-for="item in categories"
          :key="item.name"
          class="cost-item"
        >
          <span>{{ item.name }}</span>

          <strong>¥{{ money(item.value) }}</strong>
        </div>

        <p class="muted">
          费用来源：{{ budget.price_type || '模型估算' }}
        </p>

      </div>

    </div>

  </section>
</template>

<style scoped>
.summary {
  display: grid;

  grid-template-columns: repeat(3, 1fr);

  gap: 14px;
}

.metric {
  padding: 18px;

  background: #f5f8f9;

  border-radius: 12px;
}

.metric span {
  font-size: 13px;
  color: var(--muted);
}

.metric strong {
  display: block;

  margin-top: 10px;

  font-size: 23px;
}

.green {
  color: #087f73;
}

.red {
  color: #e05252;
}

.budget-content {
  display: grid;

  grid-template-columns: 1fr 1fr;

  align-items: center;

  gap: 32px;

  margin-top: 22px;
}

.chart {
  height: 290px;
  width: 100%;
  min-width: 0;
}

.cost-item {
  display: flex;
  justify-content: space-between;

  padding: 14px 0;

  border-bottom: 1px solid var(--border);

  font-size: 14px;
}

.cost-list p {
  margin-top: 18px;
}

@media (max-width: 768px) {
  .summary,
  .budget-content {
    grid-template-columns: 1fr;
  }
}
</style>