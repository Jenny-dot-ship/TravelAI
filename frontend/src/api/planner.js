import request from '../utils/request'

// 普通旅行规划
export function generatePlanApi(message) {
  return request.post('/planner/generate', {
    message
  })
}

// 查询历史行程
export function getPlansApi(page = 1, pageSize = 10) {
  return request.get('/planner/plans', {
    params: {
      page,
      page_size: pageSize
    }
  })
}

// 查询行程详情
export function getPlanDetailApi(planId) {
  return request.get(`/planner/plans/${planId}`)
}

// 解析单个 SSE 事件
function parseEvent(block) {
  let event = 'message'

  const dataLines = []

  const lines = block.split(/\r?\n/)

  for (const line of lines) {
    if (line.startsWith('event:')) {
      event = line.slice(6).trim()
    }

    if (line.startsWith('data:')) {
      dataLines.push(line.slice(5).trimStart())
    }
  }

  if (!dataLines.length) {
    return null
  }

  return {
    event,

    data: JSON.parse(dataLines.join('\n'))
  }
}

// SSE 流式旅行规划
export async function streamPlanApi(
  message,
  onEvent,
  signal
) {
  const token = sessionStorage.getItem('travel_token')

  const response = await fetch('/api/planner/stream', {
    method: 'POST',

    headers: {
      'Content-Type': 'application/json',

      Accept: 'text/event-stream',

      Authorization: `Bearer ${token}`
    },

    body: JSON.stringify({
      message
    }),

    signal
  })

  if (response.status === 401) {
    sessionStorage.removeItem('travel_token')

    sessionStorage.removeItem('travel_user')

    window.location.replace('/login')

    throw new Error('登录已过期')
  }

  if (response.status === 429) {
    throw new Error('请求过于频繁，请稍后再试')
  }

  if (!response.ok) {
    let detail = `请求失败，状态码 ${response.status}`

    try {
      const result = await response.json()

      if (typeof result.detail === 'string') {
        detail = result.detail
      }
    } catch {
      // 保留原始错误信息
    }

    throw new Error(detail)
  }

  if (!response.body) {
    throw new Error('浏览器未获取到响应流')
  }

  const reader = response.body.getReader()

  const decoder = new TextDecoder('utf-8')

  let buffer = ''

  let receivedDone = false

  function dispatch(block) {
    if (!block.trim()) return

    const parsed = parseEvent(block)

    if (!parsed) return

    if (parsed.event === 'done') {
      receivedDone = true
    }

    onEvent(parsed.event, parsed.data)
  }

  try {
    while (true) {
      const { done, value } = await reader.read()

      if (done) break

      buffer += decoder.decode(value, {
        stream: true
      })

      const blocks = buffer.split(/\r?\n\r?\n/)

      buffer = blocks.pop() || ''

      for (const block of blocks) {
        dispatch(block)
      }
    }

    buffer += decoder.decode()

    if (buffer.trim()) {
      dispatch(buffer)
    }

    if (!receivedDone) {
      throw new Error('响应流意外中断，请检查后端日志')
    }
  } finally {
    reader.releaseLock()
  }
}