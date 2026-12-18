<script setup>
import { reactive, ref } from 'vue'

import { useRouter } from 'vue-router'

import { ElMessage } from 'element-plus'

import {
  User,
  Lock,
  Position
} from '@element-plus/icons-vue'

import { useAuthStore } from '../stores/auth'

import { registerApi } from '../api/auth'

const router = useRouter()

const authStore = useAuthStore()

const mode = ref('login')

const loading = ref(false)

const form = reactive({
  username: '',
  password: '',
  confirmPassword: ''
})

async function submit() {
  if (loading.value) return

  const username = form.username.trim()

  if (!username || !form.password) {
    ElMessage.warning('请输入用户名和密码')

    return
  }

  if (mode.value === 'register') {
    if (!/^[a-zA-Z0-9_]{3,50}$/.test(username)) {
      ElMessage.warning(
        '用户名应为3至50位字母、数字或下划线'
      )

      return
    }

    if (
      form.password.length < 10 ||
      form.password.length > 128
    ) {
      ElMessage.warning('密码长度应为10至128位')

      return
    }

    if (form.password !== form.confirmPassword) {
      ElMessage.warning('两次输入的密码不一致')

      return
    }
  }

  loading.value = true

  try {
    if (mode.value === 'register') {
      await registerApi({
        username,
        password: form.password
      })

      ElMessage.success('注册成功，请登录')

      mode.value = 'login'

      form.password = ''
      form.confirmPassword = ''

      return
    }

    await authStore.login(username, form.password)

    ElMessage.success('登录成功')

    await router.replace('/planner')
  } catch {
    // 错误由 Axios 拦截器统一提示
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="login-page">

    <section class="intro">

      <div class="brand">
        <el-icon :size="32">
          <Position />
        </el-icon>

        TravelAI
      </div>

      <div class="intro-content">

        <div class="eyebrow">
          AI TRAVEL PLANNER
        </div>

        <h1>
          下一站，<br />
          去你想去的地方。
        </h1>

        <p>
          告诉旅行智脑你的目的地、预算和喜好，
          获取专属于你的旅行计划。
        </p>

        <div class="features">
          <span>智能行程规划</span>
          <span>实时路线查询</span>
          <span>个性化推荐</span>
        </div>

      </div>

    </section>

    <section class="login-area">

      <div class="login-box">

        <h2>
          {{ mode === 'login' ? '欢迎回来' : '创建账号' }}
        </h2>

        <p class="muted">
          开始规划你的下一段旅程
        </p>

        <el-tabs v-model="mode">

          <el-tab-pane
            label="账号登录"
            name="login"
          />

          <el-tab-pane
            label="立即注册"
            name="register"
          />

        </el-tabs>

        <el-form
          label-position="top"
          @submit.prevent="submit"
        >

          <el-form-item label="用户名">

            <el-input
              v-model="form.username"
              :prefix-icon="User"
              placeholder="请输入用户名"
              size="large"
              autocomplete="username"
            />

          </el-form-item>

          <el-form-item label="密码">

            <el-input
              v-model="form.password"
              :prefix-icon="Lock"
              type="password"
              show-password
              placeholder="请输入密码"
              size="large"
              :autocomplete="
                mode === 'login'
                  ? 'current-password'
                  : 'new-password'
              "
            />

          </el-form-item>

          <el-form-item
            v-if="mode === 'register'"
            label="确认密码"
          >

            <el-input
              v-model="form.confirmPassword"
              type="password"
              show-password
              size="large"
              placeholder="请再次输入密码"
              autocomplete="new-password"
            />

          </el-form-item>

          <el-button
            type="primary"
            size="large"
            native-type="submit"
            :loading="loading"
            class="submit-button"
          >
            {{ mode === 'login' ? '登录' : '注册' }}
          </el-button>

        </el-form>

      </div>

    </section>

  </div>
</template>

<style scoped>
.login-page {
  min-height: 100vh;
  display: grid;
  grid-template-columns: 1.15fr 1fr;
}

.intro {
  background:
    radial-gradient(
      circle at 85% 85%,
      #198f7c,
      transparent 50%
    ),
    linear-gradient(145deg, #073e43, #07685f);

  color: white;

  padding: 60px 9%;

  display: flex;
  flex-direction: column;
}

.brand {
  display: flex;
  align-items: center;
  gap: 10px;

  font-size: 28px;
  font-weight: bold;
}

.intro-content {
  margin: auto 0;
}

.eyebrow {
  color: #abded6;
  letter-spacing: 4px;
  font-size: 13px;
}

.intro h1 {
  font-size: clamp(36px, 4vw, 64px);
  line-height: 1.4;
  margin: 24px 0;
}

.intro p {
  max-width: 420px;
  font-size: 17px;
  line-height: 2;
  color: #d1ebe7;
}

.features {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  margin-top: 32px;
}

.features span {
  border: 1px solid #ffffff40;
  border-radius: 30px;
  padding: 9px 15px;
  font-size: 13px;
}

.login-area {
  background: white;

  display: flex;
  align-items: center;
  justify-content: center;

  padding: 32px;
}

.login-box {
  width: 100%;
  max-width: 380px;
}

.login-box h2 {
  font-size: 32px;
  margin-bottom: 12px;
}

.login-box .el-tabs {
  margin: 26px 0 20px;
}

.submit-button {
  width: 100%;
  margin-top: 14px;
  height: 46px;
}

@media (max-width: 800px) {
  .login-page {
    grid-template-columns: 1fr;
  }

  .intro {
    padding: 32px;
  }

  .intro-content {
    margin-top: 36px;
  }

  .intro h1 {
    font-size: 32px;
  }

  .features {
    display: none;
  }
}
</style>