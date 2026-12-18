<script setup>

async function handleSaved() {
  await loadPlans(1)
}

import {
  ref,
  shallowRef,
  onMounted
} from 'vue'

import {
  Calendar,
  Location,
  Refresh
} from '@element-plus/icons-vue'

import {
  getPlansApi,
  getPlanDetailApi
} from '../api/planner'

import PlanWorkspace from '../components/PlanWorkspace.vue'

const loading = ref(false)

const detailLoading = ref(false)

const plans = ref([])

const currentPage = ref(1)

const pageSize = 9

const hasNext = ref(false)

const selectedPlan = shallowRef(null)

const dialogVisible = ref(false)

async function loadPlans(page = 1) {
  if (loading.value) return

  loading.value = true

  try {
    const result = await getPlansApi(page, pageSize)

    const items = result.items || []

    if (page > 1 && items.length === 0) {
      hasNext.value = false

      return
    }

    plans.value = items

    currentPage.value = page

    hasNext.value = items.length === pageSize
  } catch {
    // Axios 已经展示错误
  } finally {
    loading.value = false
  }
}

async function showDetail(planId) {
  if (detailLoading.value) return

  detailLoading.value = true

  try {
    selectedPlan.value = await getPlanDetailApi(planId)

    dialogVisible.value = true
  } catch {
    // Axios 已经展示错误
  } finally {
    detailLoading.value = false
  }
}

function formatDate(value) {
  if (!value) return ''

  return new Date(value).toLocaleDateString('zh-CN')
}

onMounted(() => {
  loadPlans()
})
</script>

<template>
  <div class="page">

    <div class="history-header">

      <div class="page-heading">

        <h1>我的行程</h1>

        <p>
          查看已经生成并保存的旅行方案
        </p>

      </div>

      <el-button
        :icon="Refresh"
        :loading="loading"
        @click="loadPlans(1)"
      >
        刷新
      </el-button>

    </div>

    <div
      v-loading="loading"
      class="history-content"
    >

      <el-empty
        v-if="!plans.length && !loading"
        description="还没有保存的旅行方案"
      >
        <router-link to="/planner">

          <el-button type="primary">
            创建第一份行程
          </el-button>

        </router-link>
      </el-empty>

      <div class="plan-grid">

        <article
          v-for="item in plans"
          :key="item.plan_id"
          class="history-card"
        >

          <div class="card-top">

            <el-tag type="success">
              <el-icon><Location /></el-icon>

              {{ item.destination }}
            </el-tag>

            <span class="muted">
              #{{ item.plan_id }}
            </span>

          </div>

          <h3>{{ item.title }}</h3>

          <p class="muted">

            <el-icon><Calendar /></el-icon>

            {{ item.days }}天 · {{ item.travelers }}人
          </p>

          <div class="price">

            <strong>
              ¥{{ item.estimated_total ?? '--' }}
            </strong>

            <span>
              / 预算 ¥{{ item.total_budget ?? '--' }}
            </span>

          </div>

          <div class="card-bottom">

            <span class="muted">
              {{ formatDate(item.created_at) }}
            </span>

            <el-button
              type="primary"
              text
              :disabled="detailLoading"
              @click="showDetail(item.plan_id)"
            >
              查看详情 →
            </el-button>

          </div>

        </article>

      </div>

    </div>

    <div
      v-if="plans.length"
      class="pagination"
    >

      <el-button
        :disabled="currentPage <= 1 || loading"
        @click="loadPlans(currentPage - 1)"
      >
        上一页
      </el-button>

      <span>
        第 {{ currentPage }} 页
      </span>

      <el-button
        :disabled="!hasNext || loading"
        @click="loadPlans(currentPage + 1)"
      >
        下一页
      </el-button>

    </div>

    <el-dialog
      v-model="dialogVisible"
      title="旅行方案详情"
      width="min(1150px, 96vw)"
      destroy-on-close
    >

      <PlanWorkspace
  v-if="selectedPlan?.plan"
  :key="selectedPlan.plan_id"
  :plan-id="selectedPlan.plan_id"
  :plan="selectedPlan.plan"
  @saved="handleSaved"
/>

    </el-dialog>

  </div>
</template>

<style scoped>
.history-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
}

.history-content {
  min-height: 250px;
}

.plan-grid {
  display: grid;

  grid-template-columns:
    repeat(auto-fill, minmax(min(100%, 285px), 1fr));

  gap: 20px;
}

.history-card {
  background: white;

  border: 1px solid var(--border);

  border-radius: 18px;

  padding: 24px;

  transition: transform 0.2s, box-shadow 0.2s;
}

.history-card:hover {
  transform: translateY(-3px);

  box-shadow: 0 10px 25px rgba(26, 70, 80, 0.08);
}

.card-top,
.card-bottom {
  display: flex;

  align-items: center;

  justify-content: space-between;
}

.history-card h3 {
  margin: 22px 0 15px;

  line-height: 1.6;

  font-size: 18px;
}

.price {
  margin: 24px 0;
}

.price strong {
  font-size: 26px;

  color: var(--primary);
}

.price span {
  font-size: 13px;

  color: var(--muted);
}

.card-bottom {
  padding-top: 14px;

  border-top: 1px solid var(--border);
}

.pagination {
  display: flex;

  justify-content: center;

  align-items: center;

  gap: 20px;

  margin-top: 32px;
}
</style>