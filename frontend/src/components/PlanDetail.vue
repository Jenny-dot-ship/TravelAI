<script setup>
import {
  computed,
  ref,
  watch
} from 'vue'

import TravelMap from './TravelMap.vue'

import {
  Location,
  Clock,
  Calendar,
  User
} from '@element-plus/icons-vue'

import BudgetChart from './BudgetChart.vue'

const props = defineProps({
  plan: {
    type: Object,
    required: true
  },

  warnings: {
    type: Array,
    default: () => []
  }
})

const activeDay = ref('0')

const mapRef = ref(null)

const selectedActivity = ref(-1)

const currentDay = computed(() => {
  return props.plan.daily_plans?.[
    Number(activeDay.value)
  ] || null
})

watch(activeDay, () => {
  selectedActivity.value = -1
})

watch(
  () => props.plan,

  () => {
    activeDay.value = '0'

    selectedActivity.value = -1
  }
)

function selectActivity(index) {
  selectedActivity.value = index
}

function locateActivity(index) {
  selectedActivity.value = index

  mapRef.value?.focusActivity(index, false)

  mapRef.value?.$el?.scrollIntoView({
    behavior: 'smooth',

    block: 'center'
  })
}

const allWarnings = computed(() => {
  return [
    ...new Set([
      ...(props.plan.warnings || []),
      ...props.warnings
    ])
  ]
})

function displayText(value) {
  if (!value) return '暂无推荐'

  if (typeof value === 'string') {
    return value
  }

  if (Array.isArray(value)) {
    return value.map(displayText).join('、')
  }

  return (
    value.name ||
    value.description ||
    value.suggestion ||
    JSON.stringify(value)
  )
}
</script>

<template>
  <div>

    <section class="plan-header">

      <div class="label">
        YOUR TRAVEL PLAN
      </div>

      <h2>{{ plan.title }}</h2>

      <div class="plan-meta">

        <span>
          <el-icon><Location /></el-icon>

          {{ plan.destination }}
        </span>

        <span>
          <el-icon><Calendar /></el-icon>

          {{ plan.start_date }} 至 {{ plan.end_date }}
        </span>

        <span>
          <el-icon><Clock /></el-icon>

          {{ plan.days }}天
        </span>

        <span>
          <el-icon><User /></el-icon>

          {{ plan.travelers }}人
        </span>

      </div>

      <p v-if="plan.overview">
        {{ plan.overview }}
      </p>

    </section>

    <el-alert
      v-for="(warning, index) in allWarnings"
      :key="index"
      type="warning"
      :closable="false"
      show-icon
      :title="displayText(warning)"
    />

    <BudgetChart
      v-if="plan.budget_summary"
      :budget="plan.budget_summary"
    />

    <section class="panel">


      <div class="panel-title">
  每日行程安排
</div>

<TravelMap
  v-if="currentDay"
  ref="mapRef"
  :day="currentDay"
  @select="selectActivity"
/>

<el-tabs
  v-model="activeDay"
  type="border-card"
>

        <el-tab-pane
      v-for="(day, dayIndex) in plan.daily_plans || []"
      :key="day.day"
      :name="String(dayIndex)"
      :label="`第${day.day}天`"
    >

          <div class="day-heading">

            <div>

              <h3>
                {{ day.theme }}
              </h3>

              <span class="muted">
                {{ day.date }}
              </span>

            </div>

            <el-tag
              v-if="day.daily_estimated_cost != null"
              type="success"
              size="large"
            >
              预计 ¥{{ day.daily_estimated_cost }}
            </el-tag>

          </div>

          <el-timeline>

            <el-timeline-item
              v-for="(activity, index) in day.activities || []"
              :key="index"
              color="#087f73"
              size="large"
              placement="top"
              :timestamp="
                `${activity.start_time} - ${activity.end_time}`
              "
            >

              <div
  class="activity"
  :class="{
    'activity-selected':
      selectedActivity === index &&
      Number(activeDay) === dayIndex
  }"
>

                <div class="activity-title">

                  <strong>
                      {{ index + 1 }}. {{ activity.name }}
                    </strong>

                  <el-tag
                    v-if="activity.estimated_cost != null"
                    type="info"
                    effect="plain"
                  >
                    ¥{{ activity.estimated_cost }}
                  </el-tag>

                </div>

                <p v-if="activity.address">
                  <el-icon><Location /></el-icon>

                  {{ activity.address }}
                </p>

                <p v-if="activity.description">
                  {{ activity.description }}
                </p>

                <p v-if="activity.transport">
                  交通建议：{{ displayText(activity.transport) }}
                </p>

                <p v-if="activity.rating">
                  景点评分：{{ activity.rating }}
                </p>

                <el-button
  v-if="
    activity.location ||
    (
      activity.longitude != null &&
      activity.latitude != null
    )
  "
  type="primary"
  text
  :icon="Location"
  @click="locateActivity(index)"
>
  在地图中查看
</el-button>

              </div>

            </el-timeline-item>

          </el-timeline>

          <div class="day-extra">

            <div>

              <strong>餐饮建议</strong>

              <p>
                {{ displayText(day.meal_suggestion) }}
              </p>

            </div>

            <div v-if="day.hotel_suggestion">

              <strong>住宿建议</strong>

              <p>
                {{ displayText(day.hotel_suggestion) }}
              </p>

            </div>

          </div>

          <el-alert
            v-for="(item, i) in day.route_warnings || []"
            :key="i"
            type="warning"
            :title="displayText(item)"
            :closable="false"
          />

        </el-tab-pane>

      </el-tabs>

    </section>

    <section
      v-if="plan.recommended_restaurants?.length"
      class="panel"
    >

      <div class="panel-title">
        当地美食推荐
      </div>

      <div class="recommendations">

        <div
          v-for="(item, i) in plan.recommended_restaurants"
          :key="i"
          class="recommendation"
        >
          <strong>{{ displayText(item) }}</strong>

          <p v-if="item.address">
            {{ item.address }}
          </p>

          <el-tag v-if="item.rating" type="warning">
            评分 {{ item.rating }}
          </el-tag>

        </div>

      </div>

    </section>

    <section
      v-if="plan.recommended_hotels?.length"
      class="panel"
    >

      <div class="panel-title">
        住宿推荐
      </div>

      <div class="recommendations">

        <div
          v-for="(item, i) in plan.recommended_hotels"
          :key="i"
          class="recommendation"
        >

          <strong>{{ displayText(item) }}</strong>

          <p v-if="item.address">
            {{ item.address }}
          </p>

          <el-tag v-if="item.rating" type="warning">
            评分 {{ item.rating }}
          </el-tag>

        </div>

      </div>

    </section>

    <section
      v-if="plan.tips?.length"
      class="panel"
    >
      <div class="panel-title">
        旅行小贴士
      </div>

      <ul>
        <li
          v-for="(tip, i) in (
            Array.isArray(plan.tips)
              ? plan.tips
              : [plan.tips]
          )"
          :key="i"
        >
          {{ displayText(tip) }}
        </li>
      </ul>

    </section>

  </div>
</template>

<style scoped>
.plan-header {
  background:
    linear-gradient(115deg, #075d57, #168979);

  color: white;

  border-radius: 18px;

  padding: 32px;

  margin-bottom: 22px;
}

.label {
  font-size: 11px;
  letter-spacing: 3px;
  color: #bce9df;
}

.plan-header h2 {
  font-size: 28px;
  margin: 15px 0;
}

.plan-header p {
  margin: 20px 0 0;
  line-height: 1.9;
  color: #daf3ec;
}

.plan-meta {
  display: flex;
  flex-wrap: wrap;

  gap: 20px;

  font-size: 14px;
}

.plan-meta span {
  display: flex;
  gap: 6px;
  align-items: center;
}

.day-heading {
  display: flex;
  justify-content: space-between;

  align-items: center;

  margin: 12px 0 28px;
}

.day-heading h3 {
  margin-bottom: 8px;
}

.activity {
  padding: 18px;

  background: #f7f9fa;

  border-radius: 12px;
}

.activity-title {
  display: flex;
  justify-content: space-between;
  align-items: center;

  gap: 12px;

  font-size: 17px;
}

.activity {
  border: 2px solid transparent;

  transition:
    border-color 0.2s,
    background 0.2s;
}

.activity-selected {
  border-color: #087f73;

  background: #edf9f6;
}

.activity p,
.day-extra p,
.recommendation p {
  line-height: 1.8;
  font-size: 14px;
  color: var(--muted);
  margin: 10px 0 0;
}

.day-extra {
  display: grid;

  grid-template-columns: 1fr 1fr;

  gap: 16px;

  margin: 20px 0;
}

.day-extra > div {
  background: #f0f8f6;

  padding: 18px;

  border-radius: 12px;
}

.recommendations {
  display: grid;

  grid-template-columns:
    repeat(auto-fit, minmax(200px, 1fr));

  gap: 15px;
}

.recommendation {
  border: 1px solid var(--border);

  border-radius: 12px;

  padding: 18px;
}

.recommendation .el-tag {
  margin-top: 12px;
}

li {
  line-height: 2;
  color: var(--muted);
}

@media (max-width: 768px) {
  .day-extra {
    grid-template-columns: 1fr;
  }

  .plan-header {
    padding: 22px;
  }

  .plan-header h2 {
    font-size: 23px;
  }
}
</style>