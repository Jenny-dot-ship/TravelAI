<script setup>
import { useRouter, useRoute } from 'vue-router'

import {
  Position,
  Compass,
  Tickets,
  SwitchButton
} from '@element-plus/icons-vue'

import { useAuthStore } from '../stores/auth'

const router = useRouter()

const route = useRoute()

const authStore = useAuthStore()

function logout() {
  authStore.logout()

  router.replace('/login')
}
</script>

<template>
  <div class="layout">

    <aside class="sidebar">

      <div class="logo">

        <el-icon :size="30">
          <Position />
        </el-icon>

        <div>
          TravelAI

          <small>旅行智脑</small>
        </div>

      </div>

      <nav>

        <router-link
          to="/planner"
          class="nav-item"
          :class="{ active: route.path === '/planner' }"
        >
          <el-icon><Compass /></el-icon>

          智能规划
        </router-link>

        <router-link
          to="/history"
          class="nav-item"
          :class="{ active: route.path === '/history' }"
        >
          <el-icon><Tickets /></el-icon>

          我的行程
        </router-link>

      </nav>

      <div class="user-area">

        <el-avatar
          :size="36"
          style="background: #087f73"
        >
          {{ authStore.user?.username?.slice(0, 1) }}
        </el-avatar>

        <span class="username">
          {{ authStore.user?.username }}
        </span>

        <el-button
          text
          :icon="SwitchButton"
          title="退出登录"
          @click="logout"
        />

      </div>

    </aside>

    <main class="content">

      <router-view />

    </main>

  </div>
</template>

<style scoped>
.layout {
  min-height: 100vh;
  display: flex;
}

.sidebar {
  width: 230px;

  background: #fff;

  border-right: 1px solid var(--border);

  padding: 30px 18px;

  position: sticky;
  top: 0;

  height: 100vh;

  display: flex;
  flex-direction: column;

  flex-shrink: 0;
}

.logo {
  display: flex;
  align-items: center;
  gap: 12px;

  font-size: 23px;
  font-weight: 700;

  color: var(--primary);

  padding: 0 12px;

  margin-bottom: 48px;
}

.logo small {
  display: block;
  margin-top: 4px;

  color: var(--muted);
  font-size: 11px;
  letter-spacing: 3px;
}

.nav-item {
  display: flex;
  align-items: center;
  gap: 12px;

  padding: 15px 18px;

  margin-bottom: 8px;

  border-radius: 11px;

  color: #62737d;

  transition: background 0.2s;
}

.nav-item .el-icon {
  font-size: 20px;
}

.nav-item:hover {
  background: #f5f8f8;
}

.nav-item.active {
  background: #e8f6f3;

  color: var(--primary);

  font-weight: 600;
}

.user-area {
  margin-top: auto;

  border-top: 1px solid var(--border);

  padding-top: 20px;

  display: flex;
  align-items: center;
  gap: 10px;
}

.username {
  flex: 1;
  min-width: 0;

  overflow: hidden;
  text-overflow: ellipsis;

  font-size: 14px;
}

.content {
  flex: 1;
  min-width: 0;
}

@media (max-width: 768px) {
  .layout {
    flex-direction: column;
  }

  .sidebar {
    position: static;

    height: auto;

    width: 100%;

    padding: 14px;

    flex-direction: row;

    align-items: center;

    justify-content: space-between;

    flex-wrap: wrap;
    gap: 12px;
  }

  .logo {
    margin: 0;
    padding: 0;
    font-size: 18px;
  }

  nav {
    display: flex;
    gap: 4px;
  }

  .nav-item {
    margin: 0;
    padding: 10px;
    font-size: 13px;
  }

  .user-area {
    margin: 0;
    border: none;
    padding: 0;
  }

  .username {
    display: none;
  }
}
</style>