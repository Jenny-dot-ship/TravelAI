import {
  createRouter,
  createWebHistory
} from 'vue-router'

const routes = [
  {
    path: '/login',

    name: 'login',

    component: () => import('../views/LoginView.vue')
  },

  {
    path: '/',

    component: () => import('../layouts/MainLayout.vue'),

    redirect: '/planner',

    children: [
      {
        path: 'planner',

        name: 'planner',

        component: () =>
          import('../views/PlannerView.vue')
      },

      {
        path: 'history',

        name: 'history',

        component: () =>
          import('../views/HistoryView.vue')
      }
    ]
  },

  {
    path: '/:pathMatch(.*)*',

    redirect: '/planner'
  }
]

const router = createRouter({
  history: createWebHistory(),

  routes
})

router.beforeEach(to => {
  const token = sessionStorage.getItem('travel_token')

  if (!token && to.path !== '/login') {
    return '/login'
  }

  if (token && to.path === '/login') {
    return '/planner'
  }

  return true
})

export default router