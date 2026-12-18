import request from '../utils/request'


// 创建新的旅行修改会话
export function createSessionApi(planId) {
  return request.post('/sessions/create', {
    plan_id: Number(planId)
  })
}


// 查询当前用户的历史会话
export function getSessionsApi() {
  return request.get('/sessions')
}


// 恢复历史会话
export function getSessionDetailApi(threadId) {
  return request.get(
    `/sessions/${encodeURIComponent(threadId)}`
  )
}


// 发送修改指令
export function chatSessionApi(
  threadId,
  message
) {
  return request.post(
    `/sessions/${encodeURIComponent(threadId)}/chat`,

    {
      message
    }
  )
}


// 将修改后的旅行方案另存为新方案
export function saveSessionApi(threadId) {
  return request.post(
    `/sessions/${encodeURIComponent(threadId)}/save`
  )
}