import { defineStore } from 'pinia'

import { ref, computed } from 'vue'

import {
  loginApi,
  getCurrentUserApi
} from '../api/auth'

export const useAuthStore = defineStore('auth', () => {
  const token = ref(
    sessionStorage.getItem('travel_token') || ''
  )

  const user = ref(
    JSON.parse(
      sessionStorage.getItem('travel_user') || 'null'
    )
  )

  const isLoggedIn = computed(() => Boolean(token.value))

  async function login(username, password) {
    const result = await loginApi(username, password)

    token.value = result.access_token

    sessionStorage.setItem(
      'travel_token',
      token.value
    )

    try {
      await fetchUser()
    } catch (error) {
      logout()

      throw error
    }
  }

  async function fetchUser() {
    const result = await getCurrentUserApi()

    user.value = result

    sessionStorage.setItem(
      'travel_user',
      JSON.stringify(result)
    )
  }

  function logout() {
    token.value = ''

    user.value = null

    sessionStorage.removeItem('travel_token')

    sessionStorage.removeItem('travel_user')
  }

  return {
    token,
    user,
    isLoggedIn,
    login,
    logout,
    fetchUser
  }
})