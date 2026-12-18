import request from '../utils/request'

// 用户注册
export function registerApi(data) {
  return request.post('/auth/register', data)
}

// 用户登录
export function loginApi(username, password) {
  const form = new URLSearchParams()

  form.append('username', username)

  form.append('password', password)

  return request.post('/auth/login', form, {
    headers: {
      'Content-Type': 'application/x-www-form-urlencoded'
    }
  })
}

// 获取当前用户
export function getCurrentUserApi() {
  return request.get('/auth/me')
}