import axios from 'axios'
import { ElMessage } from 'element-plus'

const request = axios.create({
  baseURL: '/api',

  timeout: 300000
})

// 请求拦截器
request.interceptors.request.use(
  config => {
    const token = sessionStorage.getItem('travel_token')

    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }

    return config
  },

  error => Promise.reject(error)
)

// 响应拦截器
request.interceptors.response.use(
  response => {
    return response.data
  },

  error => {
    const status = error.response?.status

    const detail = error.response?.data?.detail

    let message = '请求失败，请检查后端服务'

    if (typeof detail === 'string') {
      message = detail
    } else if (Array.isArray(detail)) {
      message = detail
        .map(item => item.msg)
        .join('，')
    }

    if (
      status === 401 &&
      !error.config?.url?.includes('/auth/login')
    ) {
      sessionStorage.removeItem('travel_token')

      sessionStorage.removeItem('travel_user')

      ElMessage.error('登录已过期，请重新登录')

      window.location.replace('/login')

      return Promise.reject(error)
    }

    if (status === 429) {
      message = '请求过于频繁，请稍后再试'
    }

    if (error.code === 'ECONNABORTED') {
      message = '请求超时，请稍后重试'
    }

    ElMessage.error(message)

    return Promise.reject(error)
  }
)

export default request